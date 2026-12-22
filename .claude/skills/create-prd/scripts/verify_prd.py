#!/usr/bin/env python3
"""Check docs/PRD.md against the template, the tracker, the transcript and the repository.

Usage, from the repository root:
    python3 verify_prd.py [--prd ...] [--tracker ...] [--transcript ...] [--root ...]

Exits with code 1 if there are errors. Warnings do not fail the check.
Section titles and field labels are in Portuguese because the PRD is.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

SECTIONS = [
    "Resumo e contexto da feature",
    "Problema e motivação",
    "Público-alvo e cenários de uso",
    "Objetivos e métricas de sucesso",
    "Escopo",
    "Requisitos funcionais",
    "Requisitos não funcionais",
    "Arquitetura e abordagem",
    "Decisões e trade-offs principais",
    "Dependências",
    "Riscos e mitigação",
    "Critérios de aceitação",
    "Estratégia de testes e validação",
]
ID = re.compile(r"\bPRD-[A-Z]+-\d{2,}\b")
STATEMENT = re.compile(r"\[(\d{2}:\d{2})\]\s+([^\W\d_]+)")
PATH_RE = re.compile(r"(?<![\w/.-])((?:src|prisma|tests|docs)/[\w./-]*\w)")


def norm(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(plain.lower().split())


def sections(md):
    """Content of each '## ' section, ignoring code blocks."""
    result, current, in_code = {}, None, False
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith("## "):
            current = norm(line[3:])
            result[current] = ""
        elif current is not None:
            result[current] += line + "\n"
    return result


def tracker_rows(md):
    for line in md.splitlines():
        if line.strip().startswith("|"):
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            if ID.fullmatch(cells[0]):
                yield cells


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--prd", default="docs/PRD.md")
    p.add_argument("--tracker", default="docs/TRACKER.md")
    p.add_argument("--transcript", default="TRANSCRICAO.md")
    a = p.parse_args()
    root = Path(a.root)
    errors, warnings = [], []

    texts = {}
    for name in ("prd", "tracker", "transcript"):
        file = root / getattr(a, name)
        if not file.is_file():
            sys.exit(f"ERROR: file not found: {file}")
        texts[name] = file.read_text(encoding="utf-8")
    prd = texts["prd"]
    sec = sections(prd)

    for s in SECTIONS:
        if norm(s) not in sec:
            errors.append(f"Missing section: {s}")
        elif not sec[norm(s)].strip(" -\n"):
            errors.append(f"Empty section: {s}")

    def ids(prefix, section):
        return sorted(set(re.findall(rf"\bPRD-{prefix}-\d{{2,}}\b", sec.get(norm(section), ""))))

    frs = ids("FR", "Requisitos funcionais")
    if len(frs) < 8:
        warnings.append(f"The challenge asks for at least 8 functional requirements, found {len(frs)}")
    out_of_scope = ids("OUT", "Escopo")
    if len(out_of_scope) < 2:
        warnings.append(f"The challenge asks for at least 2 out-of-scope items, found {len(out_of_scope)}")

    goals = [l for l in sec.get(norm("Objetivos e métricas de sucesso"), "").splitlines() if "PRD-OBJ-" in l]
    targets = [l.strip().strip("|").split("|")[-1] for l in goals]
    if not any(re.search(r"\d", m) for m in targets):
        warnings.append("No goal has a numeric target")

    risks = re.split(r"^### ", sec.get(norm("Riscos e mitigação"), ""), flags=re.M)[1:]
    if len(risks) < 2:
        warnings.append(f"The challenge asks for at least 2 risks, found {len(risks)}")
    for r in risks:
        for field in ("Probabilidade", "Impacto", "Mitigação", "Plano de contingência"):
            if f"**{field}:**" not in r:
                errors.append(f"Risk without '{field}': {r.splitlines()[0]}")

    rows = list(tracker_rows(texts["tracker"]))
    in_tracker = [c[0] for c in rows]
    in_prd = set(ID.findall(prd))
    for i in sorted(in_prd - set(in_tracker)):
        errors.append(f"ID without a tracker row: {i}")
    for i in sorted(set(in_tracker) - in_prd):
        errors.append(f"Tracker row without an item in the PRD: {i}")
    for i in sorted({i for i in in_tracker if in_tracker.count(i) > 1}):
        errors.append(f"Duplicate ID in the tracker: {i}")

    statements = set(re.findall(r"^\[(\d{2}:\d{2})\] ([^\W\d_]+):", texts["transcript"], flags=re.M))
    from_transcript = 0
    for c in rows:
        if len(c) != 6:
            errors.append(f"Tracker row with {len(c)} columns instead of 6: {c[0]}")
            continue
        source, location = c[4], c[5].replace("`", "")
        if source == "TRANSCRICAO":
            from_transcript += 1
            cited = STATEMENT.findall(location)
            if not cited:
                errors.append(f"{c[0]}: location not in the [hh:mm] Name format: {location}")
            for f in cited:
                if f not in statements:
                    errors.append(f"{c[0]}: statement not found in the transcript: [{f[0]}] {f[1]}")
        elif source == "CODIGO":
            for file in re.split(r";\s*", location):
                if not (root / file.split(":")[0]).exists():
                    errors.append(f"{c[0]}: file does not exist: {file}")
        else:
            errors.append(f"{c[0]}: invalid source: {source}")
    if rows and from_transcript / len(rows) < 0.7:
        warnings.append(f"Only {from_transcript / len(rows):.0%} of the PRD rows come from the transcript (the whole tracker needs 70%)")

    for file in sorted(set(PATH_RE.findall(prd))):
        if not (root / file).exists():
            errors.append(f"PRD mentions a file that does not exist: {file}")
    if "—" in prd:
        warnings.append(f"PRD uses an em dash in {prd.count('—')} place(s)")

    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARNING:", w)
    print(f"\n{len(frs)} functional requirements, {len(out_of_scope)} out-of-scope items, {len(risks)} risks, "
          f"{len(in_prd)} IDs, {len(rows)} tracker rows")
    print("FAILED" if errors else "PASSED", f"({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
