from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class QueryStat:
    query: str
    calls: float
    total_exec_time: float
    mean_exec_time: float
    rows: float
    score: float = 0.0
    score_breakdown: dict[str, float] = field(default_factory=dict)
    insight: str = ""

    @property
    def rows_per_call(self) -> float:
        if self.calls <= 0:
            return 0.0
        return self.rows / self.calls

    @property
    def ms_per_row(self) -> float:
        if self.rows <= 0:
            return self.total_exec_time
        return self.total_exec_time / self.rows


@dataclass(slots=True)
class SummaryStats:
    total_queries: int
    total_calls: float
    total_exec_time: float
    weighted_mean_exec_time: float
    top_total_time_share: float


@dataclass(slots=True)
class AnalysisFinding:
    title: str
    detail: str


@dataclass(slots=True)
class AnalysisResult:
    summary: SummaryStats
    top_queries: list[QueryStat]
    findings: list[AnalysisFinding]


@dataclass(slots=True)
class LLMConfig:
    enabled: bool = False
    provider: str = "lmstudio"
    base_url: str = "http://127.0.0.1:1234"
    model: str = ""
    timeout: float = 30.0


@dataclass(slots=True)
class ReportSections:
    executive_summary: str | None = None
    finding_summary: str | None = None
    recommendation_summary: str | None = None
    llm_status: str | None = None
