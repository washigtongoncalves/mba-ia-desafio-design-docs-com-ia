#!/usr/bin/env python3
"""Check docs/RFC.md against the template, the tracker, the transcript and the repository.

Usage, from the repository root:
    python3 verify_rfc.py [--rfc ...] [--tracker ...] [--transcript ...] [--adrs ...] [--root ...]

Exits with code 1 if there are errors. Warnings do not fail the check.
Section titles and field labels are in Portuguese because the RFC is.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

SECTIONS = [
    "Metadados",
    "Resumo executivo (TL;DR)",
    "Contexto e problema",
    "Proposta técnica",
    "Alternativas consideradas",
    "Questões em aberto",
    "Impacto e riscos",
    "Decisões relacionadas",
]
MAX_WORDS = 1300  # about 4 A4 pages, measured on rendered documents in this format
STATUS = ("rascunho", "em revisao", "aprovado", "rejeitado", "substituido")
ID = re.compile(r"\bRFC-(?:PROP|ALT|QA|IMP|RISCO)-\d{2}\b")
ANY_ID = re.compile(r"\bRFC-[A-Z]+-\d+\b")
STATEMENT = re.compile(r"\[(\d{2}:\d{2})\]\s+([^\W\d_]+)")
PATH_RE = re.compile(r"(?<![\w/.-])((?:src|prisma|tests|docs)/[\w./-]*\w)")
LINK = re.compile(r"\]\((?!https?:|#|mailto:)([^)#\s]+)")
FENCE = re.compile(r"^```(\w*)[^\n]*\n(.*?)^```", flags=re.M | re.S)


def norm(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(plain.lower().split())


def sections(md):
    """(title, content) of each '## ' section, without its number. Ignores headings in code blocks."""
    result, in_code = [], False
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith("## "):
            result.append([norm(re.sub(r"^\d+\.\s*", "", line[3:])), ""])
        elif result:
            result[-1][1] += line + "\n"
    return result


def blocks(text, prefix):
    """(ID, heading, body) of each '### RFC-<prefix>-NN' block."""
    for part in re.split(r"^(?=### )", text, flags=re.M):
        m = re.match(rf"### (RFC-{prefix}-\d{{2}})\b([^\n]*)\n?(.*)", part, flags=re.S)
        if m:
            yield m.groups()


def table_rows(text):
    for line in text.splitlines():
        if line.strip().startswith("|"):
            yield [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def field(body, name):
    m = re.search(rf"\*\*{re.escape(name)}:?\*\*:?[ \t]*(.*)", body)
    return m.group(1).strip() if m else ""


def word_count(md):
    """Words a reader goes through: no diagrams, link targets or table rules."""
    text = FENCE.sub(" ", md)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return len([w for w in text.split() if re.search(r"\w", w)])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--rfc", default="docs/RFC.md")
    p.add_argument("--tracker", default="docs/TRACKER.md")
    p.add_argument("--transcript", default="TRANSCRICAO.md")
    p.add_argument("--adrs", default="docs/adrs")
    a = p.parse_args()
    root = Path(a.root)
    errors, warnings = [], []

    texts = {}
    for name in ("rfc", "tracker", "transcript"):
        file = root / getattr(a, name)
        if not file.is_file():
            sys.exit(f"ERROR: file not found: {file}")
        texts[name] = file.read_text(encoding="utf-8")
    rfc, transcript = texts["rfc"], texts["transcript"]
    found = sections(rfc)
    sec = dict(found)
    get = lambda title: sec.get(norm(title), "")

    # Sections
    expected = [norm(s) for s in SECTIONS]
    for s in SECTIONS:
        if norm(s) not in sec:
            errors.append(f"Missing section: {s}")
        elif not get(s).strip(" -\n"):
            errors.append(f"Empty section: {s}")
    order = [t for t, _ in found if t in expected]
    if order != [t for t in expected if t in order]:
        errors.append("Sections out of order")
    for t, _ in found:
        if t not in expected:
            warnings.append(f"Section outside the template: {t}")

    # Metadata
    meta = {norm(c[0].strip("* ")): c[1] for c in table_rows(get("Metadados")) if len(c) > 1}
    for f in ("Autor", "Status", "Data", "Revisores"):
        if not meta.get(norm(f)):
            errors.append(f"Metadata without '{f}'")
    if meta.get("status") and not norm(meta["status"].strip("*")).startswith(STATUS):
        warnings.append(f"Unusual status: {meta['status']}")
    people = re.search(r"\*\*Participantes:\*\*(.*?)\n\s*\n", transcript, flags=re.S)
    for person in re.findall(r"([^\W\d_]+)[^,(\n]*\(", people.group(1)) if people else []:
        if norm(person) not in norm(meta.get("revisores", "") + " " + meta.get("autor", "")):
            warnings.append(f"Participant is not among the reviewers: {person}")

    # Proposal
    proposal = get("Proposta técnica")
    props = [c for c in table_rows(proposal) if re.fullmatch(r"RFC-PROP-\d{2}", c[0].strip("*` "))]
    if not props:
        errors.append("Proposal without rows in the 'RFC-PROP-NN' format")
    if "```mermaid" not in proposal:
        warnings.append("Proposal without a diagram")

    # Alternatives
    alts = [c for c in table_rows(get("Alternativas consideradas")) if re.fullmatch(r"RFC-ALT-\d{2}", c[0].strip("*` "))]
    if len(alts) < 2:
        errors.append(f"The challenge asks for at least 2 discarded alternatives, found {len(alts)}")
    for c in alts:
        if len(c) != 4 or not all(c):
            errors.append(f"{c[0]}: alternative needs a name, what we would gain and why it was turned down")
        if not STATEMENT.search(c[-1]):
            warnings.append(f"{c[0]}: no statement shows that the team discussed it")

    # Open questions
    questions = list(blocks(get("Questões em aberto"), "QA"))
    raised = 0
    for i, title, body in questions:
        if not title.strip().endswith("?"):
            warnings.append(f"{i}: the title is not a question")
        for f in ("Origem", "Recomendação", "Quem responde"):
            if not field(body, f):
                errors.append(f"{i}: missing '{f}'")
        if "reuniao" in norm(field(body, "Origem")) and STATEMENT.search(field(body, "Origem")):
            raised += 1
    if len(questions) < 2:
        errors.append(f"The challenge asks for at least 2 open questions, found {len(questions)}")
    elif raised < 2:
        warnings.append(f"The challenge asks for 2 questions postponed or left open in the meeting, found {raised}: "
                        "look again, but do not relabel the ones you raised")
    if len(questions) > 5:
        warnings.append(f"{len(questions)} open questions: reviewers will not answer them all")

    # Impact and risks
    impact = list(table_rows(get("Impacto e riscos")))
    if not any(re.fullmatch(r"RFC-IMP-\d{2}", c[0].strip("*` ")) for c in impact):
        errors.append("No impact in the 'RFC-IMP-NN' format")
    risks = [c for c in impact if re.fullmatch(r"RFC-RISCO-\d{2}", c[0].strip("*` "))]
    if not risks:
        errors.append("No risk in the 'RFC-RISCO-NN' format")
    for c in risks:
        if len(c) != 5 or not all(c):
            errors.append(f"{c[0]}: risk needs probability, impact and mitigation")

    # ADRs
    adrs = sorted(f.name for f in (root / a.adrs).glob("ADR-*.md")) if (root / a.adrs).is_dir() else []
    related = get("Decisões relacionadas")
    linked = {Path(l).name for l in LINK.findall(related)}
    if adrs:
        if len(linked & set(adrs)) < min(2, len(adrs)):
            errors.append("'Decisões relacionadas' must link at least 2 ADRs")
        for f in adrs:
            if f not in linked:
                warnings.append(f"ADR not mentioned in 'Decisões relacionadas': {f}")
    else:
        warnings.append("There are no ADRs yet, and the challenge asks for links to at least 2")

    # Length and implementation detail
    words = word_count(rfc)
    if words > MAX_WORDS:
        errors.append(f"{words} words, above {MAX_WORDS} (about 4 pages): cut what belongs in the ADRs or the FDD")
    for lang, _ in FENCE.findall(rfc):
        if lang != "mermaid":
            warnings.append(f"Code block ({lang or 'no language'}): implementation detail belongs in the FDD")

    # Tracker
    all_rows = [c for c in table_rows(texts["tracker"]) if re.match(r"`?[A-Z]+-", c[0])]
    rows = [[c.strip("` ") for c in r] for r in all_rows if r[0].strip("` ").startswith("RFC-")]
    in_tracker = [c[0] for c in rows]
    in_rfc = set(ID.findall(rfc))
    for i in sorted(set(ANY_ID.findall(rfc)) - in_rfc):
        errors.append(f"ID outside the scheme: {i}")
    for i in sorted(in_rfc - set(in_tracker)):
        errors.append(f"ID without a tracker row: {i}")
    for i in sorted(set(in_tracker) - in_rfc):
        errors.append(f"Tracker row without an item in the RFC: {i}")
    for i in sorted({i for i in in_tracker if in_tracker.count(i) > 1}):
        errors.append(f"Duplicate ID in the tracker: {i}")

    statements = set(re.findall(r"^\[(\d{2}:\d{2})\] ([^\W\d_]+):", transcript, flags=re.M))
    for c in rows:
        if len(c) != 6:
            errors.append(f"Tracker row with {len(c)} columns instead of 6: {c[0]}")
            continue
        origin, location = c[4], c[5].replace("`", "")
        if origin == "TRANSCRICAO":
            cited = STATEMENT.findall(location)
            if not cited:
                errors.append(f"{c[0]}: location not in the [hh:mm] Name format: {location}")
            for f in cited:
                if f not in statements:
                    errors.append(f"{c[0]}: statement not found in the transcript: [{f[0]}] {f[1]}")
        elif origin == "CODIGO":
            for file in re.split(r";\s*", location):
                if not (root / file.split(":")[0]).exists():
                    errors.append(f"{c[0]}: file does not exist: {file}")
        else:
            errors.append(f"{c[0]}: invalid source: {origin}")

    # Statements, files, links and style
    for f in sorted(set(STATEMENT.findall(rfc))):
        if f not in statements:
            errors.append(f"RFC cites a statement not found in the transcript: [{f[0]}] {f[1]}")
    for file in sorted(set(PATH_RE.findall(rfc))):
        if not (root / file).exists():
            errors.append(f"RFC mentions a file that does not exist: {file}")
    base = (root / a.rfc).parent
    for link in sorted(set(LINK.findall(rfc))):
        if not (base / link).exists():
            errors.append(f"Broken link: {link}")
    if "—" in rfc:
        warnings.append(f"RFC uses an em dash in {rfc.count('—')} place(s)")

    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARNING:", w)
    print(f"\n{words} words, {len(props)} proposal rows, {len(alts)} alternatives, {len(questions)} open questions "
          f"({raised} from the meeting), {len(risks)} risks, {len(linked & set(adrs))}/{len(adrs)} ADRs linked, "
          f"{len(rows)} tracker rows")
    print("FAILED" if errors else "PASSED", f"({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
