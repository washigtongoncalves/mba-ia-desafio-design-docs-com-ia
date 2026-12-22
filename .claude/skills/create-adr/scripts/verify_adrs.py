#!/usr/bin/env python3
"""Check docs/adrs/ADR-*.md against the template, the tracker, the transcript and the repository.

Usage, from the repository root:
    python3 verify_adrs.py [--adrs ...] [--tracker ...] [--transcript ...] [--root ...]

Exits with code 1 if there are errors. Warnings do not fail the check.
Section titles and field labels are in Portuguese because the ADRs are.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

SECTIONS = ["Status", "Contexto", "Decisão", "Alternativas Consideradas", "Consequências", "Referências"]
STATUS = r"^(Proposto\b|Aceito\b|Rejeitado\b|Obsoleto\b|Substituído por \[ADR-\d{3}\])"
FILENAME = re.compile(r"ADR-(\d{3})-[a-z0-9]+(?:-[a-z0-9]+)*\.md")
ROW_ID = re.compile(r"ADR-\d{3}(?:-ALT-\d{2})?")
ALT_ID = re.compile(r"\bADR-\d{3}-ALT-\d{2}\b")
LINK = re.compile(r"\]\(([^)\s]*?(ADR-\d{3})[^)\s]*\.md)\)")
STATEMENT = re.compile(r"\[(\d{2}:\d{2})\]\s+([^\W\d_]+)")
PATH_RE = re.compile(r"(?<![\w/.-])((?:src|prisma|tests)/[\w./-]*\w)")
MAX_WORDS = 1000


def norm(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(plain.lower().split())


def sections(md):
    """Content of each '## ' section, plus the header (everything before the first one)."""
    result, current = {"": ""}, ""
    for line in md.splitlines():
        if line.startswith("## "):
            current = norm(line[3:])
            result[current] = ""
        else:
            result[current] += line + "\n"
    return result


def field(text, name):
    m = re.search(rf"^\s*[-*]?\s*\*\*{name}:\*\*[ \t]*(.*)$", text, flags=re.M)
    return m.group(1).strip() if m else None


def tracker_rows(md):
    for line in md.splitlines():
        if line.strip().startswith("|"):
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            if ROW_ID.fullmatch(cells[0]):
                yield cells


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--adrs", default="docs/adrs")
    p.add_argument("--tracker", default="docs/TRACKER.md")
    p.add_argument("--transcript", nargs="+", default=["TRANSCRICAO.md"], help="one or more meetings")
    a = p.parse_args()
    root = Path(a.root)
    folder = root / a.adrs
    errors, warnings = [], []

    if not folder.is_dir():
        sys.exit(f"ERROR: folder not found: {folder}")
    for name in (a.tracker, *a.transcript):
        if not (root / name).is_file():
            sys.exit(f"ERROR: file not found: {root / name}")
    tracker = (root / a.tracker).read_text(encoding="utf-8")
    transcript = "\n".join((root / t).read_text(encoding="utf-8") for t in a.transcript)
    statements = set(re.findall(r"^\[(\d{2}:\d{2})\] ([^\W\d_]+):", transcript, flags=re.M))

    adrs, expected = {}, {}
    for file in sorted(folder.rglob("*.md")):
        if file.name == "README.md":
            continue
        m = FILENAME.fullmatch(file.name)
        if not m or file.parent != folder:
            errors.append(f"Not in the {a.adrs}/ADR-NNN-titulo-em-kebab-case.md format: {file.relative_to(root)}")
            continue
        adr = f"ADR-{m.group(1)}"
        if adr in adrs:
            errors.append(f"Number used twice: {adr}")
            continue
        adrs[adr] = (file, file.read_text(encoding="utf-8"))
    if not adrs:
        sys.exit("ERROR: no ADR found")

    numbers = sorted(int(i[4:]) for i in adrs)
    if numbers != list(range(1, len(numbers) + 1)):
        warnings.append(f"Numbering has gaps: {', '.join(sorted(adrs))}")
    if not 5 <= len(adrs) <= 8:
        warnings.append(f"The challenge asks for 5 to 8 ADRs, found {len(adrs)}")
    if not any((root / f).is_file() for _, t in adrs.values() for f in PATH_RE.findall(t)):
        warnings.append("No ADR references an existing code file (the challenge asks for at least one)")

    links = {}
    for adr, (file, text) in adrs.items():
        def err(msg):
            errors.append(f"{adr}: {msg}")

        sec = sections(text)
        header = sec[""]
        if not re.search(rf"^# {adr}: \S", header, flags=re.M):
            err(f"title is not '# {adr}: ...'")
        for s in SECTIONS:
            if norm(s) not in sec:
                err(f"missing section: {s}")
            elif not sec[norm(s)].strip():
                err(f"empty section: {s}")

        status = sec.get("status", "").strip()
        values = re.findall(STATUS, status, flags=re.M)
        if status and (len(values) != 1 or not re.match(STATUS, status)):
            err(f"invalid status, expected exactly one value: {status}")
        if field(header, "Status"):
            err("status in the header, it belongs only in the 'Status' section")
        if not field(header, "Data"):
            err("missing date")

        alternatives = re.split(r"^### ", sec.get(norm("Alternativas Consideradas"), ""), flags=re.M)[1:]
        if not alternatives:
            err("no alternative")
        if len(alternatives) > 3:
            warnings.append(f"{adr}: {len(alternatives)} alternatives, at most 3 recommended")
        expected[adr] = file
        for alt in alternatives:
            title = alt.splitlines()[0]
            m = re.match(rf"({adr}-ALT-\d{{2}}): \S", title)
            if not m:
                err(f"alternative without an {adr}-ALT-NN ID: {title}")
                continue
            if m.group(1) in expected:
                err(f"alternative ID used twice: {m.group(1)}")
            expected[m.group(1)] = file
            for f in ("Prós", "Contras", "Por que não"):
                if not field(alt, f):
                    err(f"{m.group(1)} without '{f}'")

        consequences = sec.get(norm("Consequências"), "")
        for part in ("Positivas", "Negativas"):
            m = re.search(rf"^### {part}\s*\n(.*?)(?=^### |^\*\*Trade-off|\Z)", consequences, flags=re.M | re.S)
            if not m or not m.group(1).strip():
                err(f"no {part.lower()} consequences")
        if not field(consequences, "Trade-off"):
            err("missing trade-off")

        links[adr] = set()
        for target, other in LINK.findall(text):
            if not (file.parent / target).is_file():
                err(f"broken link: {target}")
            elif other != adr:
                links[adr].add(other)
        for f in sorted(set(STATEMENT.findall(text))):
            if f not in statements:
                err(f"statement not found in the transcript: [{f[0]}] {f[1]}")
        for f in sorted(set(PATH_RE.findall(text))):
            if not (root / f).exists():
                err(f"mentions a file that does not exist: {f}")

        if "```" in text:
            warnings.append(f"{adr}: has a code block (implementation detail belongs in the FDD)")
        if "—" in text:
            warnings.append(f"{adr}: uses an em dash in {text.count('—')} place(s)")
        if len(text.split()) > MAX_WORDS:
            warnings.append(f"{adr}: {len(text.split())} words, more than {MAX_WORDS}")

    for adr, others in sorted(links.items()):
        for other in sorted(others):
            if adr not in links.get(other, set()):
                errors.append(f"{adr} links to {other}, but {other} does not link back")
        header = sections(adrs[adr][1])[""]
        replaced = re.findall(r"\[(ADR-\d{3})\]", field(header, "Substitui") or "")
        for old in replaced:
            if old in adrs and f"Substituído por [{adr}]" not in sections(adrs[old][1]).get("status", ""):
                errors.append(f"{adr} replaces {old}, but the status of {old} does not say so")

    rows = list(tracker_rows(tracker))
    in_tracker = [c[0] for c in rows]
    for i in sorted(set(expected) - set(in_tracker)):
        errors.append(f"ID without a tracker row: {i}")
    for i in sorted(set(in_tracker) - set(expected)):
        errors.append(f"Tracker row without an item in the ADRs: {i}")
    for i in sorted({i for i in in_tracker if in_tracker.count(i) > 1}):
        errors.append(f"Duplicate ID in the tracker: {i}")
    for c in rows:
        if len(c) != 6:
            errors.append(f"Tracker row with {len(c)} columns instead of 6: {c[0]}")
            continue
        source, location = c[4], c[5].replace("`", "")
        if c[0] in expected and c[1] != expected[c[0]].relative_to(root).as_posix():
            errors.append(f"{c[0]}: tracker points to the wrong document: {c[1]}")
        if source == "TRANSCRICAO":
            cited = STATEMENT.findall(location)
            if not cited:
                errors.append(f"{c[0]}: location not in the [hh:mm] Name format: {location}")
            for f in cited:
                if f not in statements:
                    errors.append(f"{c[0]}: statement not found in the transcript: [{f[0]}] {f[1]}")
        elif source == "CODIGO":
            for f in re.split(r";\s*", location):
                if not (root / f.split(":")[0]).exists():
                    errors.append(f"{c[0]}: file does not exist: {f}")
        else:
            errors.append(f"{c[0]}: invalid source: {source}")

    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARNING:", w)
    print(f"\n{len(adrs)} ADRs, {len(expected) - len(adrs)} alternatives, {len(rows)} tracker rows")
    print("FAILED" if errors else "PASSED", f"({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
