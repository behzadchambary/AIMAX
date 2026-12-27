#!/usr/bin/env python3
"""Run the AIMAX TITAN smoke benchmark against its selected inference runtime.

Self-hosted mode is the default and does not call external inference APIs.
The benchmark consumes local compute and requires explicit confirmation.
"""
import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aimax.titan import titan_completion, titan_status
from aimax.providers import chat_completion, provider_status, ProviderError, ProviderNotConfigured


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return round(ordered[index], 2)


def main():
    parser = argparse.ArgumentParser(description="AIMAX TITAN local/legacy benchmark")
    parser.add_argument("--provider", help="Legacy hybrid mode only: run one configured provider ID")
    parser.add_argument("--confirm-cost", action="store_true", help="Confirm local compute use or legacy provider charges")
    parser.add_argument("--report", default="titan-eval-report.json", help="Output report path")
    args = parser.parse_args()
    if not args.confirm_cost:
        parser.error("Pass --confirm-cost to authorize model inference.")

    self_hosted = os.getenv("AIMAX_TITAN_ENGINE", "self_hosted").strip().lower() == "self_hosted"
    if self_hosted:
        status = titan_status({})
        if not status["model_configured"]:
            parser.error("The local TITAN GGUF model and llama.cpp runtime are not both installed/configured.")
        selected = [{
            "id": "local-self-hosted",
            "model": Path(os.environ["AIMAX_TITAN_MODEL_PATH"]).name,
        }]
    else:
        configured = provider_status()["providers"]
        selected = [p for p in configured if "text" in p["capabilities"] and (not args.provider or p["id"] == args.provider)]
        if not selected:
            parser.error("No matching legacy TITAN provider was found.")

    cases_path = ROOT / "evals" / "titan" / "benchmark.jsonl"
    cases = [json.loads(line) for line in cases_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = {"benchmark": "aimax-titan-smoke-v2", "runtime": "self_hosted" if self_hosted else "legacy_hybrid", "case_count": len(cases), "providers": []}
    failed = False
    for provider in selected:
        results, latencies = [], []
        for case in cases:
            started = time.perf_counter()
            try:
                if self_hosted:
                    answer, model = titan_completion(case["messages"])
                else:
                    answer, model = chat_completion(case["messages"], provider_id=provider["id"])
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
            except (ProviderError, ProviderNotConfigured) as exc:
                elapsed = (time.perf_counter() - started) * 1000
                results.append({"id": case["id"], "category": case["category"], "passed": False,
                                "latency_ms": round(elapsed, 2), "error": str(exc)})
                failed = True
        passed_count = sum(1 for item in results if item["passed"])
        report["providers"].append({
            "provider_id": provider["id"], "model": provider["model"],
            "passed": passed_count, "total": len(results),
            "pass_rate": round(passed_count / max(1, len(results)), 4),
            "latency_ms": {"median": round(statistics.median(latencies), 2) if latencies else None,
                           "p95": percentile(latencies, 0.95)},
            "results": results,
        })
    output = Path(args.report)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "providers"}, ensure_ascii=False))
    for item in report["providers"]:
        print(f'{item["provider_id"]}: {item["passed"]}/{item["total"]} passed; '
              f'median={item["latency_ms"]["median"]}ms; p95={item["latency_ms"]["p95"]}ms')
    print(f"Report: {output}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
