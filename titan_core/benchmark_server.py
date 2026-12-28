"""Measure local TITAN API latency and overload behavior without logging prompts."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import statistics
import time
import urllib.error
import urllib.request


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def summarize_results(results: list[dict], elapsed_seconds: float) -> dict:
    latencies = [item["latency_ms"] for item in results if item.get("latency_ms") is not None]
    statuses = {}
    for item in results:
        key = str(item.get("status", "error"))
        statuses[key] = statuses.get(key, 0) + 1
    return {
        "requests": len(results),
        "completed": len(latencies),
        "elapsed_seconds": round(elapsed_seconds, 3),
        "requests_per_second": round(len(results) / max(elapsed_seconds, 1e-9), 3),
        "latency_ms": {
            "mean": round(statistics.mean(latencies), 2) if latencies else None,
            "p50": round(percentile(latencies, 0.50), 2) if latencies else None,
            "p95": round(percentile(latencies, 0.95), 2) if latencies else None,
            "max": round(max(latencies), 2) if latencies else None,
        },
        "status_counts": statuses,
    }


def run_one(url: str, token: str, message: str, timeout: float) -> dict:
    payload = json.dumps({"message": message}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url.rstrip("/") + "/v1/chat", data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
    )
    started = time.perf_counter()
    status = "error"
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        status = exc.code
        exc.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        status = "network_error"
    return {"status": status, "latency_ms": (time.perf_counter() - started) * 1000}


def benchmark(url: str, token: str, requests: int, concurrency: int, timeout: float, message: str) -> dict:
    if requests < 1 or concurrency < 1 or timeout <= 0:
        raise ValueError("requests/concurrency/timeout must be positive.")
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(run_one, url, token, message, timeout) for _ in range(requests)]
        results = [future.result() for future in concurrent.futures.as_completed(futures)]
    elapsed = time.perf_counter() - started
    return summarize_results(results, elapsed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="TITAN API base URL")
    parser.add_argument("--token", required=True, help="Bearer token; never printed")
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--message", default="Reply with a short readiness check.")
    args = parser.parse_args()
    report = benchmark(args.url, args.token, args.requests, args.concurrency, args.timeout, args.message)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()