"""ÉVALUATION : mesurer la qualité (précision, rappel...) et la vitesse de chaque moteur.

Principe (méthode du « pooling », standard en recherche d'information) :
1. `cli.py pool`  : on réunit les meilleurs résultats de tous les moteurs pour chaque requête.
2. Vous annotez à la main (relevant = 1 ou 0) dans data/pool.json.
3. `cli.py eval`  : on calcule les métriques de chaque moteur à partir de vos jugements.
"""
import json
from pathlib import Path

from src.engines.base import SearchEngine


# ----------------------------------------------------------------- métriques
def precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    return sum(d in relevant for d in ranked[:k]) / k


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    return sum(d in relevant for d in ranked[:k]) / len(relevant) if relevant else 0.0


def average_precision(ranked: list[str], relevant: set[str], k: int) -> float:
    hits, total = 0, 0.0
    for i, d in enumerate(ranked[:k], start=1):
        if d in relevant:
            hits += 1
            total += hits / i
    return total / len(relevant) if relevant else 0.0


def reciprocal_rank(ranked: list[str], relevant: set[str]) -> float:
    for i, d in enumerate(ranked, start=1):
        if d in relevant:
            return 1 / i
    return 0.0


# ------------------------------------------------------------------ jugements
def load_judgments(path: Path) -> dict[str, set[str]]:
    """Accepte {requête: [ids pertinents]} ou le format du pool annoté."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for query, entries in raw.items():
        ids = {e if isinstance(e, str) else e["doc_id"]
               for e in entries if isinstance(e, str) or e.get("relevant") == 1}
        if ids:
            out[query] = ids
    return out


def build_pool(engines: list[SearchEngine], queries: list[str], depth: int = 10) -> dict:
    pool = {}
    for q in queries:
        seen = {}
        for eng in engines:
            for h in eng.search(q, k=depth).hits:
                seen.setdefault(h.doc_id, h.title)
        pool[q] = [{"doc_id": i, "title": t, "relevant": None} for i, t in seen.items()]
    return pool


# ----------------------------------------------------------------- évaluation
def evaluate(engine: SearchEngine, judgments: dict[str, set[str]], k: int = 10,
             mode: str = "OR", ranking: str = "bm25") -> dict[str, float]:
    sums = dict.fromkeys(["P@5", "P@10", f"R@{k}", "MAP", "MRR", "ms"], 0.0)
    for query, relevant in judgments.items():
        resp = engine.search(query, k=k, mode=mode, ranking=ranking)
        ranked = [h.doc_id for h in resp.hits]
        sums["P@5"] += precision_at_k(ranked, relevant, 5)
        sums["P@10"] += precision_at_k(ranked, relevant, 10)
        sums[f"R@{k}"] += recall_at_k(ranked, relevant, k)
        sums["MAP"] += average_precision(ranked, relevant, k)
        sums["MRR"] += reciprocal_rank(ranked, relevant)
        sums["ms"] += resp.elapsed_ms
    n = max(len(judgments), 1)
    return {m: v / n for m, v in sums.items()}


def format_table(results: dict[str, dict[str, float]]) -> str:
    cols = list(next(iter(results.values())))
    lines = ["Moteur".ljust(26) + "".join(c.rjust(9) for c in cols)]
    lines.append("-" * len(lines[0]))
    for name, m in results.items():
        lines.append(name.ljust(26) + "".join(f"{m[c]:9.3f}" for c in cols))
    return "\n".join(lines)
