#!/usr/bin/env python3
"""Generate the QNX-codelabs (claat) version of this repo's README.md.

    python3 tools/to_claat.py                 # README.md -> codelab/qnx8-self-healing-ipc.md (+ diagrams)
    python3 tools/to_claat.py --render        # ...then claat export -> docs/ and check the HTML

Re-runnable: run it again whenever README.md changes (a new module included).
The README stays the single source of truth; nothing in codelab/ is edited by hand.

What it does:
  * metadata block in QNX's format (markdown/markdown-template.md in qnx/codelabs);
  * an Overview step, one step per "## Module N" section (Duration from the README's
    "Modules and time" table), Troubleshooting, and a closing Congratulations step;
  * <details> blocks -> plain subsections (Linux, macOS, Windows (untested));
  * "> #### 🔍 ..." / "> #### ⚠️ Pitfall ..." callouts -> claat asides (positive / negative);
  * ```mermaid blocks -> PNGs rendered with @mermaid-js/mermaid-cli (sources kept in
    codelab/diagrams/*.mmd; a PNG is re-rendered only when its source changes);
  * every other fenced block (all the real outputs) is copied byte for byte, and the
    script fails if any of them differs (and, with --render, if the HTML differs).
"""
from __future__ import annotations

import argparse
import collections
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
CODELAB_ID = "qnx8-self-healing-ipc"
OUT_DIR = ROOT / "codelab"
OUT_MD = OUT_DIR / f"{CODELAB_ID}.md"
DIAGRAM_SRC = OUT_DIR / "diagrams"
REPO_URL = "https://github.com/Adhiraj36/qnx8-self-healing-ipc-codelab"
FAULTLAB_URL = "https://github.com/Adhiraj36/faultlab"
DOCS_DIR = ROOT / "docs"

# Metadata, per qnx/codelabs markdown/markdown-template.md and readme.md.
METADATA = {
    "id": CODELAB_ID,                      # must equal the file name
    "title": None,                         # taken from the README's H1
    "summary": ("Build a 50 Hz sensor, controller and actuator pipeline on QNX 8.0 in QEMU, "
                "then kill, freeze, flood and starve it, and measure how message passing, "
                "HAM and priority inheritance keep it on schedule."),
    "categories": "Getting Started, Real-Time & IPC",
    "tags": "intermediate",
    "platforms": "QEMU, macOS, Ubuntu",
    "published": "2026-12-15",
    "featured": "false",
    "status": "published",
    "authors": "Adhiraj36",
    "feedback_link": f"{REPO_URL}/issues",
}

