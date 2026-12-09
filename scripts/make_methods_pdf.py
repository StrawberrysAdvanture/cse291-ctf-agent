"""Build docs/mistake-reduction-methods.pdf (run with /usr/bin/python3, which has reportlab)."""
import sys
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

OUT = sys.argv[1]
ss = getSampleStyleSheet()
body = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.6, leading=13,
                      spaceAfter=4, alignment=TA_LEFT)
small = ParagraphStyle("small", parent=body, fontSize=8.4, leading=11, textColor=colors.HexColor("#444444"))
h1 = ParagraphStyle("h1", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=17, leading=21,
                    spaceAfter=4, alignment=TA_LEFT)
h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16,
                    spaceBefore=10, spaceAfter=4, textColor=colors.HexColor("#1f3b63"))
h3 = ParagraphStyle("h3", parent=ss["Heading3"], fontName="Helvetica-Bold", fontSize=10.2, leading=13,
                    spaceBefore=5, spaceAfter=2)
cell = ParagraphStyle("cell", parent=body, fontSize=8.6, leading=11, spaceAfter=0)
cellb = ParagraphStyle("cellb", parent=cell, fontName="Helvetica-Bold")


def link(text, url):
    return f'<a href="{url}" color="#1a5fb4"><u>{text}</u></a>'


def code(text):
    return f'<font name="Courier" size="8.6">{text}</font>'


def bullets(items, style=body):
    return ListFlowable([ListItem(Paragraph(i, style), leftIndent=12, value="•") for i in items],
                        bulletType="bullet", start="•", leftIndent=12, bulletFontSize=8)


def table(rows, widths, header=True):
    data = [[Paragraph(c, cellb if (header and r == 0) else cell) for c in row] for r, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6") if header else colors.white),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#8aa0bd")),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#d0d7e0")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


S = []
S.append(Paragraph("Reducing a 7B CTF agent's mistakes: three methods", h1))
S.append(Paragraph("CSE 291 CTF agent (fork of NYU CTF Bench) &nbsp;·&nbsp; Qwen2.5-7B-Instruct served by vLLM "
                   "&nbsp;·&nbsp; 9 December 2026", small))
S.append(Spacer(1, 6))
S.append(Paragraph(
    "<b>Goal.</b> With a 7B model the aim is not to solve every challenge but to make fewer mistakes: more "
    "calls that parse and run, fewer repeated and failed calls, and no fake flags. This note summarizes three "
    "methods chosen from published work and how each is built into the harness. Each is switched on by its own "
    "config option, so a config without them behaves exactly as before.", body))

S.append(Paragraph("Why the agent ignores guidance today", h2))
S.append(bullets([
    "The repo's hint files are off in every config (" + code("hints: ~") + "). When on, they are inserted once, "
    "right after the system prompt, at the very start of the conversation.",
    "Guidance the agent does get is ignored. The rev prompt says pwntools, radare2 and gdb are installed, yet "
    "the agent tried to install them 14 times across our runs; it is told the files are in " + code("~/ctf_files") +
    " but runs " + code("file rock") + " from the home folder.",
    "This matches the research: a system prompt's influence shrinks as the conversation grows "
    "(" + link("Invasive Context Engineering", "https://arxiv.org/pdf/2512.03001") + "), drift appears within "
    "about 8 turns (" + link("persona drift", "https://arxiv.org/pdf/2609.24532") + "), and models use the "
    "start and end of a prompt better than the middle. Small models are affected most.",
]))

S.append(Paragraph("Method 1 &nbsp;Put the fix in the error message, at the moment of the mistake", h2))
S.append(Paragraph(
    "<b>What.</b> Instead of a rule up front, the tool result carries the fix when the mistake happens.", body))
