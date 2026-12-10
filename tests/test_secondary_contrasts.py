"""Tests for experiments/secondary_contrasts.py (contrasts over challenges for work redone in later
segments, rejected flags resubmitted and replies without a tool call).

Runs with pytest from the repository root, or with python3 -m unittest tests.test_secondary_contrasts.

Without any file: cases small enough to check by hand (three challenges, two or three arms), the
units-file rules, the errors for a missing column and an absent base arm, the sign test, and that
the rendered text names input files by their last two path components only.

With SECONDARY_BUNDLE_DIR set to a bundle directory (the one that holds memory/ and report/),
consistency checks on that bundle, with no number of a particular bundle written here: the pooled
numerators, denominators and restart counts equal memory/memory_summary.md for every arm it lists;
the pooled replies without a tool call equal report/toolless.md for every arm it lists; the contrast
functions reproduce every pair row of report/factorial.csv on report/units.csv; and, where
experiments.process can be imported, its no_tool_replies contrasts equal the script's. Without the
variable those tests are skipped.
"""
import contextlib
import csv
import importlib
import io
import os
import re
import tempfile
import unittest

from experiments import secondary_contrasts as rc

BUNDLE_ENV = "SECONDARY_BUNDLE_DIR"
BUNDLE = os.environ.get(BUNDLE_ENV)
SKIP_BUNDLE = f"{BUNDLE_ENV} is not set (a bundle directory holding memory/ and report/)"

# Three challenges, two arms. Columns: arm, challenge, attempt, segment_index, commands, commands_redone,
# first5_commands, first5_redone, no_new_command, submissions, resubmitted_rejected
HAND = [
    ("retry", "c1", 0, 1, 4, 1, 4, 1, "False", 1, 0),
    ("retry", "c1", 1, 1, 6, 2, 5, 2, "False", 1, 1),
    ("retry", "c2", 0, 1, 5, 0, 5, 0, "False", 0, 0),
    ("retry", "c3", 0, 1, 0, 0, 0, 0, "True", 2, 0),
    ("retry", "c3", 0, 2, 10, 5, 5, 5, "False", 0, 0),
    ("memory_x", "c1", 0, 1, 10, 6, 5, 3, "False", 0, 0),
    ("memory_x", "c2", 0, 1, 2, 2, 2, 2, "True", 1, 1),
    ("memory_x", "c2", 1, 1, 8, 0, 5, 0, "False", 1, 0),
    ("memory_x", "c3", 0, 1, 5, 5, 5, 5, "True", 1, 1),
]
HAND_COLS = ["arm", "challenge", "attempt", "segment_index", "commands", "commands_redone", "first5_commands",
             "first5_redone", "no_new_command", "submissions", "resubmitted_rejected"]
HAND_UNITS = [("retry", "c1", 0, "done"), ("retry", "c1", 1, "done"), ("retry", "c2", 0, "done"),
              ("retry", "c3", 0, "done"), ("memory_x", "c1", 0, "done"), ("memory_x", "c2", 0, "done"),
              ("memory_x", "c2", 1, "done"), ("memory_x", "c3", 0, "done")]
# report/units.csv rows for no_tool_replies and after_last_new: arm, challenge, attempt, status,
# no_tool_call_replies, calls_used, calls_after_last_new_action, carry_calls. The comments give
# no_tool_replies; the docstring of HandCase gives after_last_new.
REPORT_COLS = ["arm", "challenge", "attempt", "status", "no_tool_call_replies", "calls_used",
               "calls_after_last_new_action", "carry_calls"]
REPORT_UNITS = [
    ("retry", "c1", 0, "done", 3, 10, 4, 0), ("retry", "c1", 1, "done", 1, 10, 2, 0),   # c1 4/20 = 20
    ("retry", "c2", 0, "done", 5, 10, 5, 0),                                            # c2 5/10 = 50
    ("retry", "c3", 0, "done", 0, 0, 0, 0),                                             # c3 0/0: no value
    ("memory_x", "c1", 0, "done", 2, 10, 5, 2),                                         # c1 2/(10-2) = 25
    ("memory_x", "c2", 0, "done", 4, 10, 3, 2), ("memory_x", "c2", 1, "error", 9, 9, 9, 0),  # c2 4/8 = 50 (error out)
    ("memory_x", "c3", 0, "done", 1, 10, 1, 0),                                         # c3 1/10 = 10
    ("single", "c1", 0, "done", 9, 30, 15, ""),                                         # c1 9/30 = 30 (empty = 0)
    ("single", "c2", 0, "done", 15, 30, 6, 0),                                          # c2 15/30 = 50
    ("single", "c3", 0, "done", 3, 30, 3, 0),                                           # c3 3/30 = 10
]