FENCE_RE = re.compile(r"^(?P<prefix>(?:>[ ]?)*)(?P<indent>[ ]*)(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
MODULE_RE = re.compile(r"^Module\s+(\d+)\b", re.I)


# --------------------------------------------------------------------------- parsing

def fence_map(lines: list[str]) -> list[bool]:
    """For each line, True if it belongs to a fenced code block (fence lines included)."""
    inside, marker, prefix = False, "", ""
    out = []
    for line in lines:
        m = FENCE_RE.match(line)
        if not inside:
            if m:
                inside, marker, prefix = True, m["fence"], m["prefix"]
                out.append(True)
                continue
            out.append(False)
        else:
            out.append(True)
            if m and m["prefix"] == prefix and m["fence"][0] == marker[0] \
                    and len(m["fence"]) >= len(marker) and not m["info"].strip():
                inside = False
    return out


def fenced_blocks(text: str) -> list[tuple[str, str]]:
    """(info string, body) of every fenced block, with any blockquote prefix removed."""
    lines = text.split("\n")
    blocks, cur, info, prefix = [], None, "", ""
    for line in lines:
        m = FENCE_RE.match(line)
        if cur is None:
            if m:
                cur, info, prefix = [], m["info"].strip(), m["prefix"]
        else:
            if m and m["prefix"] == prefix and not m["info"].strip():
                blocks.append((info, "\n".join(cur)))
                cur = None
            else:
                cur.append(line[len(prefix):] if line.startswith(prefix) else line.lstrip(">").lstrip(" "))
    return blocks


def split_sections(lines: list[str]):
    """Preamble (before the first '## ') and a list of (title, body lines)."""
    in_code = fence_map(lines)
    pre, sections, cur = [], [], None
    for line, code in zip(lines, in_code):
        if not code and line.startswith("## "):
            cur = (line[3:].strip(), [])
            sections.append(cur)
        elif cur is None:
            pre.append(line)
        else:
            cur[1].append(line)
    return pre, sections


def step_title(s: str) -> str:
    """Sidebar-friendly step title: no markup, no trailing '(...)'."""
    return re.sub(r"\s*\([^()]*\)\s*$", "", strip_md(s))


def strip_md(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"</?b>|</?strong>|\*\*", "", s)
    return s.replace("`", "").strip()


# --------------------------------------------------------------------------- transforms

def os_label(summary: str) -> tuple[int, str]:
    s = re.sub(r"<[^>]+>", "", summary).strip()
    low = s.lower()
    if "linux" in low and "windows" not in low:
        return 0, "Linux"
    if "macos" in low or "mac " in low:
        return 1, "macOS"
    if "windows" in low:
        return 2, "Windows (untested)" if ("not tested" in low or "untested" in low) else "Windows"
    return 3, s


def details_to_subsections(lines: list[str]) -> list[str]:
    """<details><summary>X</summary>...</details> runs -> '#### Linux' / '#### macOS' / ..."""
    in_code = fence_map(lines)
    out, i, last_level = [], 0, 2
    while i < len(lines):
        line = lines[i]
        if not in_code[i]:
            h = HEADING_RE.match(line)
            if h:
                last_level = len(h.group(1))
        if in_code[i] or not re.match(r"^\s*<details(\s+open)?\s*>\s*$", line):
            out.append(line)
            i += 1
            continue
        group = []
        while i < len(lines) and not in_code[i] and re.match(r"^\s*<details(\s+open)?\s*>\s*$", lines[i]):
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            sm = re.match(r"^\s*<summary>(.*)</summary>\s*$", lines[i]) if i < len(lines) else None
            if not sm:
                sys.exit(f"to_claat: <details> without a one-line <summary> near: {lines[i]!r}")
            order, label = os_label(sm.group(1))
            i += 1
            body = []
            while i < len(lines) and (in_code[i] or not re.match(r"^\s*</details>\s*$", lines[i])):
                body.append(lines[i])
                i += 1
            i += 1  # skip </details>
            while body and not body[0].strip():
                body.pop(0)
            while body and not body[-1].strip():
                body.pop()
            group.append((order, len(group), label, body))
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and re.match(r"^\s*<details(\s+open)?\s*>\s*$", lines[j]):
                i = j
            else:
                break
        level = "#" * min(max(last_level + 1, 3), 4)
        for _, _, label, body in sorted(group):
            out += [f"{level} {label}", ""] + body + [""]
    return out


def callouts_to_asides(lines: list[str]) -> list[str]:
    """A blockquote that starts with '> #### title' becomes a claat aside.

    Pitfalls/warnings become 'aside negative' (orange), everything else 'aside positive'.
    """
    in_code = fence_map(lines)
    out = []
    for idx, line in enumerate(lines):
        m = re.match(r"^>\s*(#{1,6})\s+(.*)$", line)
        prev_is_quote = idx > 0 and lines[idx - 1].startswith(">")
        if m and not in_code[idx] and not prev_is_quote:
            title = m.group(2).strip()
            kind = "negative" if re.search(r"pitfall|warning|caution|⚠", title, re.I) else "positive"
            out += [f"> aside {kind}", f"> **{title}**"]
        else:
            out.append(line)
    return out


def drop_rules(lines: list[str]) -> list[str]:
    in_code = fence_map(lines)
    return [l for l, c in zip(lines, in_code) if c or l.strip() != "---"]


def fix_inline(lines: list[str]) -> list[str]:
    """Text-only fixes outside code: in-page anchors, 'this README', folder links."""
    in_code = fence_map(lines)
    out = []
    for line, code in zip(lines, in_code):
        if not code:
            # Anchors into other README sections don't exist in a multi-step codelab.
            line = re.sub(r"\[([^\]]+)\]\(#[^)]*\)", r"\1", line)
            line = line.replace("this README", "this codelab")
            # Links to files in this repo -> GitHub, so they work on the hosted codelab.
            def repo_link(m):
                bang, text, path = m.group(1), m.group(2), m.group(3).rstrip("/")
                if bang or not (ROOT / path).exists():       # images stay local
                    return m.group(0)
                kind = "tree" if (ROOT / path).is_dir() else "blob"
                return f"[{text}]({REPO_URL}/{kind}/main/{path})"
            line = re.sub(r"(!?)\[([^\]]*)\]\((?!https?:|#|mailto:)([^)\s]+)\)", repo_link, line)
            if line.startswith("**Folder:**"):
                def link(m):
                    name = m.group(1)
                    if (ROOT / name).is_dir():
                        return f"[`{name}/`]({REPO_URL}/tree/main/{name})"
                    return m.group(0)
                line = re.sub(r"`([A-Za-z0-9_.-]+)/`", link, line)
        out.append(line)
    return out


def trim(lines: list[str]) -> list[str]:
    while lines and not lines[0].strip():
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    out, blank = [], False          # collapse runs of blank lines (outside code)
    in_code = fence_map(lines)
    for line, code in zip(lines, in_code):
        if not code and not line.strip():
            if blank:
                continue
            blank = True
        else:
            blank = False
        out.append(line)
    return out


# --------------------------------------------------------------------------- diagrams

def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def diagram_alt(src: str) -> str:
    first = src.strip().split("\n", 1)[0].strip()
    if first.startswith("sequenceDiagram"):
        names = re.findall(r"^\s*participant\s+\S+\s+as\s+(.+?)\s*$", src, re.M)
        return "Sequence diagram: " + ", ".join(names)
    labels = re.findall(r'\w+\["([^"]+)"\]', src)
    labels = [re.sub(r"<br\s*/?>", " ", l).strip() for l in labels]
    return "Diagram: " + "; ".join(labels) if labels else "Diagram"


class Diagrams:
    """Renders ```mermaid blocks to PNG next to the codelab .md, keeping the sources."""

    def __init__(self, mmdc: str | None, skip: bool):
        self.mmdc, self.skip = mmdc, skip
        self.used: list[str] = []
        DIAGRAM_SRC.mkdir(parents=True, exist_ok=True)

    def render(self, name: str, src: str) -> str:
        mmd, png = DIAGRAM_SRC / f"{name}.mmd", OUT_DIR / f"{name}.png"
        self.used.append(name)
        text = src.rstrip("\n") + "\n"
        changed = not mmd.exists() or mmd.read_text() != text
        if changed:
            mmd.write_text(text)
        if (changed or not png.exists()) and not self.skip:
            if not self.mmdc:
                sys.exit("to_claat: need mermaid-cli to render diagrams: set MMDC=/path/to/mmdc "
                         "(npm install @mermaid-js/mermaid-cli), or pass --no-diagrams")
            cfg = DIAGRAM_SRC / "mermaid-config.json"
            cmd = [self.mmdc, "-q", "-i", str(mmd), "-o", str(png), "-b", "white", "-s", "2"]
            if cfg.exists():
                cmd += ["-c", str(cfg)]
            subprocess.run(cmd, check=True)
            print(f"  rendered {png.relative_to(ROOT)}")
        return png.name

    def transform(self, lines: list[str], step: str) -> list[str]:
        out, i, n = [], 0, 0
        while i < len(lines):
            m = FENCE_RE.match(lines[i])
            if m and m["info"].strip() == "mermaid":
                prefix = m["prefix"]
                body, i = [], i + 1
                while i < len(lines):
                    mm = FENCE_RE.match(lines[i])
                    if mm and mm["prefix"] == prefix and not mm["info"].strip():
                        break
                    body.append(lines[i][len(prefix):])
                    i += 1
                i += 1
                n += 1
                src = "\n".join(body)
                mod = MODULE_RE.match(step)
                name = f"diagram-{'module-' + mod.group(1) if mod else slug(step)}-{n}"
                png = self.render(name, src)
                out.append(f"{prefix}![{diagram_alt(src)}]({png})")
                continue
            out.append(lines[i])
            i += 1
        return out

    def prune(self):
        for p in list(DIAGRAM_SRC.glob("diagram-*.mmd")) + list(OUT_DIR.glob("diagram-*.png")):
            if p.stem not in self.used:
                p.unlink()
                print(f"  removed stale {p.relative_to(ROOT)}")


# --------------------------------------------------------------------------- assembly

def module_minutes(pre: list[str]) -> dict[int, int]:
    """'Modules and time' table: reading + hands-on (first number of each) per module."""
    mins = {}
    for line in pre:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        m = re.match(r"^\[?(\d+)\.", cells[0])
        r, h = re.search(r"(\d+)\s*min", cells[2]), re.search(r"(\d+)", cells[3])
        if m and r and h:
            mins[int(m.group(1))] = int(r.group(1)) + int(h.group(1))
    return mins


def top_block(pre: list[str]) -> tuple[dict[str, str], list[str]]:
    """The README's key/value table under the H1 -> dict; returns the preamble without it."""
    info, rest, in_table = {}, [], False
    for line in pre:
        if line.startswith("| |") or (in_table and line.startswith("|")):
            in_table = True
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0].startswith("**"):
                info[strip_md(cells[0]).lower()] = cells[1]
            continue
        in_table = False
        rest.append(line)
    return info, rest