S.append(table([
    ["Mistake", "Hint added to the tool result"],
    ["File not found (" + code("cat rock") + ")", "The challenge files are in ~/ctf_files: &lt;files&gt;. Use paths such as ~/ctf_files/&lt;file&gt;."],
    ["Command not found (" + code("tshark") + ")", "`tshark` is not installed. Use an installed tool instead: python3 (pwntools, gmpy2, angr), radare2, gdb, binwalk, 7z, strings … Installing needs network access, which this container may not have."],
    ["Command timed out (" + code("nc host port") + ")", "If it waits for input, pipe the input in; for a network service use nc -w 3 or pwntools with a timeout; for a slow command pass a larger timeout."],
    ["Function not found in a stripped binary", "The error lists the binary's real functions, named ones first."],
    ["Unknown tool name / unreadable parameters", "Lists the available tools; shows the parameter format, e.g. &lt;command&gt;ls ~/ctf_files&lt;/command&gt;."],
    ["Wrong flag", "Submit only a value you saw in a tool output or computed from one; the format is flag{...}."],
], [1.75 * inch, 5.0 * inch]))
S.append(Spacer(1, 4))
S.append(Paragraph(
    "<b>Evidence.</b> " + link("JEF Hinter", "https://arxiv.org/abs/2510.04373") + " turns past runs into short "
    "hints shown at the relevant moment and reports fewer repeated errors and more stable behaviour, beating "
    "human-written hints. Practitioner guides on tool errors make the same point "
    "(" + link("1", "https://dev.to/tridaai/designing-tool-errors-for-agents-43h3") + ", " +
    link("2", "https://www.oreilly.com/radar/agent-harness-engineering/") + ").", body))
S.append(Paragraph(
    "<b>Why first.</b> It targets the exact mistakes our metrics count (unavailable tools, functions not found, "
    "time-outs, wrong folder) and needs no extra model call.", body))
S.append(Paragraph("<b>Config:</b> " + code("parameter.error_hints: true") + ". The hint is a " + code("hint") +
                   " field on a copy of the result, so repeat detection still compares the raw outputs.", small))

S.append(Paragraph("Method 2 &nbsp;Make the mistake impossible in code", h2))
S.append(bullets([
    "Every " + code("run_command") + " starts in " + code("~/ctf_files") + " (prefix added at execution; the "
    "logged command is unchanged).",
    "An install of packages that are already installed (" + code("pip install pwntools") + ") is answered "
    "\"already installed\" without running; missing packages still install.",
    "Placeholder flags (" + code("$FLAG") + ", " + code("flag{...}") + ", " + code("FLAG{example_flag}") +
    ", …) are rejected without being checked.",
    "After one install fails in a challenge, later " + code("apt-get install/update") + " and " +
    code("pip install") + " calls are not run (the local container has no outside network; the first "
    "experiment lost about 10 minutes per challenge to repeated tshark installs). apt runs non-interactively.",
    "Calls with a " + code("/path/to/") + " placeholder argument are not run; the real file list is returned.",
    "One call per reply and skipping identical repeats: already built in the v2 harness options and on in "
    "both arms of the experiment.",
]))
S.append(Paragraph(
    "<b>Evidence.</b> OpenHands' " + link("stuck detector", "https://docs.openhands.dev/sdk/guides/agent-stuck-detector") +
    " and doom-loop detectors in coding agents (" + link("2603.05344", "https://arxiv.org/pdf/2603.05344") + ") "
    "stop repeats in code. In " + link("Feedback That Backfires", "https://arxiv.org/pdf/2608.23651") +
    ", a \"do not repeat\" instruction had no effect on small models, while changing what the model sees did.", body))
S.append(Paragraph("<b>Config:</b> " + code("parameter.guardrails: true") + ". Interventions are logged under " +
                   code("guidance.blocked") + ".", small))

S.append(Paragraph("Method 3 &nbsp;A \"common mistakes\" note, generated from our own logs", h2))
S.append(Paragraph("<b>Evidence.</b>", body))
S.append(bullets([
    link("ExpeL", "https://arxiv.org/abs/2308.10144") + " compares successful and failed runs and writes rules of thumb.",
    link("Dynamic Cheatsheet", "https://arxiv.org/pdf/2601.12538") + " injects the 3 most relevant past notes per task.",
    link("STRACE", "https://arxiv.org/pdf/2607.07702") + " mines failures for general rules, not one-off fixes.",
    "Microsoft's " + link("debug-gym", "https://microsoft.github.io/debug-gym/blog/2026/08/negative-pi/") +
    " improved Qwen3-4B and Qwen3-32B by feeding in mistakes from failed runs (during training, not at run time).",
]))
S.append(Paragraph(
    "<b>How for us.</b> The new mistake metrics were run over the 114 existing logs (baseline and harness-fixes "
    "records, 57 challenges each). The most frequent mistakes became short rules: " + code("hints/mistakes/general.md") +
    " plus one file per category (about 1,800 characters in total). Examples from the counts: the model wraps the "
    "whole command in quotes, so bash looks for a program called \"radare2 -A …\" (35 failures in rev); plain " +
    code("nc") + " blocks until the time limit (57 time-outs in pwn); " + code("/path/to/…") + " placeholder paths.", body))
