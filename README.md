# pg_stat_analysis

`pg_stat_statements` CSV 파일을 읽어 Markdown 분석 리포트를 생성하는 CLI 도구입니다.

## 빠른 시작

```bash
python -m pg_stat_analysis --input sample.csv
```

LLM 보강을 사용하려면:

```bash
python -m pg_stat_analysis --input sample.csv --llm-enabled --model local-model
```

기본 LLM 설정은 로컬 LM Studio를 가정합니다.

## 샘플 실행

```bash
python -m pg_stat_analysis --input samples/postgresql_docs_pg_stat_statements_sample.csv
```

리포트를 파일로 저장하려면:

```bash
python -m pg_stat_analysis --input samples/postgresql_docs_pg_stat_statements_sample.csv --output samples/report.md
```

## LLM 사용법

공통 옵션은 아래와 같습니다.

- `--llm-enabled`: LLM 보강 활성화
- `--provider`: `lmstudio`, `ollama`, `vllm` 중 선택
- `--base-url`: LLM 서버 주소
- `--model`: 실제 서빙 중인 모델 이름
- `--timeout`: 응답 대기 시간(초)

### LM Studio

기본적으로 로컬 LM Studio를 `http://127.0.0.1:1234`로 가정합니다.

```bash
python -m pg_stat_analysis \
  --input samples/postgresql_docs_pg_stat_statements_sample.csv \
  --output samples/report_lmstudio.md \
  --llm-enabled \
  --provider lmstudio \
  --base-url http://127.0.0.1:1234 \
  --model your-model-name \
  --timeout 120
```

### Ollama

로컬 Ollama는 보통 `http://127.0.0.1:11434`를 사용합니다.

```bash
python -m pg_stat_analysis \
  --input samples/postgresql_docs_pg_stat_statements_sample.csv \
  --output samples/report_ollama.md \
  --llm-enabled \
  --provider ollama \
  --base-url http://127.0.0.1:11434 \
  --model llama3 \
  --timeout 120
```

원격 Ollama도 동일하게 `--base-url`만 바꾸면 됩니다.

```bash
python -m pg_stat_analysis \
  --input samples/postgresql_docs_pg_stat_statements_sample.csv \
  --output samples/report_ollama_remote.md \
  --llm-enabled \
  --provider ollama \
  --base-url http://YOUR_OLLAMA_HOST:11434 \
  --model llama3 \
  --timeout 120
```

### vLLM

vLLM은 OpenAI 호환 API 형태로 `http://127.0.0.1:8000` 같은 주소를 자주 사용합니다.

```bash
python -m pg_stat_analysis \
  --input samples/postgresql_docs_pg_stat_statements_sample.csv \
  --output samples/report_vllm.md \
  --llm-enabled \
  --provider vllm \
  --base-url http://127.0.0.1:8000 \
  --model your-model-name \
  --timeout 120
```

원격 vLLM도 같은 방식으로 사용할 수 있습니다.

```bash
python -m pg_stat_analysis \
  --input samples/postgresql_docs_pg_stat_statements_sample.csv \
  --output samples/report_vllm_remote.md \
  --llm-enabled \
  --provider vllm \
  --base-url http://YOUR_VLLM_HOST:8000 \
  --model your-model-name \
  --timeout 120
```

## 참고

- `lmstudio`와 `vllm`은 OpenAI 호환 `/v1/chat/completions` 엔드포인트를 사용합니다.
- `ollama`는 `/api/generate` 엔드포인트를 사용합니다.
- `--model` 값은 각 서버에서 실제로 로드된 모델 이름과 일치해야 합니다.
- LLM 호출이 실패하거나 시간 초과가 나면 규칙 기반 리포트는 계속 생성되고, 리포트에 LLM 보강 생략 상태가 기록됩니다.
