
"""Tests for TSETMC API client, loader, and raw snapshot storage."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from src.loaders.exceptions import SourceAccessError
from src.loaders.tsetmc.client import (
    DEFAULT_CHUNK_SIZE,
    TsetmcClient,
    TsetmcClientConfig,
)
from src.loaders.tsetmc.loader import TsetmcLoader
from src.loaders.tsetmc.models import TsetmcSnapshot
from src.loaders.tsetmc.storage import TsetmcSnapshotStorage


def make_snapshot() -> TsetmcSnapshot:
    return TsetmcSnapshot(
        fetched_at=datetime(
            2026, 12, 15, 10, 30, 0,
            tzinfo=UTC,
        ),
        endpoint="https://example.com/api",
        request_params={},
        records=(
            {
                "l18": "فولاد",
                "id": "123",
                "pl": 25000,
                "pc": 24900,
                "eps": None,
                "custom_field": "preserved",
            },
        ),
    )


def make_client(
    session: Mock,
) -> TsetmcClient:
    return TsetmcClient(
        TsetmcClientConfig(api_key="test-key"),
        session=session,
    )


def make_response(payload: list | dict) -> Mock:
    response = Mock()
    response.status_code = 200
    response.iter_content.return_value = [
        json.dumps(payload).encode("utf-8")
    ]
    return response


def test_client_fetches_all_symbols() -> None:
    session = Mock(spec=requests.Session)
    response = make_response(
        [
            {
                "l18": "فولاد",
                "id": "123",
                "pl": 25000,
                "pc": 24900,
                "eps": None,
            }
        ]
    )
    session.get.return_value = response

    client = make_client(session)

    snapshot = client.fetch_all_symbols()

    assert snapshot.record_count == 1
    assert snapshot.records[0]["l18"] == "فولاد"
    assert snapshot.records[0]["eps"] is None

    _, kwargs = session.get.call_args

    assert kwargs["params"] == {"key": "test-key"}
    assert "type" not in kwargs["params"]
    assert kwargs["timeout"] == (10, 30)
    assert kwargs["stream"] is True

    response.close.assert_called_once()


def test_client_includes_optional_type() -> None:
    session = Mock(spec=requests.Session)
    response = make_response([])
    session.get.return_value = response

    client = make_client(session)

    client.fetch_all_symbols(symbol_type=1)

    _, kwargs = session.get.call_args

    assert kwargs["params"] == {
        "key": "test-key",
        "type": 1,
    }


def test_client_reports_progress_events() -> None:
    session = Mock(spec=requests.Session)

    payload = [
        {
            "l18": "فولاد",
            "id": "123",
        }
    ]

    first_chunk = json.dumps(payload).encode("utf-8")[:10]
    second_chunk = json.dumps(payload).encode("utf-8")[10:]

    response = make_response([])
    response.iter_content.return_value = [
        first_chunk,
        b"",
        second_chunk,
    ]
    session.get.return_value = response

    callback = Mock()
    client = make_client(session)

    snapshot = client.fetch_all_symbols(
        progress_callback=callback,
    )

    assert snapshot.record_count == 1

    events = [
        call.args[0]
        for call in callback.call_args_list
    ]

    assert events == [
        "request_started",
        "response_received",
        "data_chunk_received",
        "data_chunk_received",
        "json_parsed",
    ]

    final_details = callback.call_args_list[-1].args[1]

    assert final_details["record_count"] == 1
    assert final_details["received_bytes"] == (
        len(first_chunk) + len(second_chunk)
    )


def test_client_works_without_progress_callback() -> None:
    session = Mock(spec=requests.Session)
    response = make_response([])
    session.get.return_value = response

    client = make_client(session)

    snapshot = client.fetch_all_symbols()

    assert snapshot.record_count == 0


def test_client_rejects_non_list_response() -> None:
    session = Mock(spec=requests.Session)
    response = make_response({"data": []})
    session.get.return_value = response

    client = make_client(session)

    with pytest.raises(SourceAccessError):
        client.fetch_all_symbols()

    response.close.assert_called_once()


def test_client_rejects_non_dict_records() -> None:
    session = Mock(spec=requests.Session)
    response = make_response(
        [
            {"l18": "فولاد"},
            "invalid-record",
        ]
    )
    session.get.return_value = response

    client = make_client(session)

    with pytest.raises(SourceAccessError):
        client.fetch_all_symbols()

    response.close.assert_called_once()


def test_client_wraps_http_errors() -> None:
    session = Mock(spec=requests.Session)
    session.get.side_effect = requests.Timeout("timeout")

    callback = Mock()
    client = make_client(session)

    with pytest.raises(SourceAccessError):
        client.fetch_all_symbols(
            progress_callback=callback,
        )

    events = [
        call.args[0]
        for call in callback.call_args_list
    ]

    assert events == [
        "request_started",
        "request_failed",
    ]

    failure_details = callback.call_args_list[-1].args[1]

    assert failure_details["error_type"] == "Timeout"


def test_client_wraps_invalid_json() -> None:
    session = Mock(spec=requests.Session)
    response = Mock()
    response.status_code = 200
    response.iter_content.return_value = [b"{invalid json"]
    session.get.return_value = response

    client = make_client(session)

    with pytest.raises(SourceAccessError):
        client.fetch_all_symbols()

    response.close.assert_called_once()


def test_client_uses_expected_chunk_size() -> None:
    session = Mock(spec=requests.Session)
    response = make_response([])
    session.get.return_value = response

    client = make_client(session)

    client.fetch_all_symbols()

    response.iter_content.assert_called_once_with(
        chunk_size=DEFAULT_CHUNK_SIZE
    )


def test_loader_forwards_progress_callback(
    tmp_path: Path,
) -> None:
    client = Mock()
    client.fetch_all_symbols.return_value = make_snapshot()

    loader = TsetmcLoader(
        client=client,
        raw_data_dir=tmp_path,
    )

    callback = Mock()

    result = loader.load(
        progress_callback=callback,
    )

    assert result.record_count == 1
    client.fetch_all_symbols.assert_called_once_with(
        symbol_type=None,
        progress_callback=callback,
    )

    events = [
        call.args[0]
        for call in callback.call_args_list
    ]

    assert events == [
        "storage_started",
        "storage_completed",
    ]

    assert result.snapshot_path.is_file()


def test_loader_reports_storage_failure(
    tmp_path: Path,
) -> None:
    client = Mock()
    client.fetch_all_symbols.return_value = make_snapshot()

    loader = TsetmcLoader(
        client=client,
        raw_data_dir=tmp_path,
    )

    loader.storage.save = Mock(
        side_effect=OSError("disk error")
    )

    callback = Mock()

    with pytest.raises(OSError):
        loader.load(progress_callback=callback)

    events = [
        call.args[0]
        for call in callback.call_args_list
    ]

    assert events == [
        "storage_started",
        "storage_failed",
    ]

    failure_details = callback.call_args_list[-1].args[1]

    assert failure_details["error_type"] == "OSError"
    assert loader.stats.storage_errors == 1


def test_storage_creates_snapshot_and_latest(
    tmp_path: Path,
) -> None:
    storage = TsetmcSnapshotStorage(
        raw_data_dir=tmp_path
    )

    snapshot = make_snapshot()
    snapshot_path = storage.save(snapshot)

    latest_path = (
        tmp_path
        / "tsetmc"
        / "latest"
        / "all_symbols.json"
    )

    assert snapshot_path.is_file()
    assert latest_path.is_file()

    snapshot_data = json.loads(
        snapshot_path.read_text(encoding="utf-8")
    )

    latest_data = json.loads(
        latest_path.read_text(encoding="utf-8")
    )

    assert snapshot_data == latest_data
    assert snapshot_data["record_count"] == 1
    assert snapshot_data["data"][0]["l18"] == "فولاد"
    assert snapshot_data["data"][0]["eps"] is None
    assert (
        snapshot_data["data"][0]["custom_field"]
        == "preserved"
    )


def test_storage_does_not_overwrite_old_snapshot(
    tmp_path: Path,
) -> None:
    storage = TsetmcSnapshotStorage(
        raw_data_dir=tmp_path
    )

    snapshot = make_snapshot()

    first_path = storage.save(snapshot)
    first_content = first_path.read_text(encoding="utf-8")

    second_snapshot = TsetmcSnapshot(
        fetched_at=datetime(
            2026, 12, 15, 10, 31, 0,
            tzinfo=UTC,
        ),
        endpoint=snapshot.endpoint,
        request_params={},
        records=snapshot.records,
    )

    second_path = storage.save(second_snapshot)

    assert first_path != second_path
    assert first_path.read_text(encoding="utf-8") == first_content
    assert second_path.is_file()
