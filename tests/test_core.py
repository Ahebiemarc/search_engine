"""Tests unitaires :  python -m unittest discover -s tests   (ou : pytest)"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis import Analyzer, stem
from src.corpus import Document
from src.evaluation import average_precision, precision_at_k, reciprocal_rank
from src.index import InvertedIndex
from src.query import QueryProcessor, analyze_query, split_query
from src.ranking import BM25, TFIDF

DOCS = [
    Document("1", "Theorem proving", "automated theorem proving with neural guidance"),
    Document("2", "SAT solvers", "clause learning in SAT solvers"),
    Document("3", "Proving with SAT", "we use a SAT solver for theorem proving tasks"),
]


def build():
    ix = InvertedIndex(Analyzer(), title_boost=2)
    for d in DOCS:
        ix.add(d)
    ix.finalize()
    return ix


def run(ix, text, mode="OR"):
    pq = analyze_query(split_query(text), ix.analyzer)
    return QueryProcessor(ix).candidates(pq, mode)


class TestAnalysis(unittest.TestCase):
    def test_pipeline(self):
        self.assertEqual(Analyzer().analyze("The Provers are PROVING!"), ["prov", "prov"])

    def test_stem(self):
        self.assertEqual(stem("process"), "process")
        self.assertEqual(stem("ontologies"), "ontology")


class TestIndex(unittest.TestCase):
    def test_postings(self):
        ix = build()
        self.assertEqual(set(ix.postings["sat"]), {"2", "3"})
        self.assertEqual(ix.df("theorem"), 2)
        self.assertEqual(ix.N, 3)

    def test_title_boost(self):
        ix = build()
        self.assertGreater(ix.postings["theorem"]["1"].tf, len(ix.postings["theorem"]["1"].positions) - 1)


class TestQuery(unittest.TestCase):
    def setUp(self):
        self.ix = build()

    def test_or_and(self):
        self.assertEqual(run(self.ix, "sat neural", "OR"), {"1", "2", "3"})
        self.assertEqual(run(self.ix, "sat theorem", "AND"), {"3"})

    def test_phrase(self):
        self.assertEqual(run(self.ix, '"theorem proving"'), {"1", "3"})
        self.assertEqual(run(self.ix, '"proving theorem"'), set())

    def test_exclusion(self):
        self.assertEqual(run(self.ix, "sat -theorem"), {"2"})


class TestRanking(unittest.TestCase):
    def test_scores_order(self):
        ix = build()
        for scorer in (BM25(), TFIDF()):
            a = scorer.score(ix, "1", ["theorem"])
            b = scorer.score(ix, "2", ["theorem"])
            self.assertGreater(a, 0)
            self.assertEqual(b, 0)


class TestMetrics(unittest.TestCase):
    def test_metrics(self):
        ranked, rel = ["a", "b", "c", "d"], {"a", "c"}
        self.assertEqual(precision_at_k(ranked, rel, 4), 0.5)
        self.assertAlmostEqual(average_precision(ranked, rel, 4), (1 + 2 / 3) / 2)
        self.assertEqual(reciprocal_rank(["x", "a"], rel), 0.5)


if __name__ == "__main__":
    unittest.main()