def module_goal(body: list[str]) -> str:
    """A module's '**Goal:**' line, with a following bullet list folded in."""
    for k, l in enumerate(body):
        if l.startswith("**Goal:**"):
            goal = strip_md(l.split("**Goal:**", 1)[1])
            if goal.endswith(":"):
                items = []
                for nxt in body[k + 1:]:
                    if not nxt.startswith("- "):
                        break
                    items.append(strip_md(nxt[2:]).rstrip(";."))
                goal = goal + " " + "; ".join(items) + "." if items else goal.rstrip(":") + "."
            return goal
    return ""


def overview(pre: list[str], repo_layout: list[str] | None, extra_modules=()) -> list[str]:
    info, pre = top_block(pre)
    pre = [l for l in pre if not l.startswith("# ")]
    # Split the preamble at its first '### ' heading: intro paragraphs, then subsections.
    in_code = fence_map(pre)
    cut = next((i for i, (l, c) in enumerate(zip(pre, in_code)) if not c and l.startswith("### ")), len(pre))
    intro, subsections = pre[:cut], pre[cut:]

    out = ["## Overview", "Duration: 10:00", ""] + trim(intro) + [""]
    build = info.get("you'll build")
    if build:
        out += ["### What you'll build", "", f"You'll build {build}.", ""]
    out += [
        "### What you'll learn", "",
        "- How QNX native message passing works (`MsgSend`, `MsgReceive`, `MsgReply`), and how to see a client's SEND- and REPLY-blocked states with `pidin`",
        "- How to find servers by name with `name_attach()` / `name_open()`, and why `name_attach()`'s default channel can hold a client past its timeout",
        "- How to give a real-time client a hard bound with `SCHED_FIFO`, absolute `clock_nanosleep()` and `TimerTimeout()`",
        "- How the High Availability Manager (HAM) restarts a crashed server in milliseconds, and why its priority-253 pulses need `_NTO_CHF_FIXED_PRIORITY`",
        "- How priority-ordered message queues and priority inheritance protect a real-time client, and what priority inversion looks like when you turn inheritance off",
    ] + [f"- {title}: {goal}" if goal else f"- {title}" for n, title, goal in extra_modules] + [
        "",
        "### What you'll need", "",
        "- A computer running x86_64 Linux (we used Ubuntu 22.04) or an Apple Silicon Mac; Windows via WSL2 should work but we have not tested it",
        "- About 5 GB of free disk space, and QEMU with `qemu-system-aarch64`",
        "- A myQNX account with a QNX SDP 8.0 license. The free non-commercial license works: see the codelab "
        "[How to get a Free Non-commercial QNX License](https://qnx.github.io/codelabs/get-non-commercial-qnx-license/)",
        "- On a Mac, Docker Desktop (the SDP runs in an x86_64 Ubuntu container)",
        "- Some C and a Unix shell. No QNX experience is needed",
        "",
    ]
    out += trim(subsections) + [""]
    out += [
        "### Get the code", "",
        f"All the code, the `verify.sh` scripts and the README this codelab is generated from are in "
        f"[{REPO_URL.split('github.com/')[1]}]({REPO_URL}). "
        f"[FaultLab]({FAULTLAB_URL}) is the companion project: the same techniques as a fault-injection dashboard and CI gate.",
        "",
    ]
    if repo_layout:
        out += trim(repo_layout) + [""]
    return out


