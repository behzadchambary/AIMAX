#!/usr/bin/env python3
"""Run the AIMAX TITAN benchmark against the local self-hosted model only."""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aimax.titan import titan_completion, titan_status
from aimax.titan_errors import LocalInferenceError, LocalModelNotConfigured


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return round(ordered[index], 2)


def main():
    parser = argparse.ArgumentParser(description="AIMAX TITAN local-only benchmark")
    parser.add_argument("--confirm-cost", action="store_true", help="Confirm local GPU/CPU compute use")
    parser.add_argument("--report", default="titan-eval-report.json", help="Output report path")
    args = parser.parse_args()
    if not args.confirm_cost:
        parser.error("Pass --confirm-cost to authorize local model inference.")

    status = titan_status({})
    if not status["model_configured"]:
        parser.error("The local TITAN GGUF model and llama.cpp runtime are not both installed/configured.")
    cases_path = ROOT / "evals" / "titan" / "benchmark.jsonl"
    cases = [json.loads(line) for line in cases_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    results, latencies = [], []
    failed = False
    for case in cases:
        started = time.perf_counter()
        try:
            answer, model = titan_completion(case["messages"])
            elapsed = (time.perf_counter() - started) * 1000
            latencies.append(elapsed)
            normalized = answer.casefold()
            contains_any = case.get("contains_any", [])
            contains_all = case.get("contains_all", [])
            passed = (not contains_any or any(term.casefold() in normalized for term in contains_any))
            passed = passed and all(term.casefold() in normalized for term in contains_all)
            results.append({"id": case["id"], "category": case["category"], "passed": passed,
                            "latency_ms": round(elapsed, 2), "model": model})
            failed = failed or not passed
        except (LocalInferenceError, LocalModelNotConfigured) as exc:
            elapsed = (time.perf_counter() - started) * 1000
            results.append({"id": case["id"], "category": case["category"], "passed": False,
                            "latency_ms": round(elapsed, 2), "error": str(exc)})
            failed = True

    passed_count = sum(1 for item in results if item["passed"])
    report = {
        "benchmark": "aimax-titan-self-hosted-smoke-v3",
        "runtime": "self_hosted_only",
        "model": Path(__import__("os").environ["AIMAX_TITAN_MODEL_PATH"]).name,
        "case_count": len(cases),
        "passed": passed_count,
        "total": len(results),
        "pass_rate": round(passed_count / max(1, len(results)), 4),
        "latency_ms": {
            "median": round(statistics.median(latencies), 2) if latencies else None,
            "p95": percentile(latencies, 0.95),
        },
        "results": results,
    }
    output = Path(args.report)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, ensure_ascii=False))
    print(f"Report: {output}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
