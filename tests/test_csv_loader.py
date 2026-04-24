from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pg_stat_analysis.csv_loader import CSVValidationError, load_query_stats


class CSVLoaderTests(unittest.TestCase):
    def test_load_valid_csv(self) -> None:
        path = self._write_csv(
            "query,calls,total_exec_time,mean_exec_time,rows\n"
            "select 1,10,100,10,10\n"
        )
        stats = load_query_stats(path)
        self.assertEqual(len(stats), 1)
        self.assertEqual(stats[0].query, "select 1")

    def test_missing_required_columns(self) -> None:
        path = self._write_csv("query,calls,total_exec_time\nselect 1,10,100\n")
        with self.assertRaises(CSVValidationError):
            load_query_stats(path)

    def test_invalid_numeric_value(self) -> None:
        path = self._write_csv(
            "query,calls,total_exec_time,mean_exec_time,rows\n"
            "select 1,abc,100,10,10\n"
        )
        with self.assertRaises(CSVValidationError):
            load_query_stats(path)

    def _write_csv(self, content: str) -> Path:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        path = Path(temp_dir.name) / "sample.csv"
        path.write_text(content, encoding="utf-8")
        return path
