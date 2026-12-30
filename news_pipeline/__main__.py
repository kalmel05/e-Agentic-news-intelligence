import argparse
import json
import sys
from pathlib import Path
from .ingest import load_samples, ingest_rss
from .providers import DemoProvider, make_provider
from .pipeline import run_article, StageError

ROOT = Path(__file__).resolve().parent.parent

def main():
    parser = argparse.ArgumentParser(description="Classify, analyze and rewrite news excerpts.")
    parser.add_argument("--mode", choices=["demo","live"], default="demo")
    parser.add_argument("--rss", help="Public RSS feed URL (live mode only).")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--provider", choices=["groq", "claude"], default="groq")
    parser.add_argument("--model", help="Override the provider model ID.")
    parser.add_argument("--articles", type=Path, help="Local JSON list of articles (live mode only).")
    parser.add_argument("--output", type=Path, default=Path("outputs/run.json"))
    args = parser.parse_args()
    if not 1 <= args.limit <= 20:
        parser.error("--limit must be 1–20")
    if args.rss and args.articles:
        parser.error("Choose either --rss or --articles.")
    if (args.rss or args.articles) and args.mode != "live":
        parser.error("Demo mode supports bundled mock fixtures only.")
    try:
        if args.mode == "demo":
            provider = DemoProvider(ROOT / "data/mock_responses.json")
        else:
            provider = make_provider(args.provider, args.model)
        articles = ingest_rss(args.rss, args.limit) if args.rss else load_samples(args.articles or ROOT/"data/sample_articles.json")[:args.limit]
    except (ValueError, ImportError, OSError) as exc:
        parser.exit(2, f"Setup error: {exc}\n")
    reports, errors = [], []
    for article in articles:
        try:
            result = run_article(article, provider, args.mode)
        except StageError as exc:
            errors.append({"article_id": article.id, "error": str(exc)})
            print(f"Skipped {article.id}: {exc}", file=sys.stderr)
            continue
        reports.append(result.model_dump(mode="json"))
        print(f"{article.title} — {result.classification.category} ({result.classification.sentiment}, {result.classification.emotion})")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"mode": args.mode, "reports": reports, "errors": errors}, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(f"Saved {len(reports)} reports, {len(errors)} failed to {args.output}")
    return 1 if errors else 0

if __name__ == "__main__":
    raise SystemExit(main())
