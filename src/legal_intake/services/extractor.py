import re
from datetime import datetime

from legal_intake.schemas import ExtractionResult
from legal_intake.services.ai_client import call_claude

# Regex patterns for fallback extraction
_DATE_PATTERN = re.compile(
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b"
    r"|\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\s+\d{1,2},?\s+\d{4})\b",
    re.IGNORECASE,
)

_DOLLAR_PATTERN = re.compile(
    r"\$[\d,]+(?:\.\d{2})?(?:\s*(?:million|mil|M|billion|B|thousand|K))?"
)

_EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

# Simple company name heuristic: capitalized multi-word phrases near business terms
_COMPANY_INDICATORS = re.compile(
    r"(?:with|from|for|at|by|between|and)\s+([A-Z][A-Za-z&.]+(?:\s+[A-Z][A-Za-z&.]+)*(?:\s+(?:Inc|LLC|Ltd|Corp|Co|GmbH|AG|LP|LLP|PLC|SA)\.?)?)",
)


async def extract_details(
    title: str, description: str, request_type: str
) -> ExtractionResult:
    """Extract key structured details from a legal request."""
    result = await _extract_ai(title, description, request_type)
    if result is not None:
        return result

    return _extract_keywords(title, description)


async def _extract_ai(
    title: str, description: str, request_type: str
) -> ExtractionResult | None:
    system_prompt = (
        "You are a legal detail extractor. Extract key structured details from "
        "the incoming legal request. Return only the fields that are present. "
        "Respond with JSON only."
    )
    user_prompt = (
        f"Request type: {request_type}\n"
        f"Title: {title}\n"
        f"Description: {description}\n\n"
        "Extract any of these fields if present:\n"
        "- counterparty: company or person name\n"
        "- deadline: any mentioned date or deadline\n"
        "- contract_value: dollar amount if mentioned\n"
        "- key_terms: important terms or conditions mentioned\n"
        "- jurisdiction: legal jurisdiction if mentioned\n"
        "- related_agreements: references to other contracts\n"
        "- summary: 1-2 sentence summary of the core ask\n\n"
        "Respond with JSON: {<field>: <value>, ...}. Only include fields that have values."
    )
    data = await call_claude(system_prompt, user_prompt)
    if data and isinstance(data, dict):
        return ExtractionResult(details=data, method="ai")
    return None


def _extract_keywords(title: str, description: str) -> ExtractionResult:
    text = f"{title} {description}"
    details: dict = {}

    # Extract dates
    dates = _DATE_PATTERN.findall(text)
    found_dates = [d[0] or d[1] for d in dates if d[0] or d[1]]
    if found_dates:
        details["deadline"] = found_dates[0] if len(found_dates) == 1 else found_dates

    # Extract dollar amounts
    amounts = _DOLLAR_PATTERN.findall(text)
    if amounts:
        details["contract_value"] = amounts[0] if len(amounts) == 1 else amounts

    # Extract email addresses (potential contacts)
    emails = _EMAIL_PATTERN.findall(text)
    if emails:
        details["contact_emails"] = emails

    # Extract potential company names
    companies = _COMPANY_INDICATORS.findall(text)
    if companies:
        # Deduplicate and filter very short matches
        unique = list(dict.fromkeys(c.strip() for c in companies if len(c.strip()) > 2))
        if unique:
            details["counterparty"] = unique[0] if len(unique) == 1 else unique

    # Generate a basic summary from the title
    details["summary"] = title

    return ExtractionResult(details=details, method="fallback")
