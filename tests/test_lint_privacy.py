"""T0.4 accept criteria: a deliberately added `logger.info(msg.content.text)` fails
the gate. Uses the real scanner (tools/lint_privacy.py) against throwaway files rather
than the actual engine/ tree, so this test doesn't depend on what else is in the repo.
"""
from __future__ import annotations

from pathlib import Path

from tools.lint_privacy import scan_file


def _scan_source(tmp_path: Path, source: str) -> list:
    f = tmp_path / "sample.py"
    f.write_text(source, encoding="utf-8")
    return scan_file(f)


def test_direct_log_of_message_text_flagged(tmp_path):
    violations = _scan_source(
        tmp_path,
        "import logging\nlogger = logging.getLogger(__name__)\n\n"
        "def handle(msg):\n"
        "    logger.info(msg.content.text)\n",
    )
    assert len(violations) == 1


def test_direct_print_of_sender_raw_flagged(tmp_path):
    violations = _scan_source(
        tmp_path,
        "def handle(msg):\n    print(msg.sender.raw)\n",
    )
    assert len(violations) == 1


def test_variable_derived_from_tainted_text_flagged(tmp_path):
    violations = _scan_source(
        tmp_path,
        "import logging\nlogger = logging.getLogger(__name__)\n\n"
        "def handle(msg):\n"
        "    body = msg.content.text\n"
        "    logger.debug(f'got: {body}')\n",
    )
    assert len(violations) == 1


def test_logging_non_pii_fields_is_clean(tmp_path):
    violations = _scan_source(
        tmp_path,
        "import logging\nlogger = logging.getLogger(__name__)\n\n"
        "def handle(msg):\n"
        "    logger.info('analysed message %s', msg.message_id)\n",
    )
    assert violations == []


def test_using_message_text_without_logging_is_clean(tmp_path):
    violations = _scan_source(
        tmp_path,
        "def handle(msg):\n"
        "    text = msg.content.text\n"
        "    return len(text or '')\n",
    )
    assert violations == []
