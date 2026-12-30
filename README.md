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

## Run locally (no API key)

Python 3.11+ is recommended. From the extracted repository:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements-demo.txt
python -m news_pipeline
```

This processes three fictional sample articles and writes `outputs/run.json`. A pre-generated example is in [examples/demo_run.json](examples/demo_run.json).

To browse results in an optional dashboard:

```bash
python -m pip install -r requirements-ui.txt
streamlit run dashboard.py
```

The dashboard opens the saved example by default. Choose Upload saved report for older runs, or Run a live feed to select a provider and feed, process 1–5 articles, inspect sentiment/emotion distributions, and download a JSON report. Live mode requires your own API credentials in the terminal.

## Live mode with Groq (optional)

Groq has a limited free tier; availability and quotas depend on your account. Use a free-tier model available in your account, and do not enable paid billing if you want to avoid charges.

```bash
python -m pip install -r requirements.txt
export GROQ_API_KEY="your-key"
python -m news_pipeline --mode live --provider groq --limit 1
python -m news_pipeline --mode live --provider groq --rss "https://www.theguardian.com/commentisfree/rss" --limit 3
```

The default Groq model ID is `openai/gpt-oss-20b`; use `--model` or `GROQ_MODEL` to override it. The RSS client uses a system TLS context augmented with certifi roots, a request timeout and a 2 MB response cap. It does not disable certificate checks. Only trusted public URLs should be used in the local CLI.

## Live Claude mode (optional, may incur charges)

1. Create an API key in the [Claude Console](https://platform.claude.com/).
2. Select a model ID available to your account.
3. Install the live dependencies and export the variables in your own shell:

```bash
python -m pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key"  # never commit a real key
export ANTHROPIC_MODEL="your-available-model-id"
python -m news_pipeline --mode live --provider claude --limit 1
```

The example above requests actual Claude output for one fictional sample. For a trusted public RSS feed:

```bash
python -m news_pipeline --mode live --provider claude --rss "https://your-public-feed.example/rss" --limit 3
```

Replace the example URL with an actual feed. Only titles, excerpts and metadata are ingested; no full articles are scraped. Review feed usage terms before publishing output. API access may cost money; each article triggers three model requests, plus any validation retries and SDK transport retries. The original implementation was tested locally by the project owner with Groq on sample and real RSS inputs. This upgraded version's new emotion and dashboard features still require live testing. Claude has not been live-tested.

Environment values are read from the shell (the `.env.example` file is documentation, not automatically loaded). A missing model or key produces a setup error.

## Validation and evaluation

- Pydantic validates the response shape, topic/tonality labels and five distinct writing styles.
- Every evidence quote must match an exact substring of the provided excerpt.
- Every generated variant must refer to valid, nonduplicate zero-based claim IDs.
- Invalid responses receive a bounded correction attempt; downstream work stops on persistent failure.
- Each successful stage records wall-clock elapsed time, validation attempts and provider-reported token counts where available. Demo timing measures fixture execution only, and its token counts are null.
- The system prompt labels article contents as untrusted and instructs the model not to follow instructions embedded in them. This is a mitigation, not a security guarantee.

**Important limitation:** Exact quote matching and valid IDs do not prove that a claim or rewritten variant is semantically supported. Classifications and summaries have not been validated against a human-labeled benchmark. A report's evidence match rate is a gate on accepted output, not a measured factuality accuracy score.

To extend evaluation, create a human-reviewed set of excerpts and score category accuracy, claim support, citation correctness, omitted important claims and variant factuality. Run both normal and adversarial inputs, log unsuccessful requests and compare latency and token use over repeated runs. Do not report mock results as measured model performance.

## Emotion and sentiment evaluation

Sentiment describes the expressed positive, negative, neutral or mixed tone; emotion describes the dominant expression in the wording, not a prediction of the author's private mental state. The neutral emotion label is `none`. The model provides a short rationale.

Ten fictional, manually labeled examples are included as a small reproducible sanity check. Run the complete pipeline on all ten, then compare its classifications to the supplied labels:

```bash
python -m news_pipeline --mode live --provider groq --articles data/emotion_benchmark.json --limit 10 --output outputs/benchmark_run.json
python -m news_pipeline.evaluate outputs/benchmark_run.json
```

The scorer reports emotion and sentiment accuracy over all ten cases, counting missing results as incorrect. Labels are subjective and the benchmark is small, synthetic and intentionally easy; do not generalize accuracy to real journalism, hallucination detection or real-world emotion recognition. No benchmark scores are supplied until a live evaluation actually runs. For semantic claim support, separately review the source excerpt and each claim/variant.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover demo orchestration, invalid JSON recovery, unsupported evidence, invalid claim IDs, duplicate styles, provider failure, HTML normalization and the Claude adapter with a mock client. The GitHub Actions workflow can run these tests without an API key.

## Repository layout

```
news_pipeline/           # schemas, prompts, provider, ingestion, orchestration, CLI
data/                    # synthetic excerpts and mock responses
examples/demo_run.json   # offline run artifact
tests/                   # offline unit tests
dashboard.py             # local Streamlit live runner and report explorer
requirements*.txt        # dependency profiles
.github/workflows/       # offline CI
.env.example             # placeholder environment variables
```

## Next steps before presenting the project

- Run live Claude on a small, permitted feed and review the generated outputs against their excerpts.
- Add human-reviewed examples and genuine model metrics to the repository.
- Experiment with the agent prompts and document the changes and failure cases.
- Add explicit feed/network limits before deploying a public service.
