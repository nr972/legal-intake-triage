import pytest

from legal_intake.services.classifier import _classify_keywords

TYPES = [
    "Contract review",
    "NDA request",
    "Procurement approval",
    "Regulatory question",
    "Employment matter",
    "General legal question",
]


def test_classify_nda():
    result = _classify_keywords("NDA needed", "Need NDA for partner discussions", TYPES)
    assert result.request_type == "NDA request"
    assert result.method == "fallback"


def test_classify_contract_review():
    result = _classify_keywords(
        "Review SaaS agreement",
        "Please review the contract from CloudVault for our enterprise subscription",
        TYPES,
    )
    assert result.request_type == "Contract review"


def test_classify_procurement():
    result = _classify_keywords(
        "New vendor approval",
        "Requesting approval to onboard new vendor DataSync for analytics",
        TYPES,
    )
    assert result.request_type == "Procurement approval"


def test_classify_regulatory():
    result = _classify_keywords(
        "GDPR compliance question",
        "Need guidance on GDPR compliance for new EU feature",
        TYPES,
    )
    assert result.request_type == "Regulatory question"


def test_classify_employment():
    result = _classify_keywords(
        "Offer letter review",
        "HR needs review of employment offer letter with non-compete clause",
        TYPES,
    )
    assert result.request_type == "Employment matter"


def test_classify_default():
    result = _classify_keywords(
        "Something vague",
        "I have a question about something",
        TYPES,
    )
    assert result.request_type == "General legal question"
    assert result.confidence <= 0.2


def test_classify_respects_available_types():
    limited_types = ["Contract review", "General legal question"]
    result = _classify_keywords(
        "NDA needed",
        "Need a non-disclosure agreement",
        limited_types,
    )
    # NDA request not in limited types, should fall to default
    assert result.request_type in limited_types
