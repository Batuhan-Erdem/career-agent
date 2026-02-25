import json
from typing import Any, Dict, List, Optional
from openai import OpenAI
from pypdf import PdfReader

from .prompts import CAREER_AGENT_SYSTEM
from .unknown_detector import detect_unknown_or_risky
from .evaluator_agent import EvaluatorAgent
from app.tools.notify import push
from app.tools.logger import log_event

def _read_profile(pdf_path: str) -> str:
    try:
        reader = PdfReader(pdf_path)
        out = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                out.append(t)
        return "\n".join(out)
    except Exception:
        return ""

def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""

class CareerAgentSystem:
    def __init__(
        self,
        name: str,
        data_dir: str = "app/data",
        model: str = "gpt-4o-mini",
        eval_threshold: float = 7.5,
        max_revisions: int = 2,
    ):
        self.client = OpenAI()
        self.name = name
        self.model = model
        self.eval_threshold = eval_threshold
        self.max_revisions = max_revisions

        self.summary = _read_text(f"{data_dir}/summary.txt")
        self.profile = _read_profile(f"{data_dir}/linkedin.pdf")

        self.evaluator = EvaluatorAgent(self.client, model=self.model)

    # ---- Tools (for assignment completeness) ----
    def record_user_details(self, email: str, name: str = "Name not provided", notes: str = "not provided") -> Dict[str, str]:
        push(f"[CareerAgent] New contact: {name} | {email} | notes: {notes}")
        log_event("record_user_details", {"email": email, "name": name, "notes": notes})
        return {"recorded": "ok"}

    def record_unknown_question(self, question: str, reason: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        push(f"[CareerAgent] Unknown/Risky question: {question}")
        log_event("unknown_question", {"question": question, "reason": reason or {}})
        return {"recorded": "ok"}

    def _system_prompt(self) -> str:
        return CAREER_AGENT_SYSTEM.format(
            name=self.name,
            summary=self.summary or "(No summary provided yet.)",
            profile=self.profile or "(No profile PDF content available.)",
        )

    def draft_response(self, employer_message: str, history: Optional[List[Dict[str, str]]] = None) -> str:
        history = history or []
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self._system_prompt()},
                *history,
                {"role": "user", "content": employer_message},
            ],
        )
        return resp.choices[0].message.content or ""

    def run(self, employer_message: str, sender: str = "unknown", history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        push(f"[CareerAgent] New employer message from {sender}")
        log_event("incoming_message", {"sender": sender, "message": employer_message})

        # 1) Unknown/risky pre-check
        unknown, reasons = detect_unknown_or_risky(employer_message)
        if unknown:
            self.record_unknown_question(employer_message, reasons)
            safe_reply = (
                "Thanks for reaching out. I want to make sure I respond accurately.\n\n"
                "Could you please clarify a couple of points:\n"
                "- What is the role title and level?\n"
                "- What are the key responsibilities and tech stack?\n"
                "- What is the expected timeline for interviews and start date?\n\n"
                "Once I have these details, I can provide a precise response."
            )
            push("[CareerAgent] Human intervention requested (unknown/risky).")
            log_event("final_response", {
                "sender": sender,
                "final_response": safe_reply,
                "score": None,
                "needs_human": True,
                "reasons": reasons,
            })
            return {
                "final_response": safe_reply,
                "score": None,
                "feedback": "Flagged as unknown/risky; requested clarification/human input.",
                "needs_human": True,
                "reasons": reasons,
                "revisions": 0,
            }

        # 2) Draft
        draft = self.draft_response(employer_message, history=history)

        # 3) Evaluate + revise loop
        revisions = 0
        evaluation_log = []
        while True:
            eval_data = self.evaluator.evaluate(
                employer_message=employer_message,
                drafted_response=draft,
                context_summary=self.summary,
            )
            evaluation_log.append(eval_data)

            score = float(eval_data.get("score", 0))
            needs_revision = bool(eval_data.get("needs_revision", False))
            unknown_or_risky = bool(eval_data.get("unknown_or_risky", False))

            log_event("evaluation", {
                "sender": sender,
                "score": score,
                "needs_revision": needs_revision,
                "unknown_or_risky": unknown_or_risky,
                "feedback": eval_data.get("feedback", ""),
            })

            if unknown_or_risky:
                # Escalate to human
                self.record_unknown_question(employer_message, {"evaluator_flagged": True, "feedback": eval_data.get("feedback", "")})
                safe_reply = (
                    "Thanks for your message. I want to confirm a few details to respond accurately.\n\n"
                    "Could you clarify:\n"
                    "- The exact role scope and expectations\n"
                    "- The interview process and timeline\n"
                    "- Any constraints (location, start date, employment type)\n\n"
                    "Once confirmed, I’ll reply promptly."
                )
                push("[CareerAgent] Evaluator flagged unknown/risky → human intervention.")
                log_event("final_response", {
                    "sender": sender,
                    "final_response": safe_reply,
                    "score": score,
                    "needs_human": True,
                    "reasons": {"evaluator_flagged": True},
                    "evaluation": eval_data,
                })
                return {
                    "final_response": safe_reply,
                    "score": score,
                    "feedback": eval_data.get("feedback", ""),
                    "needs_human": True,
                    "reasons": {"evaluator_flagged": True},
                    "revisions": revisions,
                    "evaluation": eval_data,
                }

            # Pass condition
            if score >= self.eval_threshold and not needs_revision:
                push("[CareerAgent] Response approved & sent.")
                log_event("final_response", {
                    "sender": sender,
                    "final_response": draft,
                    "score": score,
                    "needs_human": False,
                    "revisions": revisions,
                    "evaluation": eval_data,
                })
                return {
                    "final_response": draft,
                    "score": score,
                    "feedback": eval_data.get("feedback", ""),
                    "needs_human": False,
                    "reasons": {},
                    "revisions": revisions,
                    "evaluation": eval_data,
                    "evaluation_log": evaluation_log,
                }

            # Revise if allowed
            if revisions >= self.max_revisions:
                push("[CareerAgent] Max revisions reached. Sending best attempt.")
                log_event("final_response", {
                    "sender": sender,
                    "final_response": draft,
                    "score": score,
                    "needs_human": False,
                    "revisions": revisions,
                    "evaluation": eval_data,
                    "note": "max_revisions_reached",
                })
                return {
                    "final_response": draft,
                    "score": score,
                    "feedback": eval_data.get("feedback", ""),
                    "needs_human": False,
                    "reasons": {"max_revisions_reached": True},
                    "revisions": revisions,
                    "evaluation": eval_data,
                    "evaluation_log": evaluation_log,
                }

            suggested = (eval_data.get("suggested_rewrite") or "").strip()
            if suggested:
                draft = suggested
            else:
                # If no rewrite provided, ask model to rewrite based on feedback
                feedback = eval_data.get("feedback", "")
                rewrite_prompt = (
                    "Rewrite the response to better satisfy the following evaluator feedback, "
                    "while staying professional, concise, and not making unsupported claims.\n\n"
                    f"Evaluator feedback: {feedback}\n\n"
                    "Return only the improved response text."
                )
                draft = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self._system_prompt()},
                        {"role": "user", "content": employer_message},
                        {"role": "assistant", "content": draft},
                        {"role": "user", "content": rewrite_prompt},
                    ],
                ).choices[0].message.content or draft

            revisions += 1