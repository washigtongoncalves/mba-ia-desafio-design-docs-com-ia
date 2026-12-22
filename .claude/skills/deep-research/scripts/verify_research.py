#!/usr/bin/env python3
"""Check a Deep Research Document: structure, references, candidate ADRs and content kept from the notes.

Usage, from the repository root:
    python3 verify_research.py docs/research/<tema>/deep-research.md [--notes FILE ...]
                               [--transcript TRANSCRICAO.md] [--root .]

--notes takes the text files the document was built from (.md or .txt).
Exits with code 1 if there are errors. Warnings do not fail the check.
Section titles and field labels are in Portuguese because the document is.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

SECTIONS = [
    "Contexto e Motivação",
    "Fundamentos e Conceitos-Chave",
    "Panorama e Abordagens Existentes",
    "Arquiteturas e Modelos de Aplicação",
    "Estratégias, Algoritmos e Mecanismos",
    "Tecnologias, Frameworks e Ferramentas",
    "Boas Práticas e Diretrizes Técnicas",
    "Métricas e Critérios de Avaliação",
    "Casos de Uso e Aplicações Reais",
    "Riscos, Desafios e Limitações",
    "Considerações de Segurança, Confiabilidade e Governança",
    "Tendências e Evolução Futura",
    "Impactos e Relações com o Ecossistema",
    "Decisões e Oportunidades Técnicas (ADRs Candidatos)",
    "Próximos Passos e Aplicação Prática",
    "Referências e Leituras Recomendadas",
]
STATUS = ("decidido na reuniao", "em aberto na reuniao", "so da pesquisa")
FIELDS = ("Situação", "Alternativas", "Critérios de escolha", "O que a pesquisa indica")
STATEMENT = re.compile(r"\[(\d{2}:\d{2})\]\s+([^\W\d_]+)")
PATH_RE = re.compile(r"(?<![\w/.-])((?:src|prisma|tests|docs)/[\w./-]*\w)")
URL = re.compile(r"https?://[^\s<>\"'`|\]]+")
REF = re.compile(r"\[(R\d+(?:\s*[,;]\s*R\d+)*)\]")
NUMBER = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*")
CODE = re.compile(r"`([^`\n]+)`")
LEFTOVER = re.compile(r"cite?turn\d+\w+|turn\d+(?:search|view|fetch)\d+|oaicite|contentReference|【[^】]*】")
PAGE = re.compile(r"^\W*p[áa]gina\s+\d+(?:\s+de\s+\d+)?\W*$", re.I | re.M)
STOP = set("para como mais esta este isso pela pelo entre quando cada onde sobre tambem sao uma dos das com que "
           "por nao the and for with that this from are was were".split())


def norm(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(plain.lower().split())


def urls(text):
    found = set()
    for u in URL.findall(text):
        u = u.rstrip(".,;:*_")
        while u.endswith(")") and u.count(")") > u.count("("):
            u = u[:-1].rstrip(".,;:*_")
        found.add(u.rstrip("/"))
    return found


def headings(md):
    """(title, body) of each '## ' heading, ignoring code blocks."""
    result, in_code = [], False
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"## ", line):
            result.append([line[3:].strip(), ""])
        elif result:
            result[-1][1] += line + "\n"
    return result


def digits(token):
    return re.sub(r"[.,]", "", token)


def words(text):
    """Word stems, so that small changes in wording still match."""
    return {w[:6] for w in re.findall(r"[a-z]{4,}", norm(URL.sub(" ", text))) if w not in STOP}


def clean_notes(text):
    text = LEFTOVER.sub(" ", PAGE.sub("", text))
    return re.sub(r"\[\^?\d+(?:\s*[,-]\s*\d+)*\](?!\()", " ", text)


def passages(text):
    """Content lines of the notes, without headings, list markers and table rules."""
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*+>]|\d+[.)])\s+", "", line).strip()
        if line and not line.startswith(("#", "```")) and re.search(r"\w", line):
            yield line


def check_notes(notes, doc, name, errors, warnings):
    notes = clean_notes(notes)
    for u in sorted(urls(notes) - urls(doc)):
        errors.append(f"{name}: address missing from the document: {u}")

    in_doc = {digits(n) for n in NUMBER.findall(doc)}
    for line in passages(notes):
        lost = [n for n in NUMBER.findall(REF.sub(" ", URL.sub(" ", line))) if digits(n) not in in_doc]
        if lost:
            errors.append(f"{name}: number missing from the document: {', '.join(lost)} in \"{line[:110]}\"")

    flat = " ".join(doc.split())
    for code in sorted({c.strip() for c in CODE.findall(notes)}):
        if " ".join(code.split()) not in flat:
            errors.append(f"{name}: code missing from the document: `{code}`")

    # A passage counts as kept when some block of the document has most of its words.
    blocks = [words(b) for b in re.split(r"\n\s*\n|\n(?=\s*(?:[-*|]|\d+\.)\s)", doc)]
    blocks += [words(b) for b in re.split(r"\n\s*\n", doc)]
    checked, weak = 0, []
    for line in passages(notes):
        w = words(line)
        if len(w) < 5:
            continue
        checked += 1
        best = max((len(w & b) / len(w) for b in blocks), default=0)
        if best < 0.6:
            weak.append((best, line))
    if checked and len(weak) > checked / 2:
        warnings.append(f"{name}: most passages use other words in the document (translated or rewritten). "
                        "The comparison can't help here: check them one by one")
    else:
        for best, line in weak:
            warnings.append(f"{name}: passage possibly lost ({best:.0%} of its words found): \"{line[:140]}\"")
    return checked, len(weak)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("doc")
    p.add_argument("--notes", nargs="*", default=[])
    p.add_argument("--transcript", default="TRANSCRICAO.md")
    p.add_argument("--root", default=".")
    a = p.parse_args()
    root = Path(a.root)
    errors, warnings = [], []

    def read(name):
        file = root / name
        if not file.is_file():
            sys.exit(f"ERROR: file not found: {file}")
        return file.read_text(encoding="utf-8")

    doc = read(a.doc)
    transcript = (root / a.transcript).read_text(encoding="utf-8") if (root / a.transcript).is_file() else ""

    # Header and sections
    top = doc.split("\n## ")[0]
    for field in ("Título", "Versão", "Data", "Responsável"):
        if not re.search(rf"\*\*{field}:\*\*[ \t]*\S", top):
            errors.append(f"Header without '{field}'")
    found = headings(doc)
    expected = [f"{n}. {s}" for n, s in enumerate(SECTIONS, 1)]
    titles = [t for t, _ in found]
    for t in expected:
        if t not in titles:
            errors.append(f"Missing section: {t}")
        elif titles.count(t) > 1:
            errors.append(f"Repeated section: {t}")
    for t in titles:
        if t not in expected:
            errors.append(f"Section outside the template: {t}")
    if set(titles) == set(expected) and titles != expected:
        errors.append("Sections out of order")
    body = dict(found)
    for t in expected:
        if t in body and not body[t].strip(" -\n"):
            errors.append(f"Empty section: {t} (say that nothing was found)")

    # References
    refs = body.get(expected[15], "")
    text = doc.replace(refs, "") if refs.strip() else doc
    defined = {}
    for line in refs.splitlines():
        m = re.match(r"\s*[-*]\s+\*\*(R\d+):?\*\*:?\s*(.*)", line)
        if not m:
            continue
        rid, rest = m.groups()
        if rid in defined:
            errors.append(f"{rid} is defined twice")
        defined[rid] = rest
        if not URL.search(rest) and "sem endereco na pesquisa original" not in norm(rest):
            errors.append(f"{rid}: reference without an address")
    cited = {r for group in REF.findall(text) for r in re.findall(r"R\d+", group)}
    if not defined:
        errors.append("Section 16 has no reference in the '- **R1:** [Title](https://...)' format")
    order = lambda r: int(r[1:])
    for r in sorted(cited - set(defined), key=order):
        errors.append(f"{r} is cited but not defined in section 16")
    for r in sorted(set(defined) - cited, key=order):
        if "leitura recomendada" not in norm(defined[r]):
            errors.append(f"{r} is in section 16 but never cited (mark it \"(leitura recomendada)\" if that is the case)")
    if defined and sorted(map(order, defined)) != list(range(1, len(defined) + 1)):
        warnings.append("Reference numbers have gaps")
    seen = {}
    for rid, rest in defined.items():
        for u in list(urls(rest))[:1]:
            if u in seen:
                warnings.append(f"{seen[u]} and {rid} have the same address: {u}")
            seen[u] = rid
    for u in sorted(urls(text) - urls(refs)):
        if not re.search(r"localhost|127\.0\.0\.1|\.example\b|example\.(?:com|org|net)", u):
            warnings.append(f"Address in the text that is not in section 16: {u}")

    # Candidate ADRs
    decisions = 0
    statements = set(re.findall(r"^\[(\d{2}:\d{2})\] ([^\W\d_]+):", transcript, flags=re.M))
    for part in re.split(r"^(?=### )", body.get(expected[13], ""), flags=re.M):
        if not part.startswith("### "):
            continue
        m = re.match(r"### (DR-DEC-\d{2,}):?\s*\S", part)
        if not m:
            errors.append(f"Candidate not in the '### DR-DEC-NN: question' format: {part.splitlines()[0]}")
            continue
        decisions += 1
        did = m.group(1)
        for f in FIELDS:
            if not re.search(rf"\*\*{re.escape(f)}:\*\*\s*\S", part):
                errors.append(f"{did}: missing '{f}'")
        s = re.search(r"\*\*Situação:\*\*(.*)", part)
        value = norm(s.group(1)) if s else ""
        if s and sum(v in value for v in STATUS) != 1:
            errors.append(f"{did}: 'Situação' must have exactly one of: decidido na reunião, em aberto na reunião, "
                          "só da pesquisa")
        elif "reuniao" in value and not STATEMENT.search(s.group(1)):
            errors.append(f"{did}: 'Situação' mentions the meeting without citing the statement")
    if not decisions and "nao encontr" not in norm(body.get(expected[13], "")):
        warnings.append("Section 14 has no candidate decision")

    # Project material
    for f in sorted(set(STATEMENT.findall(doc))):
        if f not in statements:
            errors.append(f"Statement not found in the transcript: [{f[0]}] {f[1]}")
    for file in sorted(set(PATH_RE.findall(URL.sub(" ", doc)))):
        if not (root / file).exists():
            errors.append(f"File does not exist: {file}")

    # Leftovers
    for name, pattern in (("Citation code left by a tool", LEFTOVER), ("Page number", PAGE)):
        for m in sorted({m.group(0).strip() for m in pattern.finditer(doc)}):
            errors.append(f"{name}: {m}")
    notes = {n: read(n) for n in a.notes}
    if "—" in doc and not any("—" in n for n in notes.values()):
        warnings.append(f"Document uses an em dash in {doc.count('—')} place(s)")

    checked = weak = 0
    for name, content in notes.items():
        c, w = check_notes(content, doc, Path(name).name, errors, warnings)
        checked, weak = checked + c, weak + w
    if not notes:
        warnings.append("No --notes given: nothing was checked for lost content")

    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARNING:", w)
    print(f"\n{len(defined)} references, {decisions} candidate decisions, {doc.count('(análise)')} analysis marks, "
          f"{checked - weak}/{checked} passages from the notes found")
    print("FAILED" if errors else "PASSED", f"({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
