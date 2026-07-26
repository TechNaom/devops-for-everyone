from classifier import classify, load_model, score


def test_load_model_has_expected_keys():
    model = load_model()
    assert "urgent_keywords" in model
    assert "threshold" in model


def test_score_sums_matching_keyword_weights():
    model = load_model()
    text = "The system is completely down and this is urgent"
    assert score(text, model) == model["urgent_keywords"]["down"] + \
        model["urgent_keywords"]["urgent"]


def test_score_ignores_non_matching_text():
    model = load_model()
    assert score("Hello, just checking in", model) == 0


def test_classify_urgent_message():
    assert classify("Production is down, need help immediately") == "urgent"


def test_classify_calm_message():
    assert classify("What are your business hours?") == "not_urgent"


def test_classify_is_case_insensitive():
    assert classify("URGENT: everything is DOWN") == "urgent"
