from __future__ import annotations

from .models import AnalysisFinding, AnalysisResult, QueryStat, SummaryStats


def analyze_query_stats(stats: list[QueryStat], top_n: int = 5) -> AnalysisResult:
    if not stats:
        raise ValueError("분석할 쿼리 통계가 없습니다.")

    total_calls = sum(item.calls for item in stats)
    total_exec_time = sum(item.total_exec_time for item in stats)
    weighted_mean = total_exec_time / total_calls if total_calls > 0 else 0.0

    scored = _score_queries(stats, total_exec_time)
    top_queries = sorted(scored, key=lambda item: item.score, reverse=True)[:top_n]
    findings = _build_findings(scored, total_exec_time, total_calls, weighted_mean)
    top_total_share = (
        sum(item.total_exec_time for item in top_queries) / total_exec_time if total_exec_time > 0 else 0.0
    )

    summary = SummaryStats(
        total_queries=len(stats),
        total_calls=total_calls,
        total_exec_time=total_exec_time,
        weighted_mean_exec_time=weighted_mean,
        top_total_time_share=top_total_share,
    )
    return AnalysisResult(summary=summary, top_queries=top_queries, findings=findings)


def _score_queries(stats: list[QueryStat], total_exec_time: float) -> list[QueryStat]:
    max_calls = max(item.calls for item in stats) or 1.0
    max_mean = max(item.mean_exec_time for item in stats) or 1.0
    max_ms_per_row = max(item.ms_per_row for item in stats) or 1.0

    scored: list[QueryStat] = []
    for item in stats:
        total_time_share = item.total_exec_time / total_exec_time if total_exec_time > 0 else 0.0
        call_factor = item.calls / max_calls
        mean_factor = item.mean_exec_time / max_mean
        inefficiency_factor = item.ms_per_row / max_ms_per_row if max_ms_per_row > 0 else 0.0
        score = (
            (total_time_share * 0.45)
            + (mean_factor * 0.25)
            + (call_factor * 0.2)
            + (inefficiency_factor * 0.1)
        ) * 100
        scored_item = QueryStat(
            query=item.query,
            calls=item.calls,
            total_exec_time=item.total_exec_time,
            mean_exec_time=item.mean_exec_time,
            rows=item.rows,
            score=score,
            score_breakdown={
                "total_time_share": total_time_share,
                "call_factor": call_factor,
                "mean_factor": mean_factor,
                "inefficiency_factor": inefficiency_factor,
            },
            insight=_build_query_insight(item, total_time_share, mean_factor, call_factor, inefficiency_factor),
        )
        scored.append(scored_item)
    return scored


def _build_query_insight(
    item: QueryStat,
    total_time_share: float,
    mean_factor: float,
    call_factor: float,
    inefficiency_factor: float,
) -> str:
    reasons: list[str] = []
    if total_time_share >= 0.2:
        reasons.append("전체 실행시간 비중이 큽니다")
    if mean_factor >= 0.6:
        reasons.append("평균 실행시간이 높습니다")
    if call_factor >= 0.7:
        reasons.append("호출 빈도가 높습니다")
    if inefficiency_factor >= 0.6 and item.rows <= item.calls:
        reasons.append("행 대비 비용이 높습니다")
    if not reasons:
        reasons.append("여러 지표가 복합적으로 높게 나타났습니다")
    return ", ".join(reasons) + "."


def _build_findings(
    stats: list[QueryStat],
    total_exec_time: float,
    total_calls: float,
    weighted_mean: float,
) -> list[AnalysisFinding]:
    findings: list[AnalysisFinding] = []
    if not stats:
        return findings

    top_by_total = max(stats, key=lambda item: item.total_exec_time)
    share = top_by_total.total_exec_time / total_exec_time if total_exec_time > 0 else 0.0
    if share >= 0.35:
        findings.append(
            AnalysisFinding(
                title="총 실행시간 편중",
                detail=(
                    f"가장 무거운 쿼리 1개가 전체 실행시간의 {share:.1%}를 차지합니다. "
                    "해당 쿼리 튜닝이 전체 체감 성능 개선에 가장 직접적일 수 있습니다."
                ),
            )
        )

    top_by_calls = max(stats, key=lambda item: item.calls)
    call_share = top_by_calls.calls / total_calls if total_calls > 0 else 0.0
    if call_share >= 0.3:
        findings.append(
            AnalysisFinding(
                title="호출수 과다",
                detail=(
                    f"가장 많이 호출된 쿼리 1개가 전체 호출의 {call_share:.1%}를 차지합니다. "
                    "애플리케이션 단에서 중복 호출, 캐시 미활용, N+1 패턴을 점검할 가치가 있습니다."
                ),
            )
        )

    slow_queries = [item for item in stats if item.mean_exec_time >= max(weighted_mean * 3, 100)]
    if slow_queries:
        findings.append(
            AnalysisFinding(
                title="평균 지연이 큰 쿼리 존재",
                detail=(
                    f"평균 실행시간이 임계치 이상인 쿼리가 {len(slow_queries)}개 있습니다. "
                    "인덱스 사용 여부, 정렬/집계 비용, 풀스캔 가능성을 우선 확인하는 것이 좋습니다."
                ),
            )
        )

    inefficient = [item for item in stats if item.rows > 0 and item.ms_per_row > weighted_mean]
    if inefficient:
        findings.append(
            AnalysisFinding(
                title="행 효율 저하 가능성",
                detail=(
                    f"rows 대비 시간이 큰 쿼리가 {len(inefficient)}개 보입니다. "
                    "불필요한 데이터 접근이나 비효율적인 실행 계획을 의심해볼 수 있습니다."
                ),
            )
        )

    if not findings:
        findings.append(
            AnalysisFinding(
                title="뚜렷한 단일 병목은 제한적",
                detail="지표가 여러 쿼리에 분산되어 있어, 상위 개선 후보를 순차적으로 점검하는 접근이 적절합니다.",
            )
        )
    return findings
