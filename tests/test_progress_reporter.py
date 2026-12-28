
from io import StringIO
from types import SimpleNamespace

from src.loaders.progress_reporter import ProgressReporter


def make_stats():
    return SimpleNamespace(
        api_requests_successful=0,
        api_requests_failed=0,
        announcements_received=0,
        files_downloaded=0,
        file_download_attempts=0,
        file_download_failures=0,
    )


def test_progress_reporter_displays_initial_progress():

    output = StringIO()
    stats = make_stats()

    reporter = ProgressReporter(stream=output)

    reporter.start(
        symbol="وسپه",
        document_types=["financial_statements"],
        stats=stats,
    )

    reporter.start_document_type(
        "financial_statements"
    )

    result = output.getvalue()

    assert "وسپه" in result
    assert "financial_statements" in result
    assert "0 successful" in result
    assert "0 failed" in result


def test_progress_reporter_updates_counters():

    output = StringIO()
    stats = make_stats()

    reporter = ProgressReporter(stream=output)

    reporter.start(
        symbol="وسپه",
        document_types=["financial_statements"],
        stats=stats,
    )

    reporter.start_document_type(
        "financial_statements"
    )

    stats.api_requests_successful = 3
    stats.api_requests_failed = 1
    stats.announcements_received = 5
    stats.files_downloaded = 8
    stats.file_download_attempts = 9
    stats.file_download_failures = 1

    reporter.refresh()

    result = output.getvalue()

    assert "3 successful" in result
    assert "1 failed" in result
    assert "Announcements: 5" in result
    assert "Downloads: 8" in result
    assert "Attempts: 9" in result
    assert "Failed Downloads: 1" in result


def test_progress_reporter_resets_counters_per_document_type():

    output = StringIO()
    stats = make_stats()

    reporter = ProgressReporter(stream=output)

    reporter.start(
        symbol="وسپه",
        document_types=[
            "financial_statements",
            "monthly_reports",
        ],
        stats=stats,
    )

    reporter.start_document_type(
        "financial_statements"
    )

    stats.api_requests_successful = 3
    stats.announcements_received = 10

    reporter.finish_document_type()

    reporter.start_document_type(
        "monthly_reports"
    )

    reporter.refresh()

    result = output.getvalue()

    assert "monthly_reports" in result

    # The second stage must start from zero.
    assert "0 successful" in result
    assert "Announcements: 0" in result
