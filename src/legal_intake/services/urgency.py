import re

from legal_intake.schemas import UrgencyResult
from legal_intake.services.ai_client import call_claude

# Keyword patterns for fallback urgency assessment
_CRITICAL_PATTERNS = [
    r"\blitigation\b",
    r"\blegal\s+hold\b",
    r"\bsubpoena\b",
    r"\bcourt\s+order\b",
    r"\bregulatory\s+investigation\b",
    r"\bbreach\s+notification\b",
    r"\bdata\s+breach\b",
]

_HIGH_PATTERNS = [
    r"\burgent\b",
    r"\basap\b",
    r"\bimmediately\b",
    r"\bdeadline\b",
    r"\btime[\s-]?sensitive\b",
    r"\bexpir",
    r"\btomorrow\b",
    r"\btoday\b",
    r"\bthis\s+week\b",
    r"\beod\b",
    r"\bend\s+of\s+day\b",
    r"\bescalat",
]

_LOW_PATTERNS = [
    r"\bno\s+rush\b",
    r"\bwhen\s+you\s+get\s+a\s+chance\b",
    r"\blow\s+priority\b",
    r"\bgeneral\s+question\b",
    r"\bfyi\b",
    r"\binformational\b",
]


async def assess_urgency(
    title: str, description: str, request_type: str
) -> UrgencyResult:
    """Assess the urgency of a legal request."""
    result = await _assess_ai(title, description, request_type)
    if result is not None:
        return result

    return _assess_keywords(title, description, request_type)


async def _assess_ai(
    title: str, description: str, request_type: str
) -> UrgencyResult | None:
    system_prompt = (
        "You are a legal urgency assessor. Evaluate the urgency of the incoming "
        "legal request. Consider deadlines, legal risk, business impact, and "
        "regulatory implications. Respond with JSON only."
    )
    user_prompt = (
        f"Request type: {request_type}\n"
        f"Title: {title}\n"
        f"Description: {description}\n\n"
        'Respond with JSON: {{"urgency": "<low|medium|high|critical>", '
        '"reasoning": "<1-2 sentence explanation>"}}'
    )
    data = await call_claude(system_prompt, user_prompt)
    if data and "urgency" in data:
        urgency = data["urgency"].lower()
        if urgency in ("low", "medium", "high", "critical"):
            return UrgencyResult(
                urgency=urgency,
                reasoning=data.get("reasoning", ""),
                method="ai",
            )
    return None


def _assess_keywords(
    title: str, description: str, request_type: str
) -> UrgencyResult:
    text = f"{title} {description}".lower()

    # Check critical patterns
    critical_hits = sum(
        1 for p in _CRITICAL_PATTERNS if re.search(p, text, re.IGNORECASE)
    )
    if critical_hits > 0:
        return UrgencyResult(
            urgency="critical",
            reasoning="Contains indicators of litigation, legal hold, or regulatory urgency.",
            method="fallback",
        )

    # Check high patterns
    high_hits = sum(
        1 for p in _HIGH_PATTERNS if re.search(p, text, re.IGNORECASE)
    )
    if high_hits >= 2:
        return UrgencyResult(
            urgency="high",
            reasoning="Multiple urgency indicators detected (deadlines, time-sensitive language).",
            method="fallback",
        )
    if high_hits == 1:
        return UrgencyResult(
            urgency="high",
            reasoning="Urgency indicator detected in request.",
            method="fallback",
        )

    # Check low patterns
    low_hits = sum(
        1 for p in _LOW_PATTERNS if re.search(p, text, re.IGNORECASE)
    )
    if low_hits > 0:
        return UrgencyResult(
            urgency="low",
            reasoning="Request indicates no time pressure.",
            method="fallback",
        )

    # Default to medium
    return UrgencyResult(
        urgency="medium",
        reasoning="Standard priority — no specific urgency indicators detected.",
        method="fallback",
    )
