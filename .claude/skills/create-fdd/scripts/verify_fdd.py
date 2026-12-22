#!/usr/bin/env python3
"""Check docs/FDD.md against the template, the tracker, the transcript and the repository.

Usage, from the repository root:
    python3 verify_fdd.py [--fdd ...] [--tracker ...] [--transcript ...] [--root ...] [--error-prefix WEBHOOK_]

Exits with code 1 if there are errors. Warnings do not fail the check.
Section titles and field labels are in Portuguese because the FDD is.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

SECTIONS = [
    "Contexto e motivação técnica",
    "Objetivos técnicos",
    "Escopo e exclusões",
    "Fluxos detalhados e diagramas",
    "Contratos públicos",
    "Erros, exceções e fallback",
    "Observabilidade",
    "Dependências e compatibilidade",
    "Critérios de aceite técnicos",
    "Riscos e mitigação",
    "Integração com o sistema existente",
]
ID = re.compile(r"\bFDD-[A-Z]+-\d{2,}\b")
STATEMENT = re.compile(r"\[(\d{2}:\d{2})\]\s+([^\W\d_]+)")
PATH_RE = re.compile(r"(?<![\w/.-])((?:src|prisma|tests|docs)/[\w./-]*\w)")
LINK = re.compile(r"\]\((?!https?:|#|mailto:)([^)#\s]+)")
CODE = re.compile(r"`([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)`")


def norm(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(plain.lower().split())


def sections(md):
    """Content of each '## ' section, without its number. Ignores headings in code blocks."""
    result, current, in_code = {}, None, False
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith("## "):
            current = norm(re.sub(r"^\d+\.\s*", "", line[3:]))
            result[current] = ""
        elif current is not None:
            result[current] += line + "\n"
    return result


def blocks(text, prefix):
    """(ID, heading, body) of each '### FDD-<prefix>-NN' block."""
    for part in re.split(r"^(?=### )", text, flags=re.M):
        m = re.match(rf"### (FDD-{prefix}-\d{{2,}})\b(.*)", part)
        if m:
            yield m.group(1), m.group(2), part


def table_rows(text):
    for line in text.splitlines():
        if line.strip().startswith("|"):
            yield [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--fdd", default="docs/FDD.md")
    p.add_argument("--tracker", default="docs/TRACKER.md")
    p.add_argument("--transcript", default="TRANSCRICAO.md")
    p.add_argument("--error-prefix", default="WEBHOOK_", help="prefix of the feature's own error codes")
    a = p.parse_args()
    root = Path(a.root)
    errors, warnings = [], []

    texts = {}
    for name in ("fdd", "tracker", "transcript"):
        file = root / getattr(a, name)
        if not file.is_file():
            sys.exit(f"ERROR: file not found: {file}")
        texts[name] = file.read_text(encoding="utf-8")
    fdd = texts["fdd"]
    sec = sections(fdd)
    get = lambda title: sec.get(norm(title), "")

    for s in SECTIONS:
        if norm(s) not in sec:
            errors.append(f"Missing section: {s}")
        elif not get(s).strip(" -\n"):
            errors.append(f"Empty section: {s}")

    # Flows
    flows = list(blocks(get("Fluxos detalhados e diagramas"), "FLUXO"))
    if not flows:
        errors.append("No flow in the '### FDD-FLUXO-NN: name' format")

    # Contracts
    endpoints = 0
    contracts = list(blocks(get("Contratos públicos"), "CONTRATO"))
    if not contracts:
        errors.append("No contract in the '### FDD-CONTRATO-NN: name' format")
    for cid, _, body in contracts:
        kind = re.search(r"\*\*Tipo:\*\*\s*(\S+)", body)
        if not kind:
            errors.append(f"{cid}: missing 'Tipo'")
            continue
        if norm(kind.group(1)).startswith("endpoint"):
            endpoints += 1
            for field in ("Requisição", "Resposta", "Status"):
                if not re.search(rf"\*\*{field}\b", body):
                    errors.append(f"{cid}: endpoint without '{field}'")
            status = body.split("**Status")[-1]
            if "**Status" in body and not re.search(r"\b[1-5]\d\d\b", status):
                errors.append(f"{cid}: no status code listed")
    if endpoints < 4:
        warnings.append(f"The challenge asks for at least 4 HTTP endpoints, found {endpoints}")
    for n, block in enumerate(re.findall(r"^```json\s*\n(.*?)^```", fdd, flags=re.M | re.S), 1):
        try:
            json.loads(block)
        except ValueError as e:
            errors.append(f"JSON example {n} is not valid: {e}")

    # Error matrix
    err = get("Erros, exceções e fallback")
    matrix = {}
    for cells in table_rows(err):
        if re.fullmatch(r"FDD-ERRO-\d{2,}", cells[0].strip("*` ")):
            if len(cells) != 5:
                errors.append(f"{cells[0]}: error row with {len(cells)} columns instead of 5")
            for code in CODE.findall(cells[1] if len(cells) > 1 else ""):
                matrix[code] = cells[0]
    if not matrix:
        errors.append("Error matrix without rows in the 'FDD-ERRO-NN' format")
    source = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in (root / "src").rglob("*.ts"))
    for code, eid in sorted(matrix.items()):
        if not code.startswith(a.error_prefix) and code not in source:
            errors.append(f"{eid}: code without the prefix {a.error_prefix} and not found in src/: {code}")
    if matrix and not any(c.startswith(a.error_prefix) for c in matrix):
        warnings.append(f"No error code starts with {a.error_prefix}")
    config = set(CODE.findall("\n".join(l for l in fdd.splitlines() if "FDD-CFG-" in l)))
    outside = get("Contratos públicos") + get("Critérios de aceite técnicos") + get("Fluxos detalhados e diagramas")
    for code in sorted({c for c in CODE.findall(outside) if c.startswith(a.error_prefix)} - set(matrix) - config):
        warnings.append(f"{code} is used in the document but is not in the error matrix")

    # Observability
    obs = norm(get("Observabilidade"))
    for topic in ("metricas", "logs", "tracing"):
        if topic not in obs:
            errors.append(f"Observability does not cover: {topic}")

    # Risks
    for rid, _, body in blocks(get("Riscos e mitigação"), "RISCO"):
        for field in ("Probabilidade", "Impacto", "Mitigação", "Plano de contingência"):
            if f"**{field}:**" not in body:
                errors.append(f"{rid}: missing '{field}'")

    # Integration
    real = {f for f in PATH_RE.findall(get("Integração com o sistema existente")) if (root / f).is_file()}
    if len(real) < 4:
        errors.append(f"The integration section must name at least 4 real files, found {len(real)}")

    # Tracker
    all_rows = [c for c in table_rows(texts["tracker"]) if re.match(r"`?[A-Z]+-", c[0])]
    rows = [[c.strip("` ") for c in r] for r in all_rows if ID.fullmatch(r[0].strip("` "))]
    in_tracker = [c[0] for c in rows]
    in_fdd = set(ID.findall(fdd))
    for i in sorted(in_fdd - set(in_tracker)):
        errors.append(f"ID without a tracker row: {i}")
    for i in sorted(set(in_tracker) - in_fdd):
        errors.append(f"Tracker row without an item in the FDD: {i}")
    for i in sorted({i for i in in_tracker if in_tracker.count(i) > 1}):
        errors.append(f"Duplicate ID in the tracker: {i}")

    statements = set(re.findall(r"^\[(\d{2}:\d{2})\] ([^\W\d_]+):", texts["transcript"], flags=re.M))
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
    from_transcript = sum(1 for c in all_rows if len(c) > 4 and c[4] == "TRANSCRICAO")
    if all_rows and from_transcript / len(all_rows) < 0.7:
        warnings.append(f"Only {from_transcript / len(all_rows):.0%} of the whole tracker comes from the transcript "
                        "(the challenge asks for 70% once every document is ready)")

    # Files, links and style
    for f in STATEMENT.findall(fdd):
        if f not in statements:
            errors.append(f"FDD cites a statement not found in the transcript: [{f[0]}] {f[1]}")
    for file in sorted(set(PATH_RE.findall(fdd))):
        if not (root / file).exists():
            errors.append(f"FDD mentions a file that does not exist: {file}")
    base = (root / a.fdd).parent
    for link in sorted(set(LINK.findall(fdd))):
        if not (base / link).exists():
            errors.append(f"Broken link: {link}")
    if "—" in fdd:
        warnings.append(f"FDD uses an em dash in {fdd.count('—')} place(s)")

    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARNING:", w)
    print(f"\n{len(flows)} flows, {len(contracts)} contracts ({endpoints} endpoints), {len(matrix)} error codes, "
          f"{len(real)} integrated files, {fdd.count('(proposta)')} proposals, {len(in_fdd)} IDs, {len(rows)} tracker rows")
    print("FAILED" if errors else "PASSED", f"({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
