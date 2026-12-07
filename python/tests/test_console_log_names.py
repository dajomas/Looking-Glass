"""Uvicorn's general messages are shown as "uvicorn", not "uvicorn.error"."""
import logging
import os
from pathlib import Path
import subprocess
import sys

from looking_glass.access_logging import LOG_FORMAT, LogFormatter

PYTHON_DIR = Path(__file__).resolve().parents[1]


def record(name, level=logging.INFO, message="Started server process [1]"):
    return logging.LogRecord(name, level, "", 0, message, (), None)


def test_uvicorn_general_logger_is_shown_as_uvicorn():
    item = record("uvicorn.error")
    line = LogFormatter(LOG_FORMAT).format(item)
    assert " INFO    uvicorn: Started server process [1]" in line
    assert "uvicorn.error" not in line
    assert item.name == "uvicorn.error"  # the record itself is unchanged


def test_real_errors_and_other_loggers_keep_their_level_and_name():
    formatter = LogFormatter(LOG_FORMAT)
    assert " ERROR   uvicorn: Exception in ASGI application" in formatter.format(
        record("uvicorn.error", logging.ERROR, "Exception in ASGI application"))
    assert " INFO    looking_glass: Admin  portal" in formatter.format(record("looking_glass", message="Admin  portal"))
    assert " INFO    uvicorn.access: GET /" in formatter.format(record("uvicorn.access", message="GET /"))


def test_cli_console_output_uses_the_display_name(tmp_path):
    script = (
        "import logging, sys\n"
        "from looking_glass import cli\n"
        "cli.configure_console_logging()\n"
        "logging.getLogger('uvicorn.error').info('Application startup complete.')\n"
        "logging.getLogger('looking_glass').info('Viewer portal')\n"
    )
    env = {**os.environ, "PYTHONPATH": str(PYTHON_DIR)}
    result = subprocess.run([sys.executable, "-c", script], cwd=tmp_path, env=env,
                            capture_output=True, text=True, timeout=60, check=True)
    lines = result.stderr.splitlines()
    assert any(line.endswith(" INFO    uvicorn: Application startup complete.") for line in lines), lines
    assert any(line.endswith(" INFO    looking_glass: Viewer portal") for line in lines), lines
    assert "uvicorn.error" not in result.stderr
