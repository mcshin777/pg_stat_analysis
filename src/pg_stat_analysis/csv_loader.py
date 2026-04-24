from __future__ import annotations

import csv
from pathlib import Path

from .models import QueryStat

REQUIRED_COLUMNS = ("query", "calls", "total_exec_time", "mean_exec_time", "rows")


class CSVValidationError(ValueError):
    """Raised when the CSV input cannot be processed."""


def load_query_stats(path: str | Path) -> list[QueryStat]:
    csv_path = Path(path)
    if not csv_path.exists():
        raise CSVValidationError(f"CSV 파일을 찾을 수 없습니다: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise CSVValidationError("CSV 헤더가 비어 있습니다.")

        missing = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
        if missing:
            joined = ", ".join(missing)
            raise CSVValidationError(f"필수 컬럼이 누락되었습니다: {joined}")

        stats: list[QueryStat] = []
        for index, row in enumerate(reader, start=2):
            query = (row.get("query") or "").strip()
            if not query:
                query = "<empty query>"
            try:
                stat = QueryStat(
                    query=query,
                    calls=_parse_float(row["calls"], "calls", index),
                    total_exec_time=_parse_float(row["total_exec_time"], "total_exec_time", index),
                    mean_exec_time=_parse_float(row["mean_exec_time"], "mean_exec_time", index),
                    rows=_parse_float(row["rows"], "rows", index),
                )
            except KeyError as exc:
                raise CSVValidationError(f"{index}행에서 컬럼을 찾지 못했습니다: {exc}") from exc
            stats.append(stat)

    if not stats:
        raise CSVValidationError("CSV 데이터가 비어 있습니다.")
    return stats


def _parse_float(raw_value: str | None, column: str, line_no: int) -> float:
    value = (raw_value or "").strip()
    if not value:
        return 0.0
    try:
        return float(value)
    except ValueError as exc:
        raise CSVValidationError(f"{line_no}행의 {column} 값이 숫자가 아닙니다: {value}") from exc
