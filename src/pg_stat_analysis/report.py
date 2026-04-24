from __future__ import annotations

from .models import AnalysisResult, QueryStat, ReportSections


def render_markdown_report(
    result: AnalysisResult,
    llm_sections: ReportSections | None = None,
    source_name: str | None = None,
) -> str:
    lines: list[str] = []
    lines.append("# pg_stat_statements 분석 리포트")
    if source_name:
        lines.append("")
        lines.append(f"- 입력 파일: `{source_name}`")

    lines.append("")
    lines.append("## 전체 요약")
    lines.append("")
    lines.append(f"- 쿼리 수: {result.summary.total_queries:,}")
    lines.append(f"- 총 호출 수: {result.summary.total_calls:,.0f}")
    lines.append(f"- 총 실행시간: {result.summary.total_exec_time:,.2f} ms")
    lines.append(f"- 가중 평균 실행시간: {result.summary.weighted_mean_exec_time:,.2f} ms")
    lines.append(f"- 상위 개선 후보 Top N 실행시간 점유율: {result.summary.top_total_time_share:.1%}")

    if llm_sections and llm_sections.executive_summary:
        lines.append("")
        lines.append("### LLM 요약")
        lines.append("")
        lines.append(llm_sections.executive_summary)

    lines.append("")
    lines.append("## 특이점")
    lines.append("")
    for finding in result.findings:
        lines.append(f"- **{finding.title}**: {finding.detail}")

    if llm_sections and llm_sections.finding_summary:
        lines.append("")
        lines.append("### LLM 해석")
        lines.append("")
        lines.append(llm_sections.finding_summary)

    lines.append("")
    lines.append("## 개선 대상 쿼리")
    lines.append("")
    for index, item in enumerate(result.top_queries, start=1):
        lines.extend(_render_query(index, item))

    if llm_sections and llm_sections.recommendation_summary:
        lines.append("")
        lines.append("## LLM 권고")
        lines.append("")
        lines.append(llm_sections.recommendation_summary)

    if llm_sections and llm_sections.llm_status:
        lines.append("")
        lines.append("## LLM 상태")
        lines.append("")
        lines.append(f"- {llm_sections.llm_status}")

    lines.append("")
    return "\n".join(lines)


def _render_query(index: int, item: QueryStat) -> list[str]:
    query_preview = _shorten_query(item.query)
    return [
        f"### {index}. 점수 {item.score:.2f}",
        "",
        f"- 쿼리: `{query_preview}`",
        f"- 총 실행시간: {item.total_exec_time:,.2f} ms",
        f"- 평균 실행시간: {item.mean_exec_time:,.2f} ms",
        f"- 호출 수: {item.calls:,.0f}",
        f"- rows/call: {item.rows_per_call:,.2f}",
        f"- ms/row: {item.ms_per_row:,.4f}",
        f"- 해석: {item.insight}",
        "",
    ]


def _shorten_query(query: str, limit: int = 160) -> str:
    normalized = " ".join(query.split())
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 3] + "..."