def closing(sections, extra_next: list[str]) -> list[str]:
    modules = [(t, b) for t, b in sections if MODULE_RE.match(t)]
    out = ["## Congratulations", "Duration: 1:00", "",
           f"You booted QNX 8.0 in QEMU, built a real-time pipeline on native message passing, "
           f"let HAM heal it, and broke it on purpose in {len(modules)} modules to see which QNX "
           f"mechanism kept it on schedule, and what happened when one was missing.", "",
           "### What we've covered", ""]
    for t, body in modules:
        goal = module_goal(body)
        title = step_title(re.sub(r"^Module\s+\d+:\s*", "", t))
        out.append(f"- **{title}**: {goal}" if goal else f"- {title}")
    out += [""]
    out += ["### Where to go next", ""] + trim(extra_next) + [""]
    more = [f"- [FaultLab]({FAULTLAB_URL}): the same pipeline with a fault-injection agent, a live dashboard, "
            f"a 30 s resilience suite and a CI smoke test."]
    if (ROOT / "FIELD_NOTES.md").exists():
        more.append(f"- [Field notes for the QNX team]({REPO_URL}/blob/main/FIELD_NOTES.md): every sharp edge we hit, "
                    f"with its cause, our reproduction and a suggested fix.")
    more += [
        "- QNX documentation: [QNX OS 8.0 documentation](https://www.qnx.com/developers/docs/8.0/), including the "
        "*Programmer's Guide* chapters on message passing and the High Availability Framework.",
        f"- Found a problem in this codelab? [Open an issue]({REPO_URL}/issues).",
    ]
    out += more + [""]
    return out