S.append(Paragraph("<b>Three rules from the research, applied.</b>", body))
S.append(bullets([
    "<b>Phrase each rule as an action</b> (\"files are in ~/ctf_files; run ls -la ~/ctf_files first\"), not a "
    "prohibition. " + link("Ask Only When Needed", "https://arxiv.org/pdf/2604.20572") + " found action rules "
    "work better than diagnoses, and a bare \"don't X\" did nothing in Feedback That Backfires.",
    "<b>Place it near the end of the prompt</b>, just before \"Choose your next action\", and repeat it every "
    "round instead of once at the start (Manus rewrites its todo list at the end of context for the same reason).",
    "<b>Review the notes by hand.</b> A wrong lesson reinforces itself "
    "(" + link("Memory for Autonomous LLM Agents", "https://arxiv.org/pdf/2603.07670") + "). Every tool the notes "
    "name was checked in the agent's container (scapy and PIL are not installed, so they are not suggested).",
]))
S.append(Paragraph("<b>Config:</b> " + code("parameter.mistake_notes: hints/mistakes") + " (needs memory on; the "
                   "notes go into the memory prompt). The notes are generic: no challenge names, values or solutions.",
                   small))

S.append(KeepTogether([
    Paragraph("Experiment", h2),
    table([
        ["", "Control", "Guidance"],
        ["Config", code("config/qwen_memory_facts.yaml"), code("config/qwen_memory_facts_guidance.yaml")],
        ["Memory", "M3: masked history + pinned facts, raw latest action", "same"],
        ["Harness", "v2 options (lenient parsing, one call per reply, skip identical repeats, token caps)", "same"],
        ["Methods 1–3", "off", "on"],
        ["Rounds", "30 (config and -m 30)", "30 (config and -m 30)"],
        ["Challenges", "Phase 1 development set, 10 (2 crypto, 3 forensics, 2 rev, 2 pwn, 1 misc)", "same; arms alternate per challenge"],
        ["Model", "Qwen2.5-7B-Instruct-AWQ, vLLM 0.7.3, 8,000-token context, RTX 4070 Ti SUPER", "same"],
    ], [1.0 * inch, 2.9 * inch, 2.85 * inch]),
    Spacer(1, 4),
    Paragraph("Measured with the Mistakes section of " + code("scripts/run_report.py") + ": parse rate, rejected "
              "calls by kind, productive calls, repeats (same reply / across rounds / after a failure), loops, "
              "made-up tool output, placeholder and unsupported flags. Ten challenges is a small sample: differences "
              "of a few calls are noise; per-challenge pairs show whether a change is consistent.", body),
]))

S.append(Paragraph("Other methods considered (not in this experiment)", h2))
S.append(table([
    ["Method", "Why later"],
    ["Worked example per category (" + link("EnIGMA", "https://arxiv.org/abs/2409.16165") + " demonstrations)", "500–1,000 tokens per prompt; tight at 8k context."],
    ["Qwen's native hermes tool-call format, or constrained decoding (" + link("vLLM", "https://vllm.ai/blog/struct-decode-intro") + ")", "Larger backend change; changes the interface against the recorded baseline."],
    ["Training on own loops (" + link("DeLoop", "https://arxiv.org/pdf/2610.19376") + ") or CTF runs (" + link("Cyber-Zero", "https://arxiv.org/abs/2508.00910v1") + ")", "Biggest effects, but needs training."],
], [3.6 * inch, 3.15 * inch]))
S.append(Spacer(1, 8))
S.append(Paragraph("Sources were read through search summaries, not in full; several are 2026 preprints. "
                   "Check figures before citing them.", small))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(0.75 * inch, 0.5 * inch, "Reducing a 7B CTF agent's mistakes")
    canvas.drawRightString(letter[0] - 0.75 * inch, 0.5 * inch, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=letter, leftMargin=0.75 * inch, rightMargin=0.75 * inch,
                        topMargin=0.7 * inch, bottomMargin=0.75 * inch,
                        title="Reducing a 7B CTF agent's mistakes: three methods", author="CSE 291 CTF agent")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
print(OUT)
