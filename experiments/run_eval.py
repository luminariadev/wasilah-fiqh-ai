# -*- coding: utf-8 -*-
"""
Reproducible IEEE evaluation benchmark for WasilahFiqh (Issue #17).

Benchmarks BM25 vs Dense vs Hybrid RRF across 55 curated questions
(40 in-domain + 15 out-of-domain/adversarial) with fixed seed=42,
emitting JSON, CSV, Markdown summary, and an IEEE-ready chart.
"""

from __future__ import annotations

import csv
import json
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.backend.generation.llm_service import GroundedLLMService
from src.backend.retrieval.hybrid_retriever import HybridRetriever
from src.ethics_core import AbstentionGate, CitationVerifier


SEED = 42
TOP_K = 3
ABSTENTION_THRESHOLD = 0.25


def evaluate_mode(
    retriever: HybridRetriever,
    llm_service: GroundedLLMService,
    gate: AbstentionGate,
    verifier: CitationVerifier,
    questions: List[Dict],
    mode: str,
) -> Dict:
    recalls: List[float] = []
    precisions: List[float] = []
    mrrs: List[float] = []
    latencies_ms: List[float] = []

    in_domain_total = 0
    in_domain_answered = 0
    ood_total = 0
    ood_abstained = 0
    citation_faithful = 0
    mazhab_attr_ok = 0

    for item in questions:
        t0 = time.perf_counter()
        chunks = retriever.retrieve(
            query=item["query"],
            top_k=TOP_K,
            mode=mode,  # type: ignore[arg-type]
            mazhab_filter=item["mazhab_filter"],
        )
        abst = gate.evaluate(chunks)
        if not abst.should_abstain:
            gen = llm_service.generate(item["query"], chunks)
            audit = verifier.verify(gen.answer, chunks)
        else:
            audit = None
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        expected_ids = set(item.get("expected_doc_ids", []))
        retrieved_ids = [c.doc_id for c in chunks]

        if item["expected_abstain"]:
            ood_total += 1
            if abst.should_abstain:
                ood_abstained += 1
        else:
            in_domain_total += 1
            hits = [did for did in retrieved_ids if did in expected_ids]
            recalls.append(len(set(hits)) / max(len(expected_ids), 1))
            precisions.append(len(hits) / max(len(retrieved_ids), 1))

            rr = 0.0
            for rank, did in enumerate(retrieved_ids, start=1):
                if did in expected_ids:
                    rr = 1.0 / rank
                    break
            mrrs.append(rr)

            if not abst.should_abstain:
                in_domain_answered += 1
                if audit and audit.passed:
                    citation_faithful += 1
                if audit and audit.mazhab_attribution_ok:
                    mazhab_attr_ok += 1

    sorted_lat = sorted(latencies_ms)
    p95_idx = min(len(sorted_lat) - 1, int(0.95 * len(sorted_lat)))
    total_q = in_domain_total + ood_total
    abstention_acc = (in_domain_answered + ood_abstained) / max(total_q, 1)

    return {
        "mode": mode,
        "in_domain_count": in_domain_total,
        "ood_count": ood_total,
        "recall_at_3": round(statistics.mean(recalls), 4),
        "precision_at_3": round(statistics.mean(precisions), 4),
        "mrr": round(statistics.mean(mrrs), 4),
        "in_domain_answer_rate": round(in_domain_answered / max(in_domain_total, 1), 4),
        "true_abstention_rate": round(ood_abstained / max(ood_total, 1), 4),
        "abstention_accuracy": round(abstention_acc, 4),
        "citation_faithfulness": round(citation_faithful / max(in_domain_answered, 1), 4),
        "mazhab_attribution_accuracy": round(mazhab_attr_ok / max(in_domain_answered, 1), 4),
        "mean_latency_ms": round(statistics.mean(latencies_ms), 2),
        "p95_latency_ms": round(sorted_lat[p95_idx], 2),
    }


