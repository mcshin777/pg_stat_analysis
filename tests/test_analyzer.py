from __future__ import annotations

import unittest

from pg_stat_analysis.analyzer import analyze_query_stats
from pg_stat_analysis.models import QueryStat


class AnalyzerTests(unittest.TestCase):
    def test_analyze_prioritizes_heavy_queries(self) -> None:
        stats = [
            QueryStat(query="heavy", calls=100, total_exec_time=10000, mean_exec_time=100, rows=10),
            QueryStat(query="chatty", calls=1000, total_exec_time=5000, mean_exec_time=5, rows=1000),
            QueryStat(query="light", calls=10, total_exec_time=100, mean_exec_time=10, rows=100),
        ]
        result = analyze_query_stats(stats, top_n=2)
        self.assertEqual(len(result.top_queries), 2)
        self.assertEqual(result.top_queries[0].query, "heavy")
        self.assertGreater(result.summary.total_exec_time, 0)

    def test_analysis_emits_findings(self) -> None:
        stats = [
            QueryStat(query="heavy", calls=20, total_exec_time=8000, mean_exec_time=400, rows=5),
            QueryStat(query="other", calls=10, total_exec_time=200, mean_exec_time=20, rows=100),
        ]
        result = analyze_query_stats(stats)
        self.assertTrue(result.findings)
