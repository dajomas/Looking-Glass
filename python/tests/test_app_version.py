"""Version number: current release in code, shown after the title in the admin header only."""
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

import looking_glass

ROOT = Path(__file__).resolve().parents[2]


def nav(entry, **globals_):
    env = Environment(loader=FileSystemLoader(str(ROOT / "templates")), autoescape=True)
    env.globals.update(app_title="Looking Glass", **globals_)
    return env.get_template("partials/_nav.html").render(entry=entry, user=None)


def test_version_is_semantic_and_current():
    assert re.fullmatch(r"\d+\.\d+\.\d+", looking_glass.__version__)
    assert looking_glass.__version__ == "3.13.5"


def test_admin_header_shows_version_between_title_and_dm_badge():
    html = nav("admin", app_version="2.0.0")
    title, version, badge = html.index("Looking Glass</span>"), html.index(">v2.0.0</span>"), html.index(">DM</span>")
    assert title < version < badge


def test_viewer_header_shows_version_only_on_the_campaigns_page_and_missing_global_is_harmless():
    assert "app-version" not in nav("viewer", app_version="2.0.0")          # e.g. the player display
    html = nav("viewer", app_version="2.0.0", show_version=True)
    assert html.index("Looking Glass</span>") < html.index(">v2.0.0</span>") < html.index(">Players</span>")
    assert "app-version" not in nav("admin")
    source = (ROOT / "python/looking_glass/web/viewer/pages.py").read_text()
    assert 'render(request, "viewer/index.html", campaigns=campaigns, show_version=True)' in source


def test_templating_exposes_the_package_version():
    source = (ROOT / "python/looking_glass/web/templating.py").read_text()
    assert "app_version=__version__" in source


def test_release_notes_have_a_section_for_the_current_version():
    notes = (ROOT / "docs/release-notes.md").read_text()
    assert f"## {looking_glass.__version__} " in notes
