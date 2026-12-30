from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from ecoindex.exceptions.scraper import EcoindexScraperContentTypeException
from ecoindex.worker.tasks import async_ecoindex_task


async def _session_generator():
    yield MagicMock()


def _patch_task_dependencies(monkeypatch, scraper: MagicMock) -> None:
    monkeypatch.setattr(
        "ecoindex.worker.tasks.get_session",
        lambda: _session_generator(),
    )
    monkeypatch.setattr(
        "ecoindex.worker.tasks.check_quota",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "ecoindex.worker.tasks.EcoindexScraper",
        MagicMock(return_value=scraper),
    )
    monkeypatch.setattr(
        "ecoindex.worker.tasks.capture_task_failure",
        MagicMock(),
    )


@pytest.mark.asyncio
async def test_content_type_error_keeps_mimetype(monkeypatch) -> None:
    scraper = MagicMock()
    scraper.get_page_analysis = AsyncMock(
        side_effect=EcoindexScraperContentTypeException(
            url="https://example.com/audio.mp3",
            mimetype="audio/mpeg",
            message=("This resource is not a standard page with mimeType 'text/html'"),
        )
    )
    _patch_task_dependencies(monkeypatch, scraper)

    result = await async_ecoindex_task(
        task_id=uuid4(),
        url="https://example.com/audio.mp3",
        width=1920,
        height=1080,
        custom_headers={},
    )

    assert result.status == "FAILURE"
    assert result.error is not None
    assert result.error.exception == "EcoindexContentTypeError"
    assert result.error.status_code == 520
    assert result.error.detail == {"mimetype": "audio/mpeg"}
    assert "text/html" in result.error.message


@pytest.mark.asyncio
async def test_unexpected_type_error_is_not_reported_as_content_type(
    monkeypatch,
) -> None:
    scraper = MagicMock()
    scraper.get_page_analysis = AsyncMock(
        side_effect=TypeError("can't compare offset-naive and offset-aware datetimes")
    )
    _patch_task_dependencies(monkeypatch, scraper)

    result = await async_ecoindex_task(
        task_id=uuid4(),
        url="https://bugbourian.frama.io/",
        width=1920,
        height=1080,
        custom_headers={},
    )

    assert result.status == "FAILURE"
    assert result.error is not None
    assert result.error.exception == "TypeError"
    assert result.error.status_code == 500
    assert result.error.message == (
        "can't compare offset-naive and offset-aware datetimes"
    )
    assert result.error.detail != {"mimetype": None}
