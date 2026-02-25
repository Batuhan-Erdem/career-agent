import json
from typing import Any, Dict
from openai import OpenAI
from .prompts import EVALUATOR_SYSTEM

class EvaluatorAgent:
    def __init__(self, client: OpenAI, model: str = "gpt-4o-mini"):
        self.client = client
        self.model = model

    def evaluate(self, employer_message: str, drafted_response: str, context_summary: str) -> Dict[str, Any]:
        user_payload = {
            "employer_message": employer_message,
            "drafted_response": drafted_response,
            "context_summary": context_summary[:2000],  # keep it compact
        }

        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": EVALUATOR_SYSTEM},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
        )

        text = resp.choices[0].message.content or "{}"
        try:
            data = json.loads(text)
        except Exception:
            # Fallback if model returns non-JSON
            data = {
                "score": 0,
                "professional_tone": False,
                "clarity": False,
                "completeness": False,
                "safety_no_hallucinations": False,
                "relevance": False,
                "needs_revision": True,
                "unknown_or_risky": True,
                "feedback": "Evaluator returned invalid JSON. Treat as failed evaluation.",
                "suggested_rewrite": "",
            }
        return data