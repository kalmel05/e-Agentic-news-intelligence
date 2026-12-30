import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from news_pipeline.ingest import load_samples, plain_text
from news_pipeline.models import STYLES
from news_pipeline.providers import DemoProvider, ClaudeProvider, GroqProvider, Reply
from news_pipeline.pipeline import StageError, run_article

ROOT = Path(__file__).resolve().parent.parent

class AlteredProvider(DemoProvider):
    def __init__(self, stage, change, recover=False):
        super().__init__(ROOT / "data/mock_responses.json")
        self.stage, self.change, self.recover = stage, change, recover
        self.calls = []
    def complete(self, stage, system, payload):
        self.calls.append(stage)
        reply = super().complete(stage, system, payload)
        if stage == self.stage and (not self.recover or self.calls.count(stage) == 1):
            return Reply(self.change(reply.text))
        return reply

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.articles = load_samples(ROOT/"data/sample_articles.json")
        self.provider = DemoProvider(ROOT/"data/mock_responses.json")
    def test_all_samples(self):
        for article in self.articles:
            with self.subTest(article=article.id):
                report = run_article(article, self.provider)
                self.assertEqual(set(v.style for v in report.generation.variants), set(STYLES))
                self.assertEqual(len(report.traces),3)
                self.assertEqual(report.evidence_match_rate,1)
                self.assertEqual(report.mode,"demo")
                self.assertTrue(all(t.input_tokens is None for t in report.traces))
    def test_emotion_fields(self):
        result = run_article(self.articles[0], self.provider)
        self.assertEqual(result.classification.emotion, "none")
        self.assertTrue(result.classification.emotion_rationale)
    def test_invalid_emotion_rejected(self):
        def corrupt(s):
            obj=json.loads(s); obj["emotion"]="impossible-label"
            return json.dumps(obj)
        with self.assertRaises(StageError):
            run_article(self.articles[0], AlteredProvider("classify",corrupt))
    def test_groq_adapter_with_mock_client(self):
        calls=[]
        def create(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop",message=SimpleNamespace(content='{"ok":true}'))],usage=SimpleNamespace(prompt_tokens=10,completion_tokens=12))
        client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        reply=GroqProvider("test-model",client=client).complete("classify","system",{})
        self.assertEqual(reply.output_tokens,12)
        self.assertEqual(calls[0]["response_format"],{"type":"json_object"})
    def test_evaluation_counts_missing_as_incorrect(self):
        from news_pipeline.evaluate import evaluate
        labels={"a":{"emotion":"joy","sentiment":"positive"},"b":{"emotion":"none","sentiment":"neutral"}}
        run={"mode":"live","reports":[{"article":{"id":"a"},"classification":labels["a"],"traces":[]}]}
        result=evaluate(run,labels)
        self.assertEqual(result["emotion_accuracy"],.5)
        self.assertEqual(result["missing"],1)
    def test_invalid_json_retries(self):
        provider=AlteredProvider("classify",lambda _: "not json",True)
        result=run_article(self.articles[0],provider)
        self.assertEqual(result.traces[0].attempts,2)
    def test_unsupported_evidence_stops_generation(self):
        def corrupt(s):
            obj=json.loads(s); obj["claims"][0]["evidence"]="invented evidence"
            return json.dumps(obj)
        provider=AlteredProvider("analyze",corrupt)
        with self.assertRaisesRegex(StageError,"analyze: invalid output"):
            run_article(self.articles[0],provider)
        self.assertNotIn("generate",provider.calls)
    def test_bad_reference(self):
        def corrupt(s):
            obj=json.loads(s); obj["variants"][0]["claim_ids"]=[999]
            return json.dumps(obj)
        with self.assertRaisesRegex(StageError,"generate: invalid output"):
            run_article(self.articles[0],AlteredProvider("generate",corrupt))
    def test_duplicate_style(self):
        def corrupt(s):
            obj=json.loads(s); obj["variants"][0]["style"]=obj["variants"][1]["style"]
            return json.dumps(obj)
        with self.assertRaises(StageError):
            run_article(self.articles[0],AlteredProvider("generate",corrupt))
    def test_provider_failure(self):
        class Failing:
            model="test"
            def complete(self,*args): raise RuntimeError("private details")
        with self.assertRaisesRegex(StageError,"provider failed"):
            run_article(self.articles[0],Failing())
    def test_strip_markup(self):
        self.assertEqual(plain_text("<p>A &amp; B</p><b>news</b>"),"A & B news")
    def test_claude_adapter_with_mock_client(self):
        calls=[]
        def create(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(stop_reason="end_turn",
                content=[SimpleNamespace(type="text",text='{"ok":true}')],
                usage=SimpleNamespace(input_tokens=11,output_tokens=5))
        client=SimpleNamespace(messages=SimpleNamespace(create=create))
        provider=ClaudeProvider("test-model",client=client)
        reply=provider.complete("classify","test system",{"article":{"id":"x"}})
        self.assertEqual(reply.output_tokens,5)
        self.assertEqual(json.loads(reply.text),{"ok":True})
        self.assertEqual(calls[0]["model"],"test-model")
    def test_truncation_detected(self):
        client=SimpleNamespace(messages=SimpleNamespace(create=lambda **_:SimpleNamespace(stop_reason="max_tokens")))
        provider=ClaudeProvider("test-model",client=client)
        with self.assertRaisesRegex(RuntimeError,"truncated"):
            provider.complete("classify","test system",{})

if __name__=="__main__":
    unittest.main()
