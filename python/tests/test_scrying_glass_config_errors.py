"""Bug 33: Scrying Glass configuration errors stop the CLI cleanly, with a helpful message."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

from looking_glass.config import ConfigError, load_settings

ROOT = Path(__file__).resolve().parents[2]
TOKENS_ONLY = 'scrying_glass:\n  enabled: true\n  connection_origins:\n    - "http://localhost:3000"\n'


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for name in ("LG_CONFIG", "LG_HOST", "LG_ADMIN_PORT", "LG_VIEWER_PORT", "LG_DATA_DIR", "LG_SCRYING_GLASS_PASSWORD"):
        monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize("text,expected", [
    (TOKENS_ONLY, "set 'enabled: false'"),
    ("scrying_glass:\n  enabled: true\n  base_url: https://sg.example/admin\n  username: a\n  password: b\n", "without credentials, path"),
    ("scrying_glass:\n  connection_origins: ['http://localhost:3000/login']\n", "without credentials, path"),
    ("scrying_glass:\n  connection_origins: http://localhost:3000\n", "must be a list"),
])
def test_errors_are_configuration_errors(tmp_path, text, expected):
    path = tmp_path / "c.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError) as exc:
        load_settings(path)
    assert str(path) in str(exc.value) and "scrying_glass: " in str(exc.value) and expected in str(exc.value)


def test_tokens_only_configuration_loads_with_enabled_false(tmp_path):
    path = tmp_path / "c.yaml"
    path.write_text(TOKENS_ONLY.replace("enabled: true", "enabled: false"), encoding="utf-8")
    assert load_settings(path).section("scrying_glass")["connection_origins"] == ["http://localhost:3000"]


def test_cli_reports_without_traceback_or_writes(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text(TOKENS_ONLY, encoding="utf-8")
    data = tmp_path / "must-not-exist"
    environment = {k: v for k, v in os.environ.items() if not k.startswith("LG_")}
    environment["LG_DATA_DIR"] = str(data)
    result = subprocess.run([sys.executable, str(ROOT / "python/main.py"), "--config", str(path), "list-users"],
                            cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=30)
    assert result.returncode == 2, result.stderr
    assert result.stderr.startswith("Configuration error: "), result.stderr
    assert "set 'enabled: false'" in result.stderr and "Traceback" not in result.stderr
    assert not data.exists()
