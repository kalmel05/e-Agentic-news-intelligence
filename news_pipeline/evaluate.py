"""Score live reports against a small synthetic, manually labeled benchmark."""
import argparse
import json
from pathlib import Path

def evaluate(run, labels):
    if run.get("mode") != "live":
        raise ValueError("Use live model outputs, not demo fixtures.")
    predictions = {r["article"]["id"]: r["classification"] for r in run["reports"]}
    rows = []
    for article_id, expected in labels.items():
        predicted = predictions.get(article_id, {})
        rows.append({
            "article_id": article_id,
            "expected": expected,
            "predicted": {k: predicted.get(k) for k in ("sentiment", "emotion")},
        })
    n = len(rows)
    if not n:
        raise ValueError("The benchmark label set is empty.")
    completed = sum(r["article_id"] in predictions for r in rows)
    return {
        "benchmark_size": n,
        "completed": completed,
        "missing": n - completed,
        "emotion_accuracy": sum(r["expected"]["emotion"] == r["predicted"]["emotion"] for r in rows)/n,
        "sentiment_accuracy": sum(r["expected"]["sentiment"] == r["predicted"]["sentiment"] for r in rows)/n,
        "models": sorted({t["model"] for r in run["reports"] for t in r["traces"]}),
        "note": "Synthetic, hand-labeled examples only. Missing predictions count as incorrect. Labels may be subjective; this is not a factuality or production accuracy benchmark.",
        "cases": rows,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--labels", type=Path, default=Path("data/emotion_labels.json"))
    parser.add_argument("--output", type=Path, default=Path("outputs/emotion_evaluation.json"))
    args = parser.parse_args()
    result = evaluate(json.loads(args.run.read_text()), json.loads(args.labels.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+"\n")
    print(f"Completed: {result['completed']}/{result['benchmark_size']}")
    print(f"Emotion accuracy: {result['emotion_accuracy']:.1%}")
    print(f"Sentiment accuracy: {result['sentiment_accuracy']:.1%}")
    print(f"Saved to {args.output}")

if __name__ == "__main__":
    main()
