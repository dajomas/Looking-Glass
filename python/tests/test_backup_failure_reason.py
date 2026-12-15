import io
import json
import sqlite3
import zipfile

import pytest

from looking_glass.services.campaign_backup import failure_reason


def test_own_check_messages_are_shown():
    assert failure_reason(ValueError("Backup columns do not match this version")) == \
        "Backup columns do not match this version"


def test_zip_json_key_and_database_errors_are_described():
    with pytest.raises(zipfile.BadZipFile) as bad:
        zipfile.ZipFile(io.BytesIO(b"not a zip"))
    assert failure_reason(bad.value) == "the file is not a valid ZIP archive"
    with pytest.raises(json.JSONDecodeError) as broken:
        json.loads("{")
    assert failure_reason(broken.value) == "campaign.json is not valid JSON"
    assert failure_reason(KeyError("campaign.json")) == "missing entry or field 'campaign.json'"
    assert failure_reason(sqlite3.IntegrityError("FOREIGN KEY constraint failed")) == \
        "database check failed: FOREIGN KEY constraint failed"


def test_file_errors_never_show_paths_and_text_is_one_bounded_line():
    assert failure_reason(FileNotFoundError(2, "No such file", "/srv/looking-glass/data/x")) == \
        "file error (FileNotFoundError)"
    reason = failure_reason(ValueError("a\nb " + "x" * 400))
    assert "\n" not in reason and len(reason) == 201 and reason.startswith("a b x")
