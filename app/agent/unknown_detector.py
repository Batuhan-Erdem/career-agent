import re
from typing import Dict, Tuple

RISK_KEYWORDS = [
    "salary", "compensation", "offer", "contract", "legal", "lawsuit",
    "nda", "non-compete", "equity", "stock", "termination", "severance",
    "visa", "work permit", "immigration", "tax"
]

DEEP_TECH_KEYWORDS = [
    "kernel exploit", "reverse engineer", "rce", "heap spray", "rop chain",
    "advanced cryptography proof", "formal verification"
]

def detect_unknown_or_risky(employer_message: str) -> Tuple[bool, Dict]:
    msg = employer_message.lower()

    risk_hit = any(k in msg for k in RISK_KEYWORDS)
    deep_tech_hit = any(k in msg for k in DEEP_TECH_KEYWORDS)

    # Ambiguity heuristic: too many question marks or missing basics
    too_ambiguous = msg.count("?") >= 3

    # Very short messages like "details?" can be ambiguous
    very_short = len(re.findall(r"\w+", msg)) < 4

    unknown = risk_hit or deep_tech_hit or too_ambiguous or very_short
    reasons = {
        "risk_keyword": risk_hit,
        "deep_tech_keyword": deep_tech_hit,
        "too_ambiguous": too_ambiguous,
        "very_short": very_short,
    }
    return unknown, reasons