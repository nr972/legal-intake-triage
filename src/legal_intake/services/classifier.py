import re

from legal_intake.schemas import ClassificationResult
from legal_intake.services.ai_client import call_claude

# Keyword patterns for fallback classification
_KEYWORD_PATTERNS: dict[str, list[str]] = {
    "NDA request": [
        r"\bnda\b",
        r"non[\s-]?disclosure",
        r"confidentiality\s+agreement",
    ],
    "Contract review": [
        r"\bcontract\s+review\b",
        r"\breview\s+(the\s+)?contract\b",
        r"\bagreement\s+review\b",
        r"\bredline\b",
        r"\bamendment\b",
        r"\brenewal\b",
        r"\bmaster\s+service\b",
        r"\bmsa\b",
        r"\bsow\b",
        r"\bstatement\s+of\s+work\b",
    ],
    "Procurement approval": [
        r"\bprocurement\b",
        r"\bvendor\b",
        r"\bsupplier\b",
        r"\bpurchase\s+order\b",
        r"\brfp\b",
        r"\brequest\s+for\s+proposal\b",
        r"\bnew\s+vendor\b",
    ],
    "Regulatory question": [
        r"\bregulat",
        r"\bcompliance\b",
        r"\bgdpr\b",
        r"\bccpa\b",
        r"\bhipaa\b",
        r"\bsox\b",
        r"\baudit\b",
        r"\blicens",
        r"\bpermit\b",
    ],
    "Employment matter": [
        r"\bemploy",
        r"\btermination\b",
        r"\bhiring\b",
        r"\boffer\s+letter\b",
        r"\bseverance\b",
        r"\bnon[\s-]?compete\b",
        r"\bhr\b",
        r"\bharassment\b",
        r"\bdiscrimination\b",
        r"\bleave\s+of\s+absence\b",
    ],
}


async def classify_request(
    title: str, description: str, request_type_names: list[str]
) -> ClassificationResult:
    """Classify a legal request into one of the configured request types."""
    # Try AI classification first
    result = await _classify_ai(title, description, request_type_names)
    if result is not None:
        return result

    # Fallback to keyword matching
    return _classify_keywords(title, description, request_type_names)


async def _classify_ai(
    title: str, description: str, request_type_names: list[str]
) -> ClassificationResult | None:
    types_list = "\n".join(f"- {t}" for t in request_type_names)
    system_prompt = (
        "You are a legal intake classifier. Classify the incoming legal request "
        "into exactly one of the provided request types. Respond with JSON only."
    )
    user_prompt = (
        f"Request types:\n{types_list}\n\n"
        f"Title: {title}\n"
        f"Description: {description}\n\n"
        'Respond with JSON: {{"request_type": "<exact type name>", "confidence": <0.0-1.0>}}'
    )
    data = await call_claude(system_prompt, user_prompt)
    if data and "request_type" in data:
        rt = data["request_type"]
        # Validate the returned type is in our list
        if rt in request_type_names:
            return ClassificationResult(
                request_type=rt,
                confidence=min(max(float(data.get("confidence", 0.8)), 0.0), 1.0),
                method="ai",
            )
    return None


def _classify_keywords(
    title: str, description: str, request_type_names: list[str]
) -> ClassificationResult:
    text = f"{title} {description}".lower()
    best_match: str | None = None
    best_score = 0

    for type_name, patterns in _KEYWORD_PATTERNS.items():
        if type_name not in request_type_names:
            continue
        score = sum(1 for p in patterns if re.search(p, text, re.IGNORECASE))
        if score > best_score:
            best_score = score
            best_match = type_name

    if best_match:
        confidence = min(best_score * 0.2, 0.9)
        return ClassificationResult(
            request_type=best_match, confidence=confidence, method="fallback"
        )

    # Default to "General legal question" if available, otherwise first type
    default = "General legal question"
    if default not in request_type_names and request_type_names:
        default = request_type_names[0]
    return ClassificationResult(
        request_type=default, confidence=0.1, method="fallback"
    )