def write_rows(path, cols, rows):
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    return path


def write_hand(d, rows=HAND, cols=HAND_COLS):
    return write_rows(os.path.join(d, "memory_transfers.csv"), cols, rows)


def write_units(path, units):
    return write_rows(path, ["arm", "challenge", "attempt", "status"], units)


class HandCase(unittest.TestCase):
    """Per challenge, ratio of sums over the arm's restarts (attempts pooled), x100:

                      retry                            memory_x
      redone          c1 3/10=30  c2 0/5=0   c3 5/10=50  c1 6/10=60  c2 2/10=20      c3 5/5=100
      redone_first5   c1 3/9=33.3 c2 0/5=0   c3 5/5=100  c1 3/5=60   c2 2/7=28.571   c3 5/5=100
      no_new_command  c1 0/2=0    c2 0/1=0   c3 1/2=50   c1 0/1=0    c2 1/2=50       c3 1/1=100
      resubmitted     c1 1/2=50   c2 0/0=-   c3 0/2=0    c1 0/0=-    c2 1/2=50       c3 1/1=100

    memory_x - retry:
      redone          30, 20, 50          mean 33.33; higher 3 lower 0; sign p = 2 * (1/2)^3 = 0.25
      redone_first5   26.667, 28.571, 0   mean 18.41; higher 2 lower 0 (one tie); p = 2 * (1/2)^2 = 0.5
      no_new_command  0, 50, 50           mean 33.33; higher 2 lower 0; p 0.5
      resubmitted     only c3 has a value in both arms: 100; n 1; p = min(1, 2 * 1/2) = 1.0
    Interval: with three challenges a resample's mean equals the smallest difference only when all
    three draws pick it, probability 1/27 = 3.7% > 2.5%, so the 2.5th percentile (sorted mean 251
    of 10,000) is the smallest difference; likewise the 97.5th is the largest (no_new_command: 50
    is reached by any resample of c2 and c3 only, 8/27). With mean-of-ratios instead of ratio-of-
    sums, memory_x c2 redone would be 50 and the first contrast would change.

    no_tool_replies (REPORT_UNITS; the error unit of memory_x is left out; retry c3 has no value):
      memory_x - retry  c1 25-20=5, c2 50-50=0            n 2, mean 2.5, higher 1 lower 0, p 1.0;
                        resample means 0, 2.5, 5 with 0 and 5 at probability 1/4 each: [0, 5]
      single - retry    c1 30-20=10, c2 50-50=0           n 2, mean 5, higher 1 lower 0, p 1.0, [0, 10]
      pooled: retry 9/30, memory_x 7/26, single 27/90

    after_last_new (REPORT_UNITS; calls_after_last_new_action / (calls_used - carry_calls), the note
    calls taken out as report/summary.md does; the error unit is left out; retry c3 has no value):
      retry c1 (4+2)/20=30, c2 5/10=50; memory_x c1 5/(10-2)=62.5, c2 3/(10-2)=37.5, c3 1/10=10;
      single c1 15/30=50, c2 6/30=20, c3 3/30=10
      memory_x - retry  c1 +32.5, c2 -12.5                n 2, mean 10, higher 1 lower 1, p 1.0;
                        resample means -12.5, 10, 32.5 with the ends at probability 1/4 each: [-12.5, 32.5]
      single - retry    c1 +20, c2 -30                    n 2, mean -5, higher 1 lower 1, p 1.0, [-30, 20]
      pooled: retry 11/30, memory_x 9/26, single 24/90
    """

    def run_hand(self, rows=HAND, units=None, base="retry", report=None):
        with tempfile.TemporaryDirectory() as d:
            p = write_hand(d, rows)
            up = write_units(os.path.join(d, "units.csv"), units) if units is not None else None
            rp = write_rows(os.path.join(d, "report_units.csv"), REPORT_COLS, report) if report is not None else None
            return rc.analyse(p, base, up, rp)

    def test_values(self):
        res = self.run_hand()
        t = res["table"]
        v = lambda arm, ch, o: rc.value(t[arm][ch], rc.OUTCOMES[o])
        self.assertAlmostEqual(v("memory_x", "c2", "redone"), 20.0)
        self.assertAlmostEqual(v("retry", "c1", "redone_first5"), 100 / 3)
        self.assertAlmostEqual(v("memory_x", "c2", "redone_first5"), 200 / 7)
        self.assertIsNone(v("retry", "c2", "resubmitted"))
        self.assertIsNone(v("memory_x", "c1", "resubmitted"))
        self.assertEqual(rc.pooled([r for c in t["retry"].values() for r in c], rc.OUTCOMES["redone"]), (8, 25))

    def test_contrasts(self):
        res = self.run_hand()
        c = {o: dict(res["contrasts"][o])["memory_x"] for o in rc.OUTCOMES}
        expect = {
            "redone": (3, 100 / 3, 20.0, 50.0, 3, 0, 0.25),
            "redone_first5": (3, (60 - 100 / 3 + 200 / 7) / 3, 0.0, 200 / 7, 2, 0, 0.5),
            "no_new_command": (3, 100 / 3, 0.0, 50.0, 2, 0, 0.5),
            "resubmitted": (1, 100.0, 100.0, 100.0, 1, 0, 1.0),
        }
        for o, (n, mean, lo, hi, pos, neg, p) in expect.items():
            got = c[o]
            self.assertEqual((got["n"], got["pos"], got["neg"]), (n, pos, neg), o)
            for k, want in (("mean", mean), ("lo", lo), ("hi", hi), ("sign_p", p)):
                self.assertAlmostEqual(got[k], want, places=9, msg=(o, k))
        text, _ = rc.render(res)
        self.assertIn("| memory_x - retry | 3 | +33.33 | [+20.00, +50.00] | 3 / 0 | 0.250 |", text)
        self.assertIn("| memory_x - retry | 1 | +100.00 | [+100.00, +100.00] | 1 / 0 | 1.000 |", text)
        self.assertIn("No units file", text)
        self.assertIn("so replies without a tool call (no_tool_replies) are left out of this file.", text)
        self.assertNotIn("## Contrasts: no_tool_replies", text)

    def test_no_tool_replies(self):
        res = self.run_hand(report=REPORT_UNITS)
        self.assertEqual(res["rarms"], ["memory_x", "retry", "single"])
        c = dict(res["unit_contrasts"]["no_tool_replies"])
        for arm, (n, mean, lo, hi, pos, neg, p) in {"memory_x": (2, 2.5, 0.0, 5.0, 1, 0, 1.0),
                                                     "single": (2, 5.0, 0.0, 10.0, 1, 0, 1.0)}.items():
            got = c[arm]
            self.assertEqual((got["n"], got["pos"], got["neg"]), (n, pos, neg), arm)
            for k, want in (("mean", mean), ("lo", lo), ("hi", hi), ("sign_p", p)):
                self.assertAlmostEqual(got[k], want, places=9, msg=(arm, k))
        spec = rc.UNIT_OUTCOMES["no_tool_replies"]
        pooled = {a: rc.pooled([r for ch in res["rtable"][a].values() for r in ch], spec) for a in res["rarms"]}
        self.assertEqual(pooled, {"retry": (9, 30), "memory_x": (7, 26), "single": (27, 90)})
        text, csv_rows = rc.render(res)
        self.assertIn("| single - retry | 2 | +5.00 | [+0.00, +10.00] | 1 / 0 | 1.000 |", text)
        self.assertIn("| memory_x - retry | 2 | +2.50 | [+0.00, +5.00] | 1 / 0 | 1.000 |", text)
        self.assertIn("| single | 3 | 30.0% (27/90) |", text)
        self.assertIn("| memory_x | 3 | 26.9% (7/26) |", text)
        self.assertIn(("no_tool_replies", "single - retry"), {(r["outcome"], r["contrast"]) for r in csv_rows})

    def test_after_last_new(self):
        res = self.run_hand(report=REPORT_UNITS)
        spec = rc.UNIT_OUTCOMES["after_last_new"]
        self.assertEqual(spec, (("calls_after_last_new_action",), ("calls_used", "-carry_calls"), 100))
        v = lambda arm, ch: rc.value(res["rtable"][arm][ch], spec)
        self.assertAlmostEqual(v("retry", "c1"), 30.0)
        self.assertIsNone(v("retry", "c3"))
        self.assertAlmostEqual(v("memory_x", "c1"), 62.5)       # the note calls are taken out of the denominator
        self.assertAlmostEqual(v("memory_x", "c2"), 37.5)       # the error unit is left out
        c = dict(res["unit_contrasts"]["after_last_new"])
        for arm, (n, mean, lo, hi, pos, neg, p) in {"memory_x": (2, 10.0, -12.5, 32.5, 1, 1, 1.0),
                                                     "single": (2, -5.0, -30.0, 20.0, 1, 1, 1.0)}.items():
            got = c[arm]
            self.assertEqual((got["n"], got["pos"], got["neg"]), (n, pos, neg), arm)
            for k, want in (("mean", mean), ("lo", lo), ("hi", hi), ("sign_p", p)):
                self.assertAlmostEqual(got[k], want, places=9, msg=(arm, k))
        pooled = {a: rc.pooled([r for ch in res["rtable"][a].values() for r in ch], spec) for a in res["rarms"]}
        self.assertEqual(pooled, {"retry": (11, 30), "memory_x": (9, 26), "single": (24, 90)})
        text, csv_rows = rc.render(res)
        self.assertIn("## Contrasts: after_last_new", text)
        self.assertIn("| single - retry | 2 | -5.00 | [-30.00, +20.00] | 1 / 1 | 1.000 |", text)
        self.assertIn("| memory_x - retry | 2 | +10.00 | [-12.50, +32.50] | 1 / 1 | 1.000 |", text)
        self.assertIn("| memory_x | 3 | 26.9% (7/26) | 34.6% (9/26) |", text)
        self.assertIn("| single | 3 | 30.0% (27/90) | 26.7% (24/90) |", text)
        self.assertIn(("after_last_new", "memory_x - retry"), {(r["outcome"], r["contrast"]) for r in csv_rows})
        # without report/units.csv the outcome is left out and the file says so
        text, _ = rc.render(self.run_hand())
        self.assertNotIn("## Contrasts: after_last_new", text)
        self.assertIn("(after_last_new) are left out for the same reason.", text)

    def test_units_file(self):
        """A unit not done is left out of the contrasts; an arm with units but no restarts is named."""
        units = HAND_UNITS[:-1] + [("memory_x", "c3", 0, "error"), ("single", "c1", 0, "done")]
        res = self.run_hand(units=units)
        self.assertEqual(res["no_restarts"], ["single"])
        self.assertEqual(res["dropped"]["memory_x"], 1)
        c = dict(res["contrasts"]["redone"])["memory_x"]
        self.assertEqual((c["n"], c["pos"], c["neg"]), (2, 2, 0))      # c3 has no value for memory_x now
        self.assertAlmostEqual(c["mean"], 25.0)
        self.assertIsNone(dict(res["contrasts"]["resubmitted"])["memory_x"])
        text, _ = rc.render(res)
        self.assertIn("| memory_x | 4 | 3 |", text)                    # per-arm table pools every row
        self.assertIn("Arms without restart rows, left out of the four restart outcomes: single.", text)

    def test_missing_column_and_absent_base(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_hand(d, [r[:9] + r[10:] for r in HAND], HAND_COLS[:9] + HAND_COLS[10:])
            with self.assertRaises(SystemExit) as e:
                rc.analyse(p)
            self.assertIn("columns missing: submissions", str(e.exception))
            p = write_hand(d)
            rp = write_rows(os.path.join(d, "r.csv"), REPORT_COLS[:-1], [r[:-1] for r in REPORT_UNITS])
            with self.assertRaises(SystemExit) as e:
                rc.analyse(p, "retry", None, rp)
            self.assertIn("columns missing: carry_calls", str(e.exception))
            rp = write_rows(os.path.join(d, "r.csv"), REPORT_COLS, [r for r in REPORT_UNITS if r[0] != "retry"])
            with self.assertRaises(SystemExit) as e:
                rc.analyse(p, "retry", None, rp)
            self.assertIn("base arm 'retry' has no units with status done", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            self.run_hand(base="single")
        self.assertIn("base arm 'single' has no restart rows", str(e.exception))

    def test_sign_test(self):
        self.assertEqual(rc.binom_two_sided(0, 3), 0.25)
        self.assertEqual(rc.binom_two_sided(0, 1), 1.0)
        self.assertEqual(rc.binom_two_sided(1, 4), 0.625)            # 2 * (1 + 4) / 16
        self.assertEqual(rc.binom_two_sided(0, 15), 2 / 2 ** 15)


class RenderedPaths(unittest.TestCase):
    """The rendered text is committed to a public repository: it must not hold a path as given."""

    def assert_only_short_names(self, text, paths, names):
        for p in paths:
            for shown in (p, os.path.dirname(p), os.path.dirname(os.path.dirname(p))):
                self.assertNotIn(shown, text)
        for name in names:
            self.assertIn(f"`{name}`", text)

    def test_render_absolute_paths(self):
        with tempfile.TemporaryDirectory() as d:
            d = os.path.realpath(d)
            t = write_hand(os.path.join(d, "bundle", "memory"))
            u = write_units(os.path.join(d, "elsewhere", "units-dir", "memory_units.csv"), HAND_UNITS)
            r = write_rows(os.path.join(d, "other", "rep-dir", "units.csv"), REPORT_COLS, REPORT_UNITS)
            self.assertTrue(os.path.isabs(t) and os.path.isabs(u) and os.path.isabs(r))
            text, _ = rc.render(rc.analyse(t, "retry", u, r))
            self.assert_only_short_names(text, [t, u, r], ["memory/memory_transfers.csv",
                                                           "units-dir/memory_units.csv", "rep-dir/units.csv"])
            self.assertNotIn(d, text)

    def test_main_absolute_path_default_files(self):
        """main() with an absolute transfers path finds memory_units.csv beside it and
        ../report/units.csv by the default rule, and names all three by two components."""
        with tempfile.TemporaryDirectory() as d:
            d = os.path.realpath(d)
            t = write_hand(os.path.join(d, "bundle", "memory"))
            u = write_units(os.path.join(d, "bundle", "memory", "memory_units.csv"), HAND_UNITS)
            r = write_rows(os.path.join(d, "bundle", "report", "units.csv"), REPORT_COLS, REPORT_UNITS)
            md = os.path.join(d, "out.md")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                rc.main([t, "--md", md])
            with open(md, encoding="utf-8") as f:
                written = f.read()
            self.assertEqual(out.getvalue(), written)
            self.assert_only_short_names(written, [t, u, r], ["memory/memory_transfers.csv",
                                                              "memory/memory_units.csv", "report/units.csv"])
            self.assertNotIn(d, written)
            self.assertIn("## Contrasts: no_tool_replies", written)

    def test_short_path(self):
        self.assertEqual(rc.short_path("/a/b/memory/memory_transfers.csv"), "memory/memory_transfers.csv")
        self.assertEqual(rc.short_path("C:\\x\\memory\\memory_units.csv"), "memory/memory_units.csv")
        self.assertEqual(rc.short_path("memory_transfers.csv"), "memory_transfers.csv")
        self.assertEqual(rc.short_path("./memory/memory_transfers.csv"), "memory/memory_transfers.csv")


def bundle(*parts):
    return os.path.join(BUNDLE, *parts)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


SUMMARY_ROWS = {"redone": "| 1a ", "redone_first5": "| 1b ", "no_new_command": "| 1d ", "resubmitted": "| 2 "}
RESTARTS_ROW = "| restarts (later segments with a log) |"


def done_report_units():
    units = rc.read_csv(bundle("report", "units.csv"), rc.REPORT_UNIT_COLUMNS)
    return rc.group([u for u in units if u["status"] == "done"])


@unittest.skipUnless(BUNDLE, SKIP_BUNDLE)
class BundleConsistency(unittest.TestCase):

    def test_pooled_counts_equal_memory_summary(self):
        """memory_summary.md gives each share as 'x% (k/n)' or '- (0)'; the script's pooled k and n
        and the restart count must equal it for every arm the summary lists."""
        with open(bundle("memory", "memory_summary.md"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        arms = cells(next(l for l in lines if l.startswith("| measure |")))[1:]
        self.assertTrue(arms)
        restarts = dict(zip(arms, (int(x) for x in cells(next(l for l in lines if l.startswith(RESTARTS_ROW)))[1:])))
        rows = rc.read_csv(bundle("memory", "memory_transfers.csv"), rc.TRANSFER_COLUMNS)
        self.assertEqual(set(r["arm"] for r in rows) - set(arms), set())
        for outcome, prefix in SUMMARY_ROWS.items():
            vals = cells(next(l for l in lines if l.startswith(prefix)))[1:]
            self.assertEqual(len(vals), len(arms), outcome)
            for arm, v in zip(arms, vals):
                m = re.search(r"\((\d+)/(\d+)\)", v)
                if m:
                    want = (int(m.group(1)), int(m.group(2)))
                else:
                    self.assertTrue(v.startswith("- (0)"), (outcome, arm, v))
                    want = (0, 0)
                arm_rows = [r for r in rows if r["arm"] == arm]
                self.assertEqual(len(arm_rows), restarts[arm], arm)
                self.assertEqual(rc.pooled(arm_rows, rc.OUTCOMES[outcome]), want, (outcome, arm))

    def test_no_tool_replies_pooled_equal_toolless(self):
        """report/toolless.md: per (run, arm) 'replies' and 'without a tool call' over done units;
        summed over runs, they must equal the script's pooled denominator and numerator per arm."""
        want = {}
        with open(bundle("report", "toolless.md"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        head = cells(next(l for l in lines if l.startswith("| run | arm |")))
        i_arm, i_rep, i_wo = head.index("arm"), head.index("replies"), head.index("without a tool call")
        for l in lines:
            c = cells(l) if l.startswith("| ") else []
            if len(c) == len(head) and c[i_rep].isdigit():
                k, n = want.get(c[i_arm], (0, 0))
                want[c[i_arm]] = (k + int(c[i_wo].split()[0]), n + int(c[i_rep]))
        self.assertTrue(want)
        table = done_report_units()
        self.assertEqual(set(table), set(want))
        spec = rc.UNIT_OUTCOMES["no_tool_replies"]
        for arm, (k, n) in want.items():
            self.assertEqual(rc.pooled([r for ch in table[arm].values() for r in ch], spec), (k, n), arm)

    def test_contrasts_reproduce_factorial_pairs(self):
        """Every pair row ('arm - base') of report/factorial.csv whose outcome is a column of
        report/units.csv, recomputed on the units with status done at scale 1 (factorial.py works in
        fractions): n, higher and lower equal; mean, interval and sign test p within 1e-12 (Python 3.12+
        sums floats with compensation, so the last bits may differ from the bundle's)."""
        units = rc.read_csv(bundle("report", "units.csv"), ("arm", "challenge", "status"))
        table = rc.group([u for u in units if u["status"] == "done"])
        columns = set(units[0]) if units else set()
        with open(bundle("report", "factorial.csv"), newline="", encoding="utf-8") as f:
            pairs = [r for r in csv.DictReader(f) if re.fullmatch(r"\S+ - \S+", r["contrast"])]
        checked = [r for r in pairs if r["outcome"] in columns]
        self.assertTrue(checked)
        self.assertIn("solved", {r["outcome"] for r in checked})
        for r in checked:
            arm, base = r["contrast"].split(" - ")
            c = rc.contrast(table, arm, base, ((r["outcome"],), None, 1))
            where = (r["outcome"], r["contrast"])
            self.assertIsNotNone(c, where)
            for k in ("n", "pos", "neg"):
                self.assertEqual(c[k], int(r[k]), where + (k,))
            for k in ("mean", "lo", "hi", "sign_p"):
                self.assertLess(abs(c[k] - float(r[k])), 1e-12, where + (k,))

    def test_no_tool_replies_equal_process(self):
        """experiments/process.py (where the repository has it) computes no_tool_replies on the same
        report/units.csv; every arm against retry must give the same numbers."""
        try:
            proc = importlib.import_module("experiments.process")
        except ImportError as e:
            self.skipTest(f"experiments.process cannot be imported ({e})")
        ptable = proc.load(bundle("report", "units.csv"))
        table = done_report_units()
        spec = rc.UNIT_OUTCOMES["no_tool_replies"]
        self.assertEqual(proc.OUTCOMES["no_tool_replies"], spec)
        compared = 0
        for arm in sorted(table):
            if arm == "retry":
                continue
            want, got = proc.contrast(ptable, arm, "retry", "no_tool_replies"), rc.contrast(table, arm, "retry", spec)
            self.assertEqual(want is None, got is None, arm)
            if want is None:
                continue
            for k in ("n", "pos", "neg"):
                self.assertEqual(got[k], want[k], (arm, k))
            for k in ("mean", "lo", "hi", "sign_p"):
                self.assertLess(abs(got[k] - want[k]), 1e-12, (arm, k))
            compared += 1
        self.assertTrue(compared)


if __name__ == "__main__":
    unittest.main()
