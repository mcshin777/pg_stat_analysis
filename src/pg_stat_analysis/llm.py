from __future__ import annotations

import json
import urllib.error
import urllib.request

from .models import AnalysisResult, LLMConfig, ReportSections


DEFAULT_BASE_URLS = {
    "lmstudio": "http://127.0.0.1:1234",
    "ollama": "http://127.0.0.1:11434",
    "vllm": "http://127.0.0.1:8000",
}


def enrich_report_with_llm(result: AnalysisResult, config: LLMConfig) -> ReportSections:
    if not config.enabled:
        return ReportSections(llm_status="LLM 보강 비활성화")

    try:
        content = _generate_completion(result, config)
        sections = _parse_completion(content)
        sections.llm_status = f"LLM 보강 적용됨 ({config.provider})"
        return sections
    except Exception as exc:  # pragma: no cover - defensive by design
        return ReportSections(llm_status=f"LLM 보강 생략: {exc}")


def resolve_base_url(provider: str, base_url: str | None) -> str:
    if base_url:
        return base_url.rstrip("/")
    return DEFAULT_BASE_URLS.get(provider.lower(), DEFAULT_BASE_URLS["lmstudio"])


def _generate_completion(result: AnalysisResult, config: LLMConfig) -> str:
    provider = config.provider.lower()
    if provider == "ollama":
        return _call_ollama(result, config)
    return _call_openai_compatible(result, config)


def _call_openai_compatible(result: AnalysisResult, config: LLMConfig) -> str:
    base_url = resolve_base_url(config.provider, config.base_url)
    url = f"{base_url}/v1/chat/completions"
    payload = {
        "model": config.model or "local-model",
        "temperature": 0.2,
        "messages": [
            {
                "role": "system",
                "content": (
                    "당신은 PostgreSQL 성능 분석가입니다. "
                    "주어진 규칙 기반 분석 결과를 한국어 Markdown 요약으로 정리하세요. "
                    "반드시 JSON으로만 응답하고 키는 executive_summary, finding_summary, recommendation_summary를 사용하세요."
                ),
            },
            {"role": "user", "content": _build_prompt(result)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "report_sections",
                "schema": {
                    "type": "object",
                    "properties": {
                        "executive_summary": {"type": "string"},
                        "finding_summary": {"type": "string"},
                        "recommendation_summary": {"type": "string"},
                    },
                    "required": [
                        "executive_summary",
                        "finding_summary",
                        "recommendation_summary",
                    ],
                    "additionalProperties": False,
                },
            },
        },
    }
    response = _post_json(url, payload, timeout=config.timeout)
    body = json.loads(response)
    return body["choices"][0]["message"]["content"]


def _call_ollama(result: AnalysisResult, config: LLMConfig) -> str:
    base_url = resolve_base_url(config.provider, config.base_url)
    url = f"{base_url}/api/generate"
    payload = {
        "model": config.model or "llama3",
        "prompt": (
            "다음 규칙 기반 분석 결과를 바탕으로 한국어 JSON을 생성하세요. "
            "키는 executive_summary, finding_summary, recommendation_summary 입니다.\n\n"
            + _build_prompt(result)
        ),
        "stream": False,
        "format": {
            "type": "object",
            "properties": {
                "executive_summary": {"type": "string"},
                "finding_summary": {"type": "string"},
                "recommendation_summary": {"type": "string"},
            },
            "required": [
                "executive_summary",
                "finding_summary",
                "recommendation_summary",
            ],
        },
    }
    response = _post_json(url, payload, timeout=config.timeout)
    body = json.loads(response)
    return body["response"]


def _post_json(url: str, payload: dict[str, object], timeout: float) -> str:
    request = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise RuntimeError(f"엔드포인트 연결 실패: {exc.reason}") from exc


def _build_prompt(result: AnalysisResult) -> str:
    top_queries = []
    for item in result.top_queries:
        top_queries.append(
            {
                "query": item.query,
                "score": round(item.score, 2),
                "calls": item.calls,
                "total_exec_time": item.total_exec_time,
                "mean_exec_time": item.mean_exec_time,
                "rows": item.rows,
                "insight": item.insight,
            }
        )
    payload = {
        "summary": {
            "total_queries": result.summary.total_queries,
            "total_calls": result.summary.total_calls,
            "total_exec_time": result.summary.total_exec_time,
            "weighted_mean_exec_time": result.summary.weighted_mean_exec_time,
            "top_total_time_share": result.summary.top_total_time_share,
        },
        "findings": [{"title": item.title, "detail": item.detail} for item in result.findings],
        "top_queries": top_queries,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _parse_completion(content: str) -> ReportSections:
    data = json.loads(content)
    return ReportSections(
        executive_summary=data.get("executive_summary"),
        finding_summary=data.get("finding_summary"),
        recommendation_summary=data.get("recommendation_summary"),
    )
