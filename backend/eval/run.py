"""RAG evaluation harness.  python -m eval.run --mode local   (or --mode aws with real credentials/resources)

Writes eval/results/<mode>_results.json and .md. Numbers are produced by actually running the pipeline - never hand-written.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.config import Settings
from app.main import build_services
from app.pdfgen import make_pdf
from app.rag.text import sentences, terms
from eval.corpus import DOCS, OUT_OF_SCOPE, QUESTIONS

KS = (1, 3, 5)


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


def faithfulness_proxy(answer: str, cited_texts: list[str]) -> float:
    """Mean fraction of each answer sentence's content terms that appear in the cited chunks (lexical proxy, NOT an LLM judge)."""
    ctx = set(terms(" ".join(cited_texts)))
    scores = []
    for s in sentences(answer):
        t = set(terms(__import__("re").sub(r"\[\d+\]", "", s)))
        if t:
            scores.append(len(t & ctx) / len(t))
    return statistics.mean(scores) if scores else 0.0


def run(mode: str) -> dict:
    tmp = tempfile.mkdtemp(prefix="rip-eval-")
    settings = Settings(mode=mode, data_dir=Path(tmp))
    svc = build_services(settings)
    uid = f"eval-{uuid.uuid4().hex[:8]}"
    p = svc.pipeline
    doc_ids = {}
    try:
        t0 = time.perf_counter()
        for name, pages in DOCS.items():
            data = make_pdf(pages)
            did = uuid.uuid4().hex
            key = p.files.save(uid, did, name, data)
            svc.db.add_document(uid, name, key, len(data), did)
            p.ingest(uid, did)
            d = svc.db.get_document(uid, did)
            assert d["status"] == "ready", d
            doc_ids[did] = name
        ingest_s = time.perf_counter() - t0

        per_q, rr, ret_ms, resp_ms, faith, rel = [], [], [], [], [], []
        recall = {k: [] for k in KS}
        prec = {k: [] for k in KS}
        for q, f, pg in QUESTIONS:
            t = time.perf_counter()
            hits = p.retrieve(uid, q)
            ret_ms.append((time.perf_counter() - t) * 1000)
            ranked = [(h.filename, h.page) for h in hits]
            rel_set = {(f, pg)}
            for k in KS:
                top = ranked[:k]
                recall[k].append(len(rel_set & set(top)) / len(rel_set))
                prec[k].append(sum(r in rel_set for r in top) / k)
            first = next((i for i, r in enumerate(ranked, 1) if r in rel_set), None)
            rr.append(1 / first if first else 0.0)
            out = p.answer(uid, q)
            resp_ms.append(out.latency.total_ms)
            cited = [c.snippet for c in out.citations]
            full = {h.key: h.text for h in hits}
            texts = [full.get(next((h.key for h in hits if h.doc_id and h.filename == c.filename and h.page == c.page), ""), c.snippet) for c in out.citations]
            fa = faithfulness_proxy(out.answer, texts) if out.supported else None
            ra = cosine(p.embedder.embed_query(q), p.embedder.embed_query(out.answer)) if out.supported else None
            if fa is not None:
                faith.append(fa); rel.append(ra)
            per_q.append({"question": q, "expected": [f, pg], "first_relevant_rank": first, "supported": out.supported,
                          "cited": [[c.filename, c.page] for c in out.citations], "citation_correct": any((c.filename, c.page) == (f, pg) for c in out.citations)})
        oos = []
        for q in OUT_OF_SCOPE:
            out = p.answer(uid, q)
            oos.append({"question": q, "refused": not out.supported})
        n = len(QUESTIONS)
        result = {
            "meta": {"mode": mode, "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "python": platform.python_version(),
                     "embedder": type(p.embedder).__name__, "llm": type(p.llm).__name__, "rerank": settings.rerank_enabled,
                     "min_score": settings.effective_min_score, "top_k": settings.top_k, "chunk_size": settings.chunk_size,
                     "documents": len(DOCS), "pages": sum(len(v) for v in DOCS.values()), "in_scope_questions": n, "out_of_scope_questions": len(OUT_OF_SCOPE),
                     "ingest_seconds_total": round(ingest_s, 3)},
            "retrieval": {**{f"recall@{k}": round(statistics.mean(recall[k]), 4) for k in KS},
                          **{f"precision@{k}": round(statistics.mean(prec[k]), 4) for k in KS}, "mrr": round(statistics.mean(rr), 4)},
            "generation": {"faithfulness_proxy_mean": round(statistics.mean(faith), 4) if faith else None,
                           "answer_relevance_proxy_mean": round(statistics.mean(rel), 4) if rel else None,
                           "answered_in_scope": sum(x["supported"] for x in per_q), "citation_correct_rate": round(sum(x["citation_correct"] for x in per_q) / n, 4),
                           "false_refusal_rate": round(sum(not x["supported"] for x in per_q) / n, 4),
                           "out_of_scope_refusal_rate": round(sum(x["refused"] for x in oos) / len(oos), 4)},
            "latency_ms": {"retrieval_mean": round(statistics.mean(ret_ms), 3), "retrieval_p95": round(pct(ret_ms, 95), 3),
                           "response_mean": round(statistics.mean(resp_ms), 3), "response_p95": round(pct(resp_ms, 95), 3)},
            "per_question": per_q, "out_of_scope": oos,
        }
        return result
    finally:
        for did in doc_ids:
            p.delete_document(uid, did)


def to_markdown(r: dict) -> str:
    m, rt, g, l = r["meta"], r["retrieval"], r["generation"], r["latency_ms"]
    caveat = ("**Local mode.** Embeddings are a lexical hashing stand-in and the 'LLM' is an extractive sentence selector. "
              "These numbers describe that stand-in on a tiny synthetic corpus; they say nothing about Amazon Bedrock quality. "
              "Precision@K is capped at 1/K here because each question has exactly one relevant page.") if m["mode"] == "local" else "AWS mode run."
    lines = [f"# Evaluation results ({m['mode']})", "", caveat, "", f"- Date (UTC): {m['date_utc']}", f"- Embedder: `{m['embedder']}`  LLM: `{m['llm']}`  rerank: {m['rerank']}  min_score: {m['min_score']}",
             f"- Corpus: {m['documents']} docs / {m['pages']} pages; {m['in_scope_questions']} in-scope + {m['out_of_scope_questions']} out-of-scope questions", "",
             "| Metric | Value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in rt.items()]
    lines += [f"| {k} | {v} |" for k, v in g.items()]
    lines += [f"| latency {k} (ms) | {v} |" for k, v in l.items()]
    lines += ["", "Faithfulness and answer-relevance are weak lexical/embedding-similarity proxies, not LLM-judge scores. "
              "With the local extractive generator, faithfulness is high by construction.", "", "## Per-question retrieval", "", "| Question | Expected | First relevant rank | Answered | Citation correct |", "|---|---|---|---|---|"]
    lines += [f"| {x['question']} | {x['expected'][0]} p{x['expected'][1]} | {x['first_relevant_rank']} | {x['supported']} | {x['citation_correct']} |" for x in r["per_question"]]
    lines += ["", "## Out-of-scope questions", "", "| Question | Refused |", "|---|---|"] + [f"| {x['question']} | {x['refused']} |" for x in r["out_of_scope"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["local", "aws"], default="local")
    a = ap.parse_args()
    res = run(a.mode)
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    (out / f"{a.mode}_results.json").write_text(json.dumps(res, indent=2))
    (out / f"{a.mode}_results.md").write_text(to_markdown(res))
    print(to_markdown(res))
