from __future__ import annotations

import unittest

from pg_stat_analysis.models import AnalysisFinding, AnalysisResult, QueryStat, ReportSections, SummaryStats
from pg_stat_analysis.report import render_markdown_report


class ReportTests(unittest.TestCase):
    def test_render_markdown_contains_sections(self) -> None:
        result = AnalysisResult(
            summary=SummaryStats(
                total_queries=2,
                total_calls=20,
                total_exec_time=500,
                weighted_mean_exec_time=25,
                top_total_time_share=0.8,
            ),
            top_queries=[
                QueryStat(
                    query="select * from table",
                    calls=10,
                    total_exec_time=400,
                    mean_exec_time=40,
                    rows=10,
                    score=88.2,
                    insight="전체 실행시간 비중이 큽니다.",
                )
            ],
            findings=[AnalysisFinding(title="총 실행시간 편중", detail="상위 쿼리 편중이 있습니다.")],
        )
        rendered = render_markdown_report(
            result,
            ReportSections(executive_summary="요약", finding_summary="해석", recommendation_summary="권고", llm_status="적용"),
            source_name="sample.csv",
        )
        self.assertIn("# pg_stat_statements 분석 리포트", rendered)
        self.assertIn("## 개선 대상 쿼리", rendered)
        self.assertIn("## LLM 상태", rendered)
