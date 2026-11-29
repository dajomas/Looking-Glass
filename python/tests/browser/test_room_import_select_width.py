"""The 'Use imported room notes' dropdown stays inside the Room notes panel with long names."""
import pytest
pw = pytest.importorskip("playwright.sync_api")
from test_editor_controls import editor, page  # noqa: F401  (fixture and real editor page)

LONG = "15. Werk- en ontspanningsruimte van het personeel en de bewakers van de westvleugel" * 2


def test_long_imported_room_names_do_not_widen_the_dropdown(page):
    state = editor(page)
    widths = page.evaluate("""(long) => {
      const panel = document.getElementById('room-panel');
      panel.classList.remove('collapsed');
      document.getElementById('room-panel-body').hidden = false;
      document.getElementById('room-form').hidden = false;
      document.getElementById('room-import-choice').hidden = false;
      const select = document.getElementById('room-import-select');
      for (const name of ['03. Wasruimte', long]) select.add(new Option(name, name));
      const body = document.getElementById('room-panel-body').getBoundingClientRect();
      const box = select.getBoundingClientRect();
      return {panelLeft: body.left, panelRight: body.right, left: box.left, right: box.right,
              scroll: panel.scrollWidth, client: panel.clientWidth};
    }""", LONG)
    assert widths["right"] > widths["left"]
    assert widths["left"] >= widths["panelLeft"] - 1 and widths["right"] <= widths["panelRight"] + 1, widths
    assert widths["scroll"] <= widths["client"] + 1, "the Room notes panel must not scroll sideways"
    assert not state["errors"]
