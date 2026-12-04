"""Interface web (Flask)."""
from flask import Flask, jsonify, render_template, request

from src.engines import get_engines
from src.highlight import mark, snippet
from src.query import analyze_query, split_query

CHOICES = {"engine": ["custom", "whoosh", "elastic", "all"], "mode": ["OR", "AND"], "ranking": ["bm25", "tfidf"]}


def create_app() -> Flask:
    app = Flask(__name__)
    engines = get_engines()
    custom = engines["custom"]

    def pick(name: str, default: str) -> str:
        value = request.args.get(name, default)
        return value if value in CHOICES[name] else default

    @app.route("/")
    def home():
        q = request.args.get("q", "").strip()
        engine_choice, mode, ranking = pick("engine", "custom"), pick("mode", "OR"), pick("ranking", "bm25")
        custom_ok, _ = custom.is_ready()
        analyzer = custom.index.analyzer if custom_ok else None

        panels = []
        if q and analyzer:
            terms = set(analyze_query(split_query(q), analyzer).scoring_terms)
            for name in (list(engines) if engine_choice == "all" else [engine_choice]):
                eng = engines[name]
                ok, msg = eng.is_ready()
                panel = {"label": eng.label, "error": None if ok else msg, "hits": [], "total": 0, "ms": 0}
                if ok:
                    used_ranking = ranking if ranking in eng.rankings else "bm25"
                    resp = eng.search(q, k=10, mode=mode, ranking=used_ranking)
                    panel.update(total=resp.total, ms=resp.elapsed_ms, ranking=used_ranking)
                    panel["hits"] = [{"id": h.doc_id, "score": h.score, "url": h.url,
                                      "title": mark(h.title, terms, analyzer),
                                      "snippet": snippet(h.abstract, terms, analyzer)} for h in resp.hits]
                panels.append(panel)

        stats = None
        if custom_ok:
            ix = custom.index
            stats = {"docs": ix.N, "vocab": ix.vocabulary_size, "postings": ix.total_postings,
                     "avgdl": round(ix.avgdl, 1)}
        status = {n: e.is_ready()[0] for n, e in engines.items()}
        return render_template("index.html", q=q, engine=engine_choice, mode=mode, ranking=ranking,
                               panels=panels, stats=stats, status=status, engines=engines)

    @app.route("/api/postings")
    def postings():
        """Montre la liste de postings d'un terme (pour expliquer l'index inversé)."""
        custom.is_ready()
        ix = custom.index
        word = request.args.get("term", "")
        terms = ix.analyzer.analyze(word)
        if not terms:
            return jsonify({"input": word, "term": None, "df": 0, "postings": []})
        term = terms[0]
        rows = [{"doc_id": d, "title": ix.docs[d].title, "tf": p.tf, "positions": p.positions[:12]}
                for d, p in list(ix.postings.get(term, {}).items())[:8]]
        return jsonify({"input": word, "term": term, "df": ix.df(term), "postings": rows})

    return app
