"""I10: monster tables in the room export."""
from looking_glass.services import room_overview


def test_markdown_adds_monster_tables_after_the_notes():
    rooms = [{"name": "Crypt", "markdown": "Dusty.", "setups": [
        {"name": "crypt", "display_name": "The Crypt", "live": True, "truncated": True, "monsters": [
            {"name": "Ghoul | 1", "species": "ghoul", "ac": 12, "hp": 3, "max_hp": 22, "temp_hp": 5,
             "state": "alive", "ally": False, "in_battle": True},
            {"name": "Rat", "species": None, "ac": None, "hp": None, "max_hp": None, "temp_hp": None,
             "state": "fled", "ally": True, "in_battle": False}]},
        {"name": "crypt-2", "live": False, "truncated": False, "monsters": []},
        {"name": "crypt-3", "error": "Scrying Glass: setup gone"}]},
        {"name": "Hall", "markdown": "", "setups": []}]
    assert room_overview.markdown(rooms) == """# Crypt

Dusty.

## Battle setup The Crypt (loaded in Scrying Glass; live values)

| Monster | Species | AC | HP | State |
|---|---|---|---|---|
| Ghoul \\| 1 | ghoul | 12 | 3/22 (+5) | alive · in battle |
| Rat | – | – | – | fled · ally |

Only the first monsters are listed.

## Battle setup crypt-2

No monsters.

## Battle setup crypt-3

Monsters unavailable: Scrying Glass: setup gone

# Hall
"""


def test_markdown_without_setups_is_unchanged():
    assert room_overview.markdown([{"name": "A", "markdown": "x"}]) == "# A\n\nx\n"
