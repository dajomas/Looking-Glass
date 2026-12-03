"""Battle port (I5): default 5200, configurable by file and LG_BATTLE_PORT, never shared."""
import pytest

from looking_glass import config
from looking_glass.config import ConfigError, load_settings


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch):
    for name in ("LG_CONFIG", "LG_HOST", "LG_ADMIN_PORT", "LG_VIEWER_PORT", "LG_BATTLE_PORT", "LG_DATA_DIR"):
        monkeypatch.delenv(name, raising=False)


def test_default_and_overrides(tmp_path, monkeypatch):
    assert config.DEFAULTS["server"]["battle_port"] == 5200
    assert load_settings(overrides={"storage": {"data_dir": str(tmp_path)}}).battle_port == 5200
    path = tmp_path / "c.yaml"
    path.write_text("server:\n  battle_port: 6200\n", encoding="utf-8")
    assert load_settings(path).battle_port == 6200
    monkeypatch.setenv("LG_BATTLE_PORT", "6300")
    assert load_settings(path).battle_port == 6300


@pytest.mark.parametrize("text,names", [
    ("server:\n  battle_port: 5100\n", "'server.viewer_port' and 'server.battle_port'"),
    ("server:\n  battle_port: 5000\n", "'server.admin_port' and 'server.battle_port'"),
    ("server:\n  viewer_port: 5000\n", "'server.admin_port' and 'server.viewer_port'"),
])
def test_ports_must_differ(tmp_path, text, names):
    path = tmp_path / "clash.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        load_settings(path)
    assert str(path) in str(info.value) and names in str(info.value) and "different ports" in str(info.value)


def test_environment_clash_is_reported(monkeypatch):
    monkeypatch.setenv("LG_BATTLE_PORT", "5000")
    with pytest.raises(ConfigError, match="different ports"):
        load_settings()


def test_example_config_documents_the_battle_port():
    text = (config.REPO_ROOT / "config.example.yaml").read_text(encoding="utf-8")
    assert "battle_port: 5200" in text