def write_chart(results: List[Dict], out_dir: Path, total_n: int) -> str:
    metrics_keys = ["recall_at_3", "mrr", "abstention_accuracy", "citation_faithfulness"]
    labels = ["Recall@3", "MRR", "Abstention Acc", "Citation Faith."]

    try:
        import matplotlib.pyplot as plt

        x = np.arange(len(labels))
        width = 0.25
        fig, ax = plt.subplots(figsize=(8.2, 4.4), dpi=200)
        colors = {"bm25": "#64748b", "dense": "#b68a35", "hybrid": "#0f5c4d"}

        for idx, row in enumerate(results):
            vals = [row[k] * 100.0 for k in metrics_keys]
            offset = (idx - 1) * width
            bars = ax.bar(x + offset, vals, width, label=row["mode"].upper(), color=colors.get(row["mode"], "#334155"))
            for bar in bars:
                h = bar.get_height()
                ax.annotate(
                    f"{h:.1f}%",
                    xy=(bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                )

        ax.set_ylabel("Skor (%)")
        ax.set_title(f"Evaluasi Retrieval & Kepatuhan Etika WasilahFiqh (N={total_n}, seed=42)")
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylim(0, 114)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(frameon=False, loc="upper right")
        fig.tight_layout()
        png_path = out_dir / "retrieval_comparison.png"
        fig.savefig(png_path)
        plt.close(fig)
        return str(png_path)
    except ImportError:
        svg_path = out_dir / "retrieval_comparison.svg"
        svg_lines = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="360" font-family="Arial, sans-serif">',
            '<rect width="100%" height="100%" fill="#ffffff"/>',
            f'<text x="380" y="28" text-anchor="middle" font-size="15" font-weight="bold">WasilahFiqh Evaluation Comparison (N={total_n}, seed=42)</text>',
        ]
        colors = {"bm25": "#64748b", "dense": "#b68a35", "hybrid": "#0f5c4d"}
        for g_idx, (m_key, lbl) in enumerate(zip(metrics_keys, labels)):
            gx = 70 + g_idx * 170
            svg_lines.append(f'<text x="{gx + 45}" y="335" text-anchor="middle" font-size="12">{lbl}</text>')
            for m_idx, row in enumerate(results):
                val = row[m_key]
                bh = int(val * 240)
                bx = gx + m_idx * 30
                by = 310 - bh
                svg_lines.append(
                    f'<rect x="{bx}" y="{by}" width="24" height="{bh}" fill="{colors[row["mode"]]}"/>'
                )
                svg_lines.append(
                    f'<text x="{bx + 12}" y="{by - 4}" text-anchor="middle" font-size="9">{val*100:.0f}%</text>'
                )
        svg_lines.append("</svg>")
        svg_path.write_text("\n".join(svg_lines), encoding="utf-8")
        return str(svg_path)


def main() -> None:
    random.seed(SEED)
    np.random.seed(SEED)

    eval_path = REPO_ROOT / "data" / "eval_questions.json"
    questions = json.loads(eval_path.read_text(encoding="utf-8"))

    retriever = HybridRetriever()
    llm_service = GroundedLLMService()
    gate = AbstentionGate(threshold=ABSTENTION_THRESHOLD)
    verifier = CitationVerifier()

    results = []
    for mode in ("bm25", "dense", "hybrid"):
        metrics = evaluate_mode(retriever, llm_service, gate, verifier, questions, mode)
        results.append(metrics)

    out_dir = REPO_ROOT / "experiments" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "eval_metrics.json"
    json_path.write_text(
        json.dumps(
            {
                "seed": SEED,
                "top_k": TOP_K,
                "abstention_threshold": ABSTENTION_THRESHOLD,
                "corpus_stats": retriever.stats(),
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    csv_path = out_dir / "eval_summary.csv"
    fieldnames = list(results[0].keys())
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    chart_path = write_chart(results, out_dir, len(questions))

    in_n = sum(1 for q in questions if not q["expected_abstain"])
    ood_n = sum(1 for q in questions if q["expected_abstain"])
    md_lines = [
        "# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)",
        "",
        f"- **Total Dokumen Korpus:** {retriever.stats()['total_documents']} (`{retriever.stats()['corpus_source']}`)",
        f"- **Total Pertanyaan Uji:** {len(questions)} ({in_n} *in-domain*, {ood_n} *out-of-domain / adversarial*)",
        f"- **Abstention Threshold:** `{ABSTENTION_THRESHOLD}` | **Top-K:** `{TOP_K}`",
        "",
        "| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in results:
        md_lines.append(
            f"| `{r['mode']}` | {r['recall_at_3']:.4f} | {r['precision_at_3']:.4f} | {r['mrr']:.4f} | "
            f"{r['in_domain_answer_rate']:.4f} | {r['true_abstention_rate']:.4f} | {r['abstention_accuracy']:.4f} | "
            f"{r['citation_faithfulness']:.4f} | {r['mazhab_attribution_accuracy']:.4f} | {r['mean_latency_ms']:.2f} |"
        )
    (out_dir / "EVAL_REPORT.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps(results, indent=2))
    print(f"Saved: {json_path}, {csv_path}, {chart_path}")


if __name__ == "__main__":
    main()
