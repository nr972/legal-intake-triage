from legal_intake.services.urgency import _assess_keywords


def test_critical_litigation():
    result = _assess_keywords(
        "Litigation hold needed",
        "We received a demand letter and need a litigation hold immediately",
        "Employment matter",
    )
    assert result.urgency == "critical"
    assert result.method == "fallback"


def test_critical_data_breach():
    result = _assess_keywords(
        "Data breach notification",
        "We have discovered a data breach affecting customer records",
        "Regulatory question",
    )
    assert result.urgency == "critical"


def test_high_urgent():
    result = _assess_keywords(
        "Urgent contract review needed",
        "This is urgent - deadline is tomorrow and we need this ASAP",
        "Contract review",
    )
    assert result.urgency == "high"


def test_high_deadline():
    result = _assess_keywords(
        "Contract review by EOD",
        "Need this reviewed by end of day today",
        "Contract review",
    )
    assert result.urgency == "high"


def test_low_no_rush():
    result = _assess_keywords(
        "General question about licensing",
        "When you get a chance, could you help with a licensing question? No rush.",
        "General legal question",
    )
    assert result.urgency == "low"


def test_medium_default():
    result = _assess_keywords(
        "Review vendor agreement",
        "Please review the attached vendor agreement at your convenience",
        "Contract review",
    )
    assert result.urgency == "medium"
