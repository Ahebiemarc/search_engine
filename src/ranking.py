"""Étape 4 : CLASSEMENT DES RÉSULTATS.

Deux fonctions de score, interchangeables :
* TF-IDF : un terme est important s'il est fréquent dans le document (tf)
           et rare dans le corpus (idf).
* BM25   : amélioration de TF-IDF (standard actuel, utilisé par Elasticsearch) :
           - saturation de tf (k1) : 10 occurrences ne valent pas 10x une occurrence
           - normalisation par la longueur du document (b)
"""
import math
from src.index import InvertedIndex


class BM25:
    name = "bm25"

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b

    def score(self, index: InvertedIndex, doc_id: str, terms: list[str]) -> float:
        total = 0.0
        for t in terms:
            posting = index.postings.get(t, {}).get(doc_id)
            if posting is None:
                continue
            df = index.df(t)
            idf = math.log(1 + (index.N - df + 0.5) / (df + 0.5))
            length_norm = 1 - self.b + self.b * index.doc_len[doc_id] / index.avgdl
            total += idf * posting.tf * (self.k1 + 1) / (posting.tf + self.k1 * length_norm)
        return total


class TFIDF:
    name = "tfidf"

    def score(self, index: InvertedIndex, doc_id: str, terms: list[str]) -> float:
        total = 0.0
        for t in terms:
            posting = index.postings.get(t, {}).get(doc_id)
            if posting is None:
                continue
            total += (1 + math.log(posting.tf)) * math.log(1 + index.N / index.df(t))
        return total / math.sqrt(max(index.doc_len[doc_id], 1))


SCORERS = {"bm25": BM25, "tfidf": TFIDF}


def get_scorer(name: str):
    return SCORERS[name]()
