"""Étape 2 : CONSTRUCTION DE L'INDEX INVERSÉ.

Structure :   terme  ->  { id_document : Posting(positions, tf) }

    "theorem" -> { "s01": Posting(positions=[2, 10], tf=3),
                   "s04": Posting(positions=[14],    tf=1) }

* positions : rangs du terme dans le document (permet la recherche de phrases exactes)
* tf        : fréquence pondérée (un mot du titre compte `title_boost` fois)
"""
import pickle
from pathlib import Path

from src.analysis import Analyzer
from src.corpus import Document


class Posting:
    __slots__ = ("positions", "tf")

    def __init__(self):
        self.positions: list[int] = []
        self.tf: int = 0


class InvertedIndex:
    def __init__(self, analyzer: Analyzer | None = None, title_boost: int = 2):
        self.analyzer = analyzer or Analyzer()
        self.title_boost = title_boost
        self.postings: dict[str, dict[str, Posting]] = {}
        self.doc_len: dict[str, int] = {}     # nombre de termes de chaque document
        self.docs: dict[str, Document] = {}
        self.N = 0
        self.avgdl = 0.0

    def add(self, doc: Document) -> None:
        title_terms = self.analyzer.analyze(doc.title)
        terms = title_terms + self.analyzer.analyze(doc.abstract)
        self.docs[doc.doc_id] = doc
        self.doc_len[doc.doc_id] = len(terms)
        for pos, term in enumerate(terms):
            by_doc = self.postings.setdefault(term, {})
            posting = by_doc.get(doc.doc_id)
            if posting is None:
                posting = by_doc[doc.doc_id] = Posting()
            posting.positions.append(pos)
            posting.tf += self.title_boost if pos < len(title_terms) else 1

    def finalize(self) -> None:
        """Calcule les statistiques globales utilisées par BM25."""
        self.N = len(self.doc_len)
        self.avgdl = sum(self.doc_len.values()) / max(self.N, 1)

    def df(self, term: str) -> int:
        """Document frequency : dans combien de documents apparaît le terme."""
        return len(self.postings.get(term, ()))

    @property
    def vocabulary_size(self) -> int:
        return len(self.postings)

    @property
    def total_postings(self) -> int:
        return sum(len(p) for p in self.postings.values())

    def save(self, path: Path) -> None:
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path: Path) -> "InvertedIndex":
        with open(path, "rb") as f:
            return pickle.load(f)
