"""Extrait de résumé avec les mots de la requête surlignés (HTML sûr : tout est échappé)."""
import re
from html import escape

from src.analysis import Analyzer

_WORD = re.compile(r"\w+")


def _matches(word: str, terms: set[str], analyzer: Analyzer) -> bool:
    return bool(set(analyzer.analyze(word)) & terms)


def mark(text: str, terms: set[str], analyzer: Analyzer) -> str:
    out, last = [], 0
    for m in _WORD.finditer(text):
        out.append(escape(text[last:m.start()]))
        w = escape(m.group())
        out.append(f"<mark>{w}</mark>" if _matches(m.group(), terms, analyzer) else w)
        last = m.end()
    out.append(escape(text[last:]))
    return "".join(out)


def snippet(text: str, terms: set[str], analyzer: Analyzer, width: int = 280) -> str:
    """Fenêtre de `width` caractères centrée sur la première occurrence d'un terme."""
    start = 0
    for m in _WORD.finditer(text):
        if _matches(m.group(), terms, analyzer):
            start = max(0, m.start() - width // 3)
            if start > 0:                                # ne pas couper un mot en deux
                space = text.find(" ", start, m.start())
                start = space + 1 if space != -1 else m.start()
            break
    chunk = text[start:start + width]
    return ("… " if start > 0 else "") + mark(chunk, terms, analyzer) + ("…" if start + width < len(text) else "")
