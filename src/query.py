"""Étape 3 : TRAITEMENT DES REQUÊTES.

Syntaxe acceptée :
    theorem proving        -> termes libres (combinés en AND ou OR selon l'option)
    "theorem proving"      -> phrase exacte (mots adjacents, dans cet ordre)
    sat -neural            -> exclut les documents contenant « neural »
"""
import re
from dataclasses import dataclass, field

from src.analysis import Analyzer
from src.index import InvertedIndex

_QUERY_TOKEN = re.compile(r'"([^"]+)"|(-?)(\S+)')


@dataclass
class RawQuery:
    terms: list[str] = field(default_factory=list)
    phrases: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)


@dataclass
class ParsedQuery:
    terms: list[str] = field(default_factory=list)
    phrases: list[list[str]] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)

    @property
    def scoring_terms(self) -> list[str]:
        """Termes utilisés pour le score (dédoublonnés, ordre conservé)."""
        seen = dict.fromkeys(self.terms + [t for p in self.phrases for t in p])
        return list(seen)


def split_query(text: str) -> RawQuery:
    """Découpe la requête brute en termes / phrases / exclusions (sans analyse)."""
    raw = RawQuery()
    for m in _QUERY_TOKEN.finditer(text):
        if m.group(1):
            raw.phrases.append(m.group(1))
        elif m.group(2):
            raw.excluded.append(m.group(3))
        else:
            raw.terms.append(m.group(3))
    return raw


def analyze_query(raw: RawQuery, analyzer: Analyzer) -> ParsedQuery:
    """Applique à la requête la MÊME analyse que celle des documents."""
    pq = ParsedQuery()
    for w in raw.terms:
        pq.terms += analyzer.analyze(w)
    for w in raw.excluded:
        pq.excluded += analyzer.analyze(w)
    for p in raw.phrases:
        terms = analyzer.analyze(p)
        if terms:
            pq.phrases.append(terms)
    return pq


class QueryProcessor:
    """Combine les listes de postings pour trouver les documents candidats."""

    def __init__(self, index: InvertedIndex):
        self.index = index

    def docs_with(self, term: str) -> set[str]:
        return set(self.index.postings.get(term, ()))

    def phrase_docs(self, terms: list[str]) -> set[str]:
        """Documents où les termes apparaissent à des positions consécutives."""
        common = set.intersection(*(self.docs_with(t) for t in terms))
        matches = set()
        for doc_id in common:
            first = self.index.postings[terms[0]][doc_id].positions
            others = [set(self.index.postings[t][doc_id].positions) for t in terms[1:]]
            if any(all(p + i + 1 in pos for i, pos in enumerate(others)) for p in first):
                matches.add(doc_id)
        return matches

    def candidates(self, pq: ParsedQuery, mode: str = "OR") -> set[str]:
        result: set[str] | None = None
        if pq.terms:
            sets = [self.docs_with(t) for t in pq.terms]
            result = set.intersection(*sets) if mode == "AND" else set.union(*sets)
        for phrase in pq.phrases:                       # une phrase est toujours obligatoire
            found = self.phrase_docs(phrase)
            result = found if result is None else result & found
        if result is None:
            return set()
        for t in pq.excluded:
            result -= self.docs_with(t)
        return result
