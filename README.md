# Claude Agentic News Pipeline

A three-stage LLM workflow for turning news excerpts into classified, source-linked summaries and five audience-specific writing formats. Supports Groq and Claude, sentiment and emotion detection, and a local interactive dashboard.

This is a fresh, portfolio-oriented reimplementation inspired by a previous news-analysis project. The repository is intended as an educational prototype, not as an autonomously publishing news system.

**Demo mode requires no API key.** The bundled articles are fictional and their agent responses are hand-authored mock fixtures, not Claude-generated results.

## Architecture

```mermaid
flowchart LR
    A[RSS or sample article] --> B[Classification agent]
    B --> C[Analysis agent]
    C --> D{Evidence checks}
    D -->|Pass| E[Writing agent]
    E --> F{Schema and claim IDs}
    F -->|Pass| G[JSON report]
    D -->|Invalid| H[Retry or stop]
    F -->|Invalid| H
    G --> I[Optional report explorer]
```

| Stage | Input | Output |
|---|---|---|
| Classification | Article title, source and excerpt | Category, sentiment, dominant emotion, rationale and keywords |
| Analysis | Article and classification | Summary, claims, verbatim source evidence and limitations |
| Generation | Numbered claims and limitations | Straight news, executive brief, newsletter, social post and plain-language variants |

The agents are role-specific LLM calls connected by Python orchestration, not autonomous agents with tools. Each stage uses a Pydantic schema and fails closed if validation cannot be satisfied after one correction attempt. The provider adapters use Claude's Messages API or Groq's chat-completions API with JSON requests and client-side Pydantic validation. Groq uses JSON object mode; the Claude adapter uses prompted JSON.

Features

Live RSS ingestion, preprocessing and deduplication

Sentiment and emotion classification with supporting rationale

Claim extraction and source evidence validation

Content generation across five writing styles

Multi-provider LLM integration

Error handling and automated retries

Execution time and token usage tracking

Interactive dashboard with sentiment and emotion distributions

Downloadable JSON reports

Live Test Results

Metric

Result

Articles processed

2

Failed articles

0

Writing variants

10

Reported tokens

10,642

Automated unit tests

13

Live testing was conducted using Groq's GPT-OSS 20B model on Guardian opinion articles. During testing, validation failures caused by paraphrased source evidence were addressed through prompt refinement and improved error reporting.

Getting Started

Requirements: Python 3.11+

git clone https://github.com/kalmel05/e-Agentic-news-intelligence.git
cd e-Agentic-news-intelligence

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements-ui.txt

Dashboard

streamlit run dashboard.py

The dashboard supports three modes:

Offline Demo: Explore sample articles and mock LLM responses without an API key.

Live Feed: Select a news source, model provider and number of articles to process.

Saved Report: Upload and visualize previously generated JSON reports.

Groq Integration

Configure your API key:

export GROQ_API_KEY="your-api-key"

Process a live news feed:

python -m news_pipeline --mode live --provider groq \
  --rss "https://www.theguardian.com/commentisfree/rss" \
  --limit 3

The default model is openai/gpt-oss-20b and can be configured using --model or GROQ_MODEL.

Claude Integration

export ANTHROPIC_API_KEY="your-api-key"
export ANTHROPIC_MODEL="your-model-id"

python -m news_pipeline --mode live --provider claude --limit 1

Both providers use the same orchestration and validation framework. API credentials are loaded from environment variables.

The Claude integration is implemented but has not yet been live-tested.

Validation and Error Handling

Schema validation: Pydantic validates required fields, classification labels and writing formats.

Evidence matching: Every supporting quotation must match an exact substring of the source excerpt.

Claim traceability: Generated content references valid claim IDs from the analysis stage.

Failure handling: Invalid outputs trigger a corrective retry. Persistent failures prevent downstream processing.

Execution monitoring: Each successful stage records execution time, validation attempts and reported token usage.

Secure RSS ingestion: HTTPS certificate verification, request timeouts and response size limits.

Exact evidence matching verifies that supporting quotations exist in the source. Semantic factual accuracy requires additional evaluation.

Sentiment and Emotion Classification

The classification agent identifies sentiment and the dominant emotion expressed in the article's language.

Sentiment: Positive, negative, neutral, mixed.

Emotion: Joy, hope, anger, fear, sadness, frustration, concern, surprise, mixed, none.

Each emotion classification includes a short rationale based on the supplied text.

Evaluation

The evaluation dataset contains 10 labeled synthetic examples for sentiment and emotion classification.

python -m news_pipeline --mode live --provider groq \
  --articles data/emotion_benchmark.json \
  --limit 10 \
  --output outputs/benchmark_run.json

python -m news_pipeline.evaluate outputs/benchmark_run.json

The evaluation script calculates sentiment and emotion classification accuracy against the labeled dataset, counting missing predictions as incorrect. Results are limited to the synthetic benchmark.

Testing

python -m unittest discover -s tests -v

Automated tests cover:

Pipeline orchestration

JSON and schema validation

Invalid response recovery

Source evidence matching

Claim reference validation

Emotion classification

Provider failures

Evaluation metric calculations

Claude and Groq API adapters

GitHub Actions runs offline tests without requiring API credentials.

Repository Structure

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

Tech Stack

Python · Groq API · Anthropic API · Pydantic · Feedparser · Streamlit · GitHub Actions

Future Improvements:
Cross-provider performance benchmarking
Semantic claim verification
Larger human-labeled evaluation dataset
Persistent article storage

Expanded prompt injection testingriment with the agent prompts and document the changes and failure cases.
- Add explicit feed/network limits before deploying a public service.
