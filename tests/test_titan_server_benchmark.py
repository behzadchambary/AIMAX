import unittest

from titan_core.benchmark_server import percentile, summarize_results


class TitanServerBenchmarkTests(unittest.TestCase):
    def test_percentiles_and_status_summary(self):
        self.assertEqual(percentile([1.0, 2.0, 3.0, 4.0], 0.5), 2.5)
        report = summarize_results([
            {"status": 200, "latency_ms": 10.0},
            {"status": 503, "latency_ms": 20.0},
            {"status": "network_error", "latency_ms": 30.0},
        ], 2.0)
        self.assertEqual(report["requests"], 3)
        self.assertEqual(report["status_counts"]["503"], 1)
        self.assertEqual(report["latency_ms"]["p50"], 20.0)
        self.assertEqual(report["latency_ms"]["p95"], 29.0)

    def test_empty_result_summary(self):
        report = summarize_results([], 0.0)
        self.assertIsNone(report["latency_ms"]["p95"])
        self.assertEqual(report["requests_per_second"], 0.0)


if __name__ == "__main__":
    unittest.main()