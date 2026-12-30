from ecoindex.best_practices.context import BestPracticesContext
from ecoindex.best_practices.har_utils import has_valid_cache_headers
from ecoindex.best_practices.models import RuleCategory, RuleDefinition, Thresholds
from ecoindex.best_practices.registry import get_checker
from ecoindex.best_practices.rules import network  # noqa: F401
from ecoindex.models.scraper import DomainMetrics, RequestItem, Requests


def _static_css_item(*, expires: str, response_date: str) -> RequestItem:
    return RequestItem(
        url="https://bugbourian.frama.io/css/main.css",
        domain="bugbourian.frama.io",
        mime_type="text/css",
        status=200,
        size=1000,
        category="css",
        cache_control="max-age=600",
        expires=expires,
        response_date=response_date,
    )


def test_cache_headers_accept_cet_expires_and_gmt_date() -> None:
    item = _static_css_item(
        expires="Wed, 30 Dec 2026 14:35:47 CET",
        response_date="Wed, 30 Dec 2026 13:25:47 GMT",
    )

    assert has_valid_cache_headers(item) is True


def test_cache_headers_detect_expired_cet_date() -> None:
    item = _static_css_item(
        expires="Wed, 30 Dec 2026 14:20:00 CET",
        response_date="Wed, 30 Dec 2026 13:25:47 GMT",
    )

    assert has_valid_cache_headers(item) is False


def test_cache_headers_accept_gmt_expires_and_date() -> None:
    item = _static_css_item(
        expires="Wed, 30 Dec 2026 13:35:47 GMT",
        response_date="Wed, 30 Dec 2026 13:25:47 GMT",
    )

    assert has_valid_cache_headers(item) is True


def test_cache_headers_checker_does_not_crash_on_cet_expires() -> None:
    requests = Requests(
        total_count=1,
        items=[
            _static_css_item(
                expires="Wed, 30 Dec 2026 14:35:47 CET",
                response_date="Wed, 30 Dec 2026 13:25:47 GMT",
            )
        ],
        domain_aggregation={
            "bugbourian.frama.io": DomainMetrics(total_count=1, total_size=1000)
        },
    )
    outcome = get_checker("cache_headers")(
        BestPracticesContext(requests=requests),
        RuleDefinition(
            id="cache_headers",
            checker="cache_headers",
            category=RuleCategory.network,
            title="cache_headers",
            thresholds=Thresholds(),
        ),
    )

    assert outcome.value == 0
