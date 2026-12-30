from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class Article(StrictModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=500)
    source: str = Field(min_length=1)
    url: HttpUrl
    excerpt: str = Field(min_length=1, max_length=12000)
    published: str = ""

class Classification(StrictModel):
    category: Literal["technology", "business", "science", "health", "environment", "politics", "other"]
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    emotion: Literal["none", "joy", "hope", "anger", "fear", "sadness", "frustration", "concern", "surprise", "mixed"]
    emotion_rationale: str = Field(min_length=1, max_length=500)
    keywords: list[str] = Field(min_length=1, max_length=6)

class Claim(StrictModel):
    statement: str = Field(min_length=1)
    evidence: str = Field(min_length=1, description="Exact excerpt substring supporting the statement.")

class Analysis(StrictModel):
    summary: str = Field(min_length=1)
    claims: list[Claim] = Field(min_length=1, max_length=5)
    limitations: list[str] = Field(min_length=1)

Style = Literal["straight_news", "executive_brief", "newsletter", "social_post", "plain_language"]
STYLES = ("straight_news", "executive_brief", "newsletter", "social_post", "plain_language")

class Variant(StrictModel):
    style: Style
    text: str = Field(min_length=1)
    claim_ids: list[int] = Field(min_length=1)

class Generation(StrictModel):
    variants: list[Variant] = Field(min_length=5, max_length=5)
    @model_validator(mode="after")
    def check_styles(self):
        if set(v.style for v in self.variants) != set(STYLES):
            raise ValueError("Supply each of the five styles exactly once")
        return self

class Trace(StrictModel):
    stage: str
    elapsed_ms: float
    attempts: int
    input_tokens: int | None = None
    output_tokens: int | None = None
    model: str

class Report(StrictModel):
    article: Article
    mode: Literal["demo", "live"]
    classification: Classification
    analysis: Analysis
    generation: Generation
    traces: list[Trace]
    evidence_match_rate: float
    validation_note: str = "Exact substring and claim-ID checks only; semantic factuality requires human review."
