"""Orchestration, bounded validation retries, and basic telemetry."""
import json
from time import perf_counter
from pydantic import ValidationError
from .models import Article, Classification, Analysis, Generation, Report, Trace
from .prompts import build_prompt
from .providers import Provider

class StageError(RuntimeError):
    pass

def validate_evidence(article: Article, result: Analysis):
    if any(c.evidence not in article.excerpt for c in result.claims):
        raise ValueError("A claim has evidence that is not an exact substring of the excerpt.")

def validate_references(result: Generation, count: int):
    for v in result.variants:
        if len(set(v.claim_ids)) != len(v.claim_ids) or any(i < 0 or i >= count for i in v.claim_ids):
            raise ValueError("Variant contains duplicate or nonexistent claim IDs.")

def execute_stage(provider, stage, schema, payload, check=None, max_attempts=2):
    system = build_prompt(stage, schema.model_json_schema())
    start = perf_counter()
    in_tokens, out_tokens = [], []
    request = dict(payload)
    for attempt in range(1, max_attempts + 1):
        try:
            reply = provider.complete(stage, system, request)
        except Exception as exc:
            raise StageError(f"{stage}: provider failed ({type(exc).__name__}).") from exc
        in_tokens.append(reply.input_tokens)
        out_tokens.append(reply.output_tokens)
        try:
            result = schema.model_validate_json(reply.text, strict=True)
            if check:
                check(result)
        except (ValueError, ValidationError) as exc:
            request = {**payload, "validation_feedback": str(exc)[:1000]}
            continue
        return result, Trace(stage=stage, elapsed_ms=round((perf_counter()-start)*1000, 2),
                             attempts=attempt, model=provider.model,
                             input_tokens=sum(in_tokens) if all(t is not None for t in in_tokens) else None,
                             output_tokens=sum(out_tokens) if all(t is not None for t in out_tokens) else None)
    raise StageError(f"{stage}: invalid output after {max_attempts} attempts. Details: {request.get('validation_feedback', 'Unknown error')}")

def run_article(article: Article, provider: Provider, mode="demo") -> Report:
    payload = {"article": article.model_dump(mode="json")}
    classification, t1 = execute_stage(provider, "classify", Classification, payload)
    analysis, t2 = execute_stage(provider, "analyze", Analysis,
                                 {**payload, "classification": classification.model_dump()},
                                 lambda a: validate_evidence(article, a))
    # Generation sees the approved claims, not the full untrusted source excerpt.
    generation, t3 = execute_stage(provider, "generate", Generation, {
        "article": {"id": article.id, "title": article.title, "source": article.source},
        "claims": [{"id": i, **c.model_dump()} for i, c in enumerate(analysis.claims)],
        "limitations": analysis.limitations,
    }, lambda g: validate_references(g, len(analysis.claims)))
    return Report(article=article, mode=mode, classification=classification, analysis=analysis,
                  generation=generation, traces=[t1,t2,t3], evidence_match_rate=1.0)
