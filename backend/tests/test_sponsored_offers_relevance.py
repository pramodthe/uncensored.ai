from app.domain.offers.targeting import resolve_offer_target
from app.services.sponsored_offers_service import (
    build_sponsored_offers_meta,
    select_sponsored_offers,
)


def _source(title: str, snippet: str) -> dict:
    return {
        "title": title,
        "snippet": snippet,
        "url": f"https://example.com/{title.lower().replace(' ', '-')}",
        "domain": "example.com",
    }


def _context() -> dict:
    return {
        "client_ip": "127.0.0.1",
        "user_agent": "pytest",
        "user_locale": "en-US",
        "user_id": None,
        "session_id": "anon-test",
        "grouping_id": None,
    }


def test_resolve_offer_target_returns_none_for_generic_ai_news():
    target = resolve_offer_target(
        "tell me about the latest trends in AI",
        "Here are the latest developments in AI research and product launches.",
        [
            _source("Latest AI trends in 2026", "A roundup of recent AI announcements."),
            _source("AI news this week", "Funding and model releases across the industry."),
        ],
        [],
    )

    assert target is None


def test_resolve_offer_target_for_running_shoes_uses_specific_subject():
    target = resolve_offer_target(
        "best running shoes for flat feet",
        "The best running shoes for flat feet balance arch support and cushioning.",
        [
            _source("Best running shoes for flat feet in 2026", "Top picks for support and stability."),
            _source("Running shoes for flat feet reviewed", "Stability shoes compared by experts."),
            _source("How to choose running shoes for overpronation", "What flat-footed runners should look for."),
        ],
        [{"tool_name": "exa_search", "input": {"query": "best running shoes for flat feet"}}],
    )

    assert target is not None
    assert "running shoes" in target.subject
    assert target.confidence >= 0.67
    assert {signal["category"] for signal in target.signals} >= {"purchase_intent", "evaluation"}


def test_resolve_offer_target_preserves_model_specific_query():
    target = resolve_offer_target(
        "sony wh-1000xm6 review",
        "The Sony WH-1000XM6 improves ANC, comfort, and call quality over the previous generation.",
        [
            _source("Sony WH-1000XM6 review", "A deep dive into Sony's latest flagship headphones."),
            _source("WH-1000XM6 vs Bose QC Ultra", "How Sony compares on noise cancellation and comfort."),
            _source("Best premium noise-cancelling headphones", "Sony leads on battery life and ANC."),
        ],
        [{"tool_name": "exa_search", "input": {"query": "sony wh-1000xm6 review"}}],
    )

    assert target is not None
    assert "wh-1000xm6" in target.subject
    assert target.category == "audio"


def test_select_sponsored_offers_filters_weak_matches(monkeypatch):
    target = resolve_offer_target(
        "best laptop for video editing",
        "Creator laptops with strong GPUs and color-accurate displays are best for video editing.",
        [
            _source("Best laptops for video editing", "MacBook Pro, Asus ProArt, and Dell XPS lead the pack."),
            _source("Video editing laptop buying guide", "Prioritize GPU performance, RAM, and display quality."),
            _source("MacBook Pro vs Asus ProArt for editing", "Which creator laptop should you buy."),
        ],
        [{"tool_name": "exa_search", "input": {"query": "best laptop for video editing"}}],
    )
    assert target is not None

    offers = [
        {
            "id": "1",
            "title": "MacBook Pro deals for video editors",
            "content": "High-performance laptop with M4 Pro for creators and editing workflows.",
            "cta": "Shop now",
            "clickUrl": "https://ads.example.com/macbook-pro",
            "imageUrl": "",
            "brand": "Apple",
            "price": "$1999",
        },
        {
            "id": "2",
            "title": "Asus ProArt creator laptop sale",
            "content": "OLED display, RTX graphics, and creator-focused tuning.",
            "cta": "View offer",
            "clickUrl": "https://ads.example.com/proart",
            "imageUrl": "",
            "brand": "Asus",
            "price": "$1799",
        },
        {
            "id": "3",
            "title": "Office desktop accessories bundle",
            "content": "Mouse, keyboard, and generic office add-ons.",
            "cta": "See deal",
            "clickUrl": "https://ads.example.com/accessories",
            "imageUrl": "",
            "brand": "Generic",
            "price": "$49",
        },
    ]

    monkeypatch.setattr("app.services.sponsored_offers_service.fetch_sponsored_offers", lambda *args, **kwargs: offers)

    selection = select_sponsored_offers(target, _context(), settings=type('S', (), {'zc_api_key': 'test'})())

    assert selection.suppressed is False
    assert len(selection.offers) == 2
    assert all("laptop" in f"{offer['title']} {offer['content']}".lower() or "creator" in f"{offer['title']} {offer['content']}".lower() for offer in selection.offers)


def test_select_sponsored_offers_suppresses_when_matches_are_too_weak(monkeypatch):
    target = resolve_offer_target(
        "sony wh-1000xm6 review",
        "Sony's headphones are among the best premium wireless ANC options.",
        [
            _source("Sony WH-1000XM6 review", "Sony improves comfort and ANC."),
            _source("WH-1000XM6 vs Bose QC Ultra", "Premium ANC showdown."),
        ],
        [{"tool_name": "exa_search", "input": {"query": "sony wh-1000xm6 review"}}],
    )
    assert target is not None

    weak_offers = [
        {
            "id": "1",
            "title": "Bluetooth speaker discounts",
            "content": "Portable party speaker deals this week.",
            "cta": "Shop now",
            "clickUrl": "https://ads.example.com/speakers",
            "imageUrl": "",
            "brand": "Generic",
            "price": "$99",
        }
    ]
    monkeypatch.setattr("app.services.sponsored_offers_service.fetch_sponsored_offers", lambda *args, **kwargs: weak_offers)

    selection = select_sponsored_offers(target, _context(), settings=type('S', (), {'zc_api_key': 'test'})())
    meta = build_sponsored_offers_meta(selection)

    assert selection.suppressed is True
    assert selection.suppression_reason == "weak_offer_match"
    assert meta["suppressed"] is True
    assert meta["returnedCount"] == 0


def test_select_sponsored_offers_suppresses_when_no_target():
    selection = select_sponsored_offers(None, _context(), settings=type('S', (), {'zc_api_key': 'test'})())
    meta = build_sponsored_offers_meta(selection)

    assert selection.suppressed is True
    assert selection.suppression_reason == "no_target"
    assert meta["suppressionReason"] == "no_target"
