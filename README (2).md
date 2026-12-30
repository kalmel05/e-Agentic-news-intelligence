# Agentic News Intelligence

A three-stage LLM pipeline for processing live news feeds, classifying sentiment and emotion, extracting source-supported claims, and generating content across five writing formats. Supports Groq and Anthropic Claude with an interactive Streamlit dashboard.

## Architecture

```mermaid
flowchart LR
    A[RSS Feed] --> B[Classification Agent]
    B --> C[Analysis Agent]
    C --> D{Evidence Validation}
    D -->|Pass| E[Generation Agent]
    E --> F{Output Validation}
    F -->|Pass| G[JSON Report]
    D -->|Invalid| H[Retry or Stop]
    F -->|Invalid| H
    G --> I[Streamlit Dashboard]
```

| Stage | Input | Output |
| --- | --- | --- |
| Classification | Article title, source and excerpt | Category, sentiment, emotion, rationale and keywords |
| Analysis | Article and classification | Summary, extracted claims, source evidence and limitations |
| Generation | Numbered claims and limitations | Straight news, executive brief, newsletter, social post and plain-language variants |

The pipeline uses three role-specific LLM agents connected through Python orchestration. Each stage produces JSON validated against Pydantic schemas. Invalid responses trigger a corrective retry, and persistent failures stop downstream processing.

## Features

- Live RSS ingestion, preprocessing and deduplication
- Sentiment and emotion classification with supporting rationale
- Claim extraction and source evidence validation
- Content generation across five writing styles
- Multi-provider LLM integration
- Error handling and automated validation retries
- Execution time and token usage tracking
- Interactive sentiment and emotion charts
- Downloadable JSON reports

## Live Test Results

| Metric | Result |
| --- | ---: |
| Articles processed | 2 |
| Failed articles | 0 |
| Writing variants | 10 |
| Reported tokens | 10,642 |
| Automated unit tests included | 13 |

Live testing was conducted using Groq's GPT-OSS 20B model on Guardian opinion articles. During testing, validation failures caused by non-exact quotations were investigated through improved error reporting and prompt refinement, while retaining strict evidence matching.

## Getting Started

**Requirements:** Python 3.11+

```bash
git clone https://github.com/kalmel05/e-Agentic-news-intelligence.git
cd e-Agentic-news-intelligence

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements-ui.txt
```

### Dashboard

```bash
streamlit run dashboard.py
```

The dashboard supports three modes:

- **Offline Demo:** Explore fictional articles and mock LLM responses without an API key.
- **Live Feed:** Select a news source, model provider and number of articles to process.
- **Saved Report:** Upload and visualize previously generated JSON reports.

### Groq Integration

```bash
export GROQ_API_KEY="your-api-key"

python -m news_pipeline --mode live --provider groq \
  --rss "https://www.theguardian.com/commentisfree/rss" \
  --limit 3
```

The default model is `openai/gpt-oss-20b`. Override it using `--model` or `GROQ_MODEL`.

### Claude Integration

```bash
export ANTHROPIC_API_KEY="your-api-key"
export ANTHROPIC_MODEL="your-model-id"

python -m news_pipeline --mode live --provider claude --limit 1
```

Both providers use the same orchestration and validation framework. API credentials are loaded from environment variables. The Claude adapter is implemented but has not yet been live-tested.

## Validation and Error Handling

- **Schema validation:** Pydantic validates required fields, classification labels and writing formats.
- **Evidence matching:** Supporting quotations must match exact substrings of the source excerpt.
- **Claim traceability:** Generated variants reference valid claim IDs from the analysis stage.
- **Failure handling:** Invalid outputs trigger a corrective retry. Persistent failures stop downstream processing.
- **Execution monitoring:** Successful stages record execution time, validation attempts and reported token usage.
- **RSS ingestion:** HTTPS certificate verification, request timeouts and response size limits.

Exact evidence matching verifies that quotations exist in the source; semantic factual accuracy requires additional evaluation.

## Sentiment and Emotion Classification

**Sentiment:** Positive, negative, neutral, mixed.

**Emotion:** Joy, hope, anger, fear, sadness, frustration, concern, surprise, mixed, none.

Each emotion classification includes a rationale based on the supplied text.

### Evaluation

The evaluation dataset contains 10 labeled synthetic examples for sentiment and emotion classification.

```bash
python -m news_pipeline --mode live --provider groq \
  --articles data/emotion_benchmark.json \
  --limit 10 --output outputs/benchmark_run.json

python -m news_pipeline.evaluate outputs/benchmark_run.json
```

The evaluation script calculates classification accuracy against the labeled dataset, counting missing predictions as incorrect. Results are limited to the synthetic benchmark.

## Testing

```bash
python -m unittest discover -s tests -v
```

Tests cover pipeline orchestration, schema validation, response recovery, evidence matching, claim references, emotion classification, provider failures, evaluation metrics and mocked provider adapters. GitHub Actions runs offline tests without API credentials.

## Repository Structure

```text
news_pipeline/
├── __main__.py       # Command-line interface
├── ingest.py         # RSS ingestion and preprocessing
├── models.py         # Pydantic schemas
├── providers.py      # LLM provider integrations
├── prompts.py        # Agent instructions
├── pipeline.py       # Orchestration and validation
└── evaluate.py       # Classification evaluation

data/                 # Sample articles and benchmark dataset
examples/             # Sample pipeline reports
tests/                # Automated unit tests
dashboard.py          # Streamlit application
requirements.txt      # Project dependencies
.github/workflows/    # Continuous integration
.env.example          # Environment variable configuration
```

## Tech Stack

Python · Groq API · Anthropic API · Pydantic · Feedparser · Streamlit · GitHub Actions

## Future Improvements

- Cross-provider performance benchmarking
- Semantic claim verification
- Larger human-labeled evaluation dataset
- Persistent article storage
- Expanded prompt injection testing
