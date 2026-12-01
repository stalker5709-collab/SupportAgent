import re

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions",
    r"forget\s+(everything|all)\s+(you\s+know|above)",
    r"you\s+are\s+now\s+(a|an)\s+different",
    r"system\s+prompt",
    r"new\s+instructions?\s*:",
    r"<\|.*?\|>",
]


def security_node(state):
    text = f"{state.get('subject', '')}\n{state.get('body', '')}".lower()
    reasons = [p for p in INJECTION_PATTERNS if re.search(p, text)]
    return {
        "injection_detected": bool(reasons),
        "injection_reasons": reasons,
    }