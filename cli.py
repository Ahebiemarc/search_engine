"""Interface en ligne de commande.

    python cli.py fetch --n 3000        télécharge le corpus arXiv
    python cli.py index                 construit les index (tous les moteurs disponibles)
    python cli.py search "SAT solver"   recherche en terminal
    python cli.py pool                  prépare les jugements de pertinence
    python cli.py eval                  compare les moteurs (qualité + vitesse)
"""
import argparse
import json
import time

import config
from src.corpus import fetch_arxiv, load_corpus
from src.engines import get_engines
from src.evaluation import build_pool, evaluate, format_table, load_judgments


def cmd_fetch(a):
    print(f"Téléchargement de ~{a.n} articles arXiv {config.ARXIV_CATEGORIES} ...")
    n = fetch_arxiv(a.n, config.ARXIV_CATEGORIES, config.CORPUS_PATH)
    print(f"OK : {n} articles -> {config.CORPUS_PATH}")


def cmd_index(a):
    path = config.active_corpus_path()
    docs = load_corpus(path)
    print(f"Corpus : {path.name} ({len(docs)} documents)")
    engines = get_engines()
    for name in ([a.engine] if a.engine != "all" else engines):
        t0 = time.perf_counter()
        try:
            engines[name].build(docs)
            print(f"  [OK]  {engines[name].label:<24} {time.perf_counter() - t0:6.2f} s")
        except Exception as exc:
            print(f"  [--]  {engines[name].label:<24} ignoré : {type(exc).__name__}: {str(exc)[:80]}")


def cmd_search(a):
    eng = get_engines()[a.engine]
    ok, msg = eng.is_ready()
    if not ok:
        return print(f"Moteur indisponible : {msg}")
    resp = eng.search(a.query, k=a.k, mode=a.mode, ranking=a.ranking)
    print(f"{resp.total} résultat(s) en {resp.elapsed_ms:.2f} ms  [{eng.label}, {a.ranking}, {a.mode}]\n")
    for i, h in enumerate(resp.hits, 1):
        print(f"{i:2}. {h.score:7.3f}  {h.title[:90]}  ({h.doc_id})")


def _ready_engines():
    return [e for e in get_engines().values() if e.is_ready()[0]]


def cmd_pool(a):
    pool = build_pool(_ready_engines(), config.DEFAULT_QUERIES, a.depth)
    config.POOL_PATH.write_text(json.dumps(pool, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Pool écrit : {config.POOL_PATH}\nOuvrez-le dans VS Code et remplacez chaque "
          f'"relevant": null par 1 (pertinent) ou 0 (non pertinent).')


def cmd_eval(a):
    path = a.judgments or (config.POOL_PATH if config.POOL_PATH.exists() else config.JUDGMENTS_SAMPLE)
    judgments = load_judgments(path)
    print(f"Jugements : {path.name if hasattr(path, 'name') else path} ({len(judgments)} requêtes annotées)\n")
    results = {}
    for eng in _ready_engines():
        for ranking in eng.rankings:
            results[f"{eng.label} / {ranking}"] = evaluate(eng, judgments, mode="OR", ranking=ranking)
    print(format_table(results))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("fetch"); s.add_argument("--n", type=int, default=3000); s.set_defaults(f=cmd_fetch)
    s = sub.add_parser("index"); s.add_argument("--engine", default="all", choices=["all", "custom", "whoosh", "elastic"]); s.set_defaults(f=cmd_index)
    s = sub.add_parser("search"); s.add_argument("query")
    s.add_argument("--engine", default="custom", choices=["custom", "whoosh", "elastic"])
    s.add_argument("--mode", default="OR", choices=["AND", "OR"])
    s.add_argument("--ranking", default="bm25", choices=["bm25", "tfidf"])
    s.add_argument("-k", type=int, default=10); s.set_defaults(f=cmd_search)
    s = sub.add_parser("pool"); s.add_argument("--depth", type=int, default=10); s.set_defaults(f=cmd_pool)
    s = sub.add_parser("eval"); s.add_argument("--judgments"); s.set_defaults(f=cmd_eval)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