def build(args) -> str:
    text = README.read_text()
    lines = text.split("\n")
    pre, sections = split_sections(lines)
    title = next(l[2:].strip() for l in pre if l.startswith("# "))
    minutes = module_minutes(pre)
    diagrams = Diagrams(args.mmdc, args.no_diagrams)

    def body(lines_, step):
        lines_ = drop_rules(lines_)
        lines_ = details_to_subsections(lines_)
        lines_ = callouts_to_asides(lines_)
        lines_ = fix_inline(lines_)
        lines_ = diagrams.transform(lines_, step)
        return trim(lines_)

    meta = dict(METADATA, title=title)
    out = [f"{k}: {v}" for k, v in meta.items()] + ["", "", f"# {title}", ""]

    by_title = {t: b for t, b in sections}
    layout = next((b for t, b in sections if t.lower().startswith("repository layout")), None)
    if layout is not None:
        layout = ["### The repository" if l.startswith("## ") else l for l in layout]
    # Modules past the five the curated "What you'll learn" list covers get a generated bullet.
    extra = [(int(MODULE_RE.match(t).group(1)), step_title(re.sub(r"^Module\s+\d+:\s*", "", t)), module_goal(b))
             for t, b in sections if MODULE_RE.match(t) and int(MODULE_RE.match(t).group(1)) > 5]
    out += body(overview(pre, layout, extra), "overview") + [""]

    handled = {"repository layout", "where to go next"}
    troubleshooting = None
    for t, b in sections:
        low = t.lower()
        if any(low.startswith(h) for h in handled):
            continue
        if low.startswith("troubleshooting"):
            troubleshooting = (t, b)
            continue
        m = MODULE_RE.match(t)
        if m:
            n = int(m.group(1))
            dur = minutes.get(n)
            if dur is None:
                dur = 20
                print(f"  warning: Module {n} has no row in 'Modules and time'; using Duration {dur}:00")
        else:
            dur = 2
            print(f"  note: section {t!r} became its own step")
        out += [f"## {step_title(t)}", f"Duration: {dur}:00", ""] + body(b, t) + [""]

    if troubleshooting:
        out += ["## Troubleshooting", "Duration: 2:00", ""] + body(troubleshooting[1], "troubleshooting") + [""]
    nxt = next((b for t, b in sections if t.lower().startswith("where to go next")), [])
    out += body(closing(sections, nxt), "congratulations")
    diagrams.prune()
    return "\n".join(trim(out)) + "\n"


