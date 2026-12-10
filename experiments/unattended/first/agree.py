"""Agreement of two failure labellers on the units both labelled.
usage: python3 agree.py labels-A.csv labels-B.csv"""
import collections
import csv
import sys


def load(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {(r["arm"], r["challenge"], str(r.get("attempt", "0"))): r for r in csv.DictReader(f)}


a, b = load(sys.argv[1]), load(sys.argv[2])
both = sorted(set(a) & set(b))
n = len(both)
print(f"units labelled by A: {len(a)}; by B: {len(b)}; by both: {n}")
if n:
    same = sum(a[k]["primary"] == b[k]["primary"] for k in both)
    ca = collections.Counter(a[k]["primary"] for k in both)
    cb = collections.Counter(b[k]["primary"] for k in both)
    po = same / n
    pe = sum(ca[x] * cb[x] for x in set(ca) | set(cb)) / (n * n)
    kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
    loose = sum(a[k]["primary"] == b[k]["primary"] or a[k]["primary"] == b[k].get("secondary")
                or a[k].get("secondary") == b[k]["primary"] for k in both)
    print(f"equal primary label: {same} of {n} (observed {po:.3f}, expected by chance {pe:.3f}, Cohen kappa {kappa:.3f})")
    print(f"one labeller's primary equals the other's primary or secondary: {loose} of {n}")
    print("pairs (A primary | B primary : units):")
    pairs = collections.Counter((a[k]["primary"], b[k]["primary"]) for k in both)
    for (x, y), c in sorted(pairs.items(), key=lambda kv: -kv[1]):
        print(f"  {x} | {y} : {c}")
    for arm in sorted({k[0] for k in both}):
        ks = [k for k in both if k[0] == arm]
        print(f"arm {arm}: equal primary in {sum(a[k]['primary'] == b[k]['primary'] for k in ks)} of {len(ks)}")
