
"""Tests for centralized logging configuration."""

import logging

import pytest

from config import logging_config


@pytest.fixture
def isolated_loggers(tmp_path, monkeypatch):

    monkeypatch.setattr(
        logging_config,
        "LOG_DIR",
        tmp_path
    )

    loggers = []

    for source in ("CODAL", "TSETMC"):

        logger = logging.getLogger(source)

        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)

        loggers.append(logger)

    yield tmp_path

    for logger in loggers:

        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)


def test_codal_logger_writes_utf8_message(isolated_loggers):

    logger = logging_config.get_logger("codal")

    logger.error("خطای آزمایشی کدال")

    for handler in logger.handlers:
        handler.flush()

    log_file = isolated_loggers / "codal.log"

    assert log_file.exists()

    content = log_file.read_text(
        encoding="utf-8"
    )

    assert "ERROR" in content
    assert "خطای آزمایشی کدال" in content


def test_tsetmc_logger_writes_to_separate_file(
    isolated_loggers
):

    logger = logging_config.get_logger("tsetmc")

    logger.error("TSETMC connection failed")

    for handler in logger.handlers:
        handler.flush()

    log_file = isolated_loggers / "tsetmc.log"

    assert log_file.exists()

    content = log_file.read_text(
        encoding="utf-8"
    )

    assert "TSETMC connection failed" in content


def test_loggers_use_separate_files(isolated_loggers):

    codal_logger = logging_config.get_logger("codal")
    tsetmc_logger = logging_config.get_logger("tsetmc")

    codal_logger.error("Codal error")
    tsetmc_logger.error("TSETMC error")

    for logger in (codal_logger, tsetmc_logger):
        for handler in logger.handlers:
            handler.flush()

    codal_content = (
        isolated_loggers / "codal.log"
    ).read_text(encoding="utf-8")

    tsetmc_content = (
        isolated_loggers / "tsetmc.log"
    ).read_text(encoding="utf-8")

    assert "Codal error" in codal_content
    assert "TSETMC error" not in codal_content

    assert "TSETMC error" in tsetmc_content
    assert "Codal error" not in tsetmc_content


def test_unknown_source_raises_error():

    with pytest.raises(ValueError):

        logging_config.get_logger("unknown")
