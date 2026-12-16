
from datetime import UTC, datetime
import logging

import pytest

from src.loaders.operation_stats import IngestionStats


@pytest.fixture
def stats():
    logger = logging.getLogger("test_operation_stats")
    logger.addHandler(logging.NullHandler())

    return IngestionStats(
        source="test",
        logger=logger,
    )


def test_initial_stats_values(stats):
    assert stats.started_at is None
    assert stats.api_requests_attempted == 0
    assert stats.api_requests_successful == 0
    assert stats.api_requests_failed == 0
    assert stats.announcements_received == 0
    assert stats.records_received == 0
    assert stats.files_downloaded == 0
    assert stats.file_download_attempts == 0
    assert stats.file_download_failures == 0
    assert stats.api_errors == 0
    assert stats.download_errors == 0
    assert stats.processing_errors == 0
    assert stats.storage_errors == 0


def test_start_sets_timestamp_and_counter(stats):
    stats.start(symbol="فولاد")

    assert isinstance(stats.started_at, datetime)
    assert stats.started_at.tzinfo == UTC
    assert stats._start_counter is not None


def test_finish_returns_summary(stats):
    stats.start(symbol="فولاد")

    stats.api_requests_attempted = 3
    stats.api_requests_successful = 2
    stats.api_requests_failed = 1
    stats.announcements_received = 10
    stats.files_downloaded = 7

    summary = stats.finish(
        status="COMPLETED_WITH_ERRORS",
        symbol="فولاد",
    )

    assert summary["source"] == "test"
    assert summary["status"] == "COMPLETED_WITH_ERRORS"
    assert summary["api_requests_attempted"] == 3
    assert summary["api_requests_successful"] == 2
    assert summary["api_requests_failed"] == 1
    assert summary["announcements_received"] == 10
    assert summary["files_downloaded"] == 7
    assert summary["duration_seconds"] >= 0


def test_finish_without_start_does_not_fail(stats):
    summary = stats.finish(status="FAILED")

    assert summary["status"] == "FAILED"
    assert summary["duration_seconds"] == 0


def test_counters_can_be_updated_independently(stats):
    stats.api_requests_attempted += 2
    stats.api_requests_successful += 1
    stats.api_requests_failed += 1
    stats.announcements_received += 15
    stats.records_received += 20
    stats.file_download_attempts += 5
    stats.files_downloaded += 4
    stats.file_download_failures += 1
    stats.api_errors += 1
    stats.download_errors += 1
    stats.processing_errors += 2
    stats.storage_errors += 1

    assert stats.api_requests_attempted == 2
    assert stats.api_requests_successful == 1
    assert stats.api_requests_failed == 1
    assert stats.announcements_received == 15
    assert stats.records_received == 20
    assert stats.file_download_attempts == 5
    assert stats.files_downloaded == 4
    assert stats.file_download_failures == 1
    assert stats.api_errors == 1
    assert stats.download_errors == 1
    assert stats.processing_errors == 2
    assert stats.storage_errors == 1