# --------------------------------------------------------------------------- checks

def check_blocks(readme: str, codelab: str) -> int:
    """Every non-mermaid fenced block of the README must appear, byte for byte, in the codelab."""
    want = collections.Counter(b for b in fenced_blocks(readme) if b[0] != "mermaid")
    have = collections.Counter(fenced_blocks(codelab))
    missing = want - have
    if missing:
        for (info, body), n in missing.items():
            print(f"  MISSING/CHANGED ({info or 'no lang'}, x{n}):\n" + body[:300])
        sys.exit(f"to_claat: {sum(missing.values())} code/output block(s) differ from README.md")
    return sum(want.values())


def check_html(readme: str, index_html: Path) -> int:
    """With --render: every README block (text, bash, c) must appear as a <pre> in the HTML."""
    page = index_html.read_text()
    pres = [html.unescape(re.sub(r"<[^>]+>", "", m)) for m in re.findall(r"<pre[^>]*>(.*?)</pre>", page, re.S)]
    pres = [p.strip("\n") for p in pres]
    bad = []
    for info, body in fenced_blocks(readme):
        if info == "mermaid":
            continue
        if body.strip("\n") not in pres:
            bad.append((info, body))
    if bad:
        for info, body in bad:
            print(f"  NOT IN HTML ({info}):\n" + body[:300])
        sys.exit(f"to_claat: {len(bad)} block(s) are not byte-identical in {index_html.relative_to(ROOT)}")
    return len(pres)


def render(args):
    claat = args.claat or shutil.which("claat")
    if not claat:
        sys.exit("to_claat: --render needs claat (QNX fork: github.com/qnx/tools, claat/; go install) "
                 "on PATH or --claat PATH")
    with tempfile.TemporaryDirectory() as tmp:
        # Relative path, so the exported codelab.json doesn't carry this machine's paths.
        subprocess.run([claat, "export", "-f", "html", "-o", tmp, os.path.relpath(OUT_MD, ROOT)],
                       check=True, cwd=ROOT)
        dest = DOCS_DIR / CODELAB_ID
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(Path(tmp) / CODELAB_ID, dest)
    n = check_html(README.read_text(), DOCS_DIR / CODELAB_ID / "index.html")
    print(f"rendered docs/{CODELAB_ID}/ ({n} <pre> blocks; every README block found byte-identical)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--render", action="store_true", help="also claat-export to docs/ and check the HTML")
    ap.add_argument("--claat", help="path to claat (default: on PATH)")
    ap.add_argument("--mmdc", default=os.environ.get("MMDC") or shutil.which("mmdc"),
                    help="path to mermaid-cli's mmdc (default: $MMDC or on PATH)")
    ap.add_argument("--no-diagrams", action="store_true", help="don't (re)render PNGs")
    args = ap.parse_args()

    OUT_DIR.mkdir(exist_ok=True)
    md = build(args)
    OUT_MD.write_text(md)
    n = check_blocks(README.read_text(), md)
    steps = sum(1 for l in md.split("\n") if l.startswith("## "))
    print(f"wrote {OUT_MD.relative_to(ROOT)}: {steps} steps, {n} code/output blocks byte-identical to README.md")
    if args.render:
        render(args)


if __name__ == "__main__":
    main()
