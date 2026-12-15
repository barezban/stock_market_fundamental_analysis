"""Raw snapshot storage for TSETMC data."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .models import TsetmcSnapshot


class TsetmcSnapshotStorage:
    """Persist immutable raw snapshots and an atomic latest pointer."""

    def __init__(self, raw_data_dir: Path) -> None:
        self.base_dir = Path(raw_data_dir) / "tsetmc"

        self.snapshot_dir = self.base_dir / "snapshots"
        self.latest_dir = self.base_dir / "latest"

    def save(self, snapshot: TsetmcSnapshot) -> Path:
        """Save a timestamped snapshot and update latest atomically."""
        timestamp = snapshot.fetched_at.strftime(
            "%Y/%m/%d/%H%M%S_%f"
        )

        snapshot_path = (
            self.snapshot_dir / timestamp / "all_symbols.json"
        )

        payload = json.dumps(
            snapshot.to_dict(),
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )

        self._write_immutable(snapshot_path, payload)

        latest_path = self.latest_dir / "all_symbols.json"
        self._write_atomic(latest_path, payload)

        return snapshot_path

    @staticmethod
    def _write_immutable(path: Path, content: str) -> None:
        """Create a new file without overwriting an existing snapshot."""
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open(
            "x",
            encoding="utf-8",
            newline="\n",
        ) as file:
            file.write(content)
            file.write("\n")

    @staticmethod
    def _write_atomic(path: Path, content: str) -> None:
        """Replace a file atomically using a temporary file."""
        path.parent.mkdir(parents=True, exist_ok=True)

        temporary_path: Path | None = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                dir=path.parent,
                prefix=f".{path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                file.write(content)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_path, path)

        finally:
            if (
                temporary_path is not None
                and temporary_path.exists()
            ):
                temporary_path.unlink()