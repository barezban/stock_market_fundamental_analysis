"""Tests for TSETMC API client and raw snapshot storage."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from src.loaders.exceptions import SourceAccessError
from src.loaders.tsetmc.client import (
    TsetmcClient,
    TsetmcClientConfig,
)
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


def test_client_fetches_all_symbols() -> None:
    session = Mock(spec=requests.Session)
    response = Mock()
    response.json.return_value = [
        {
            "l18": "فولاد",
            "id": "123",
            "pl": 25000,
            "pc": 24900,
            "eps": None,
        }
    ]
    session.get.return_value = response

    client = TsetmcClient(
        TsetmcClientConfig(api_key="test-key"),
        session=session,
    )

    snapshot = client.fetch_all_symbols()

    assert snapshot.record_count == 1
    assert snapshot.records[0]["l18"] == "فولاد"
    assert snapshot.records[0]["eps"] is None

    _, kwargs = session.get.call_args

    assert kwargs["params"] == {"key": "test-key"}
    assert "type" not in kwargs["params"]
    assert kwargs["timeout"] == (10, 30)


def test_client_includes_optional_type() -> None:
    session = Mock(spec=requests.Session)
    response = Mock()
    response.json.return_value = []
    session.get.return_value = response

    client = TsetmcClient(
        TsetmcClientConfig(api_key="test-key"),
        session=session,
    )

    client.fetch_all_symbols(symbol_type=1)

    _, kwargs = session.get.call_args

    assert kwargs["params"] == {
        "key": "test-key",
        "type": 1,
    }


def test_client_rejects_non_list_response() -> None:
    session = Mock(spec=requests.Session)
    response = Mock()
    response.json.return_value = {"data": []}
    session.get.return_value = response

    client = TsetmcClient(
        TsetmcClientConfig(api_key="test-key"),
        session=session,
    )

    with pytest.raises(SourceAccessError):
        client.fetch_all_symbols()


def test_client_wraps_http_errors() -> None:
    session = Mock(spec=requests.Session)
    session.get.side_effect = requests.Timeout("timeout")

    client = TsetmcClient(
        TsetmcClientConfig(api_key="test-key"),
        session=session,
    )

    with pytest.raises(SourceAccessError):
        client.fetch_all_symbols()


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
    assert snapshot_data["data"][0]["custom_field"] == "preserved"


def test_storage_does_not_overwrite_old_snapshot(
    tmp_path: Path,
) -> None:
    storage = TsetmcSnapshotStorage(
        raw_data_dir=tmp_path
    )

    snapshot = make_snapshot()

    first_path = storage.save(snapshot)
    first_content = first_path.read_text(encoding="utf-8")

    # A new timestamp creates a new immutable snapshot.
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