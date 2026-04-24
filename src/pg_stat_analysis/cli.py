from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .analyzer import analyze_query_stats
from .csv_loader import CSVValidationError, load_query_stats
from .llm import enrich_report_with_llm, resolve_base_url
from .models import LLMConfig
from .report import render_markdown_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze pg_stat_statements CSV and generate a Markdown report.")
    parser.add_argument("--input", required=True, help="Path to pg_stat_statements CSV file.")
    parser.add_argument("--output", help="Path to write the Markdown report. Defaults to stdout.")
    parser.add_argument("--top-n", type=int, default=5, help="Number of improvement candidates to include.")
    parser.add_argument("--llm-enabled", action="store_true", help="Enable optional LLM summary enrichment.")
    parser.add_argument("--provider", default="lmstudio", choices=("lmstudio", "ollama", "vllm"))
    parser.add_argument("--base-url", help="LLM endpoint base URL.")
    parser.add_argument("--model", default="", help="LLM model name.")
    parser.add_argument("--timeout", type=float, default=30.0, help="LLM request timeout in seconds.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        stats = load_query_stats(args.input)
        analysis = analyze_query_stats(stats, top_n=max(args.top_n, 1))
    except (CSVValidationError, ValueError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1

    llm_config = LLMConfig(
        enabled=args.llm_enabled,
        provider=args.provider,
        base_url=resolve_base_url(args.provider, args.base_url),
        model=args.model,
        timeout=args.timeout,
    )
    llm_sections = enrich_report_with_llm(analysis, llm_config)
    report = render_markdown_report(analysis, llm_sections=llm_sections, source_name=Path(args.input).name)

    if args.output:
        output_path = Path(args.output)
        output_path.write_text(report, encoding="utf-8")
    else:
        print(report)
    return 0
