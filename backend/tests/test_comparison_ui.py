from app.domain.generative_ui.comparison import (
    build_product_comparison_ui,
    extract_comparison_subjects,
)


def test_extract_comparison_subjects_supports_vs():
    subjects = extract_comparison_subjects("sony wh-1000xm6 vs bose qc ultra")
    assert subjects == ["sony wh-1000xm6", "bose qc ultra"]


def test_extract_comparison_subjects_supports_compare_and():
    subjects = extract_comparison_subjects("Compare sony wh-1000xm6 and bose qc ultra")
    assert subjects == ["sony wh-1000xm6", "bose qc ultra"]


def test_build_product_comparison_ui_returns_none_for_non_compare_queries():
    payload = build_product_comparison_ui(
        "best headphones for travel",
        "Here are several top headphones for travel.",
        [],
    )
    assert payload is None


def test_build_product_comparison_ui_returns_payload_for_compare_queries():
    payload = build_product_comparison_ui(
        "sony wh-1000xm6 vs bose qc ultra",
        "Sony WH-1000XM6 has longer battery life. Bose QC Ultra feels lighter.",
        [],
    )
    assert payload is not None
    assert payload["title"] == "Product comparison"
    assert [item["name"] for item in payload["items"]] == [
        "sony wh-1000xm6",
        "bose qc ultra",
    ]
