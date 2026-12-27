import json
import tempfile
from pathlib import Path

from open_webui_tools.csv_summary import Tools


def test_summarizes_csv():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        csv_path = root / "sample.csv"
        csv_path.write_text(
            "name,department,score,active\n"
            "Alice,Engineering,91,true\n"
            "Bob,Sales,84,true\n"
            "Carol,Engineering,97,false\n"
            "Dan,,88,true\n",
            encoding="utf-8",
        )
        tools = Tools()
        tools.valves.allowed_root = directory

        result = json.loads(tools.summarize_csv(str(csv_path), 100))

    assert result["error"] is None
    assert result["row_count"] == 4
    assert result["missing_values"]["department"] == 1
    assert result["numeric_summary"]["score"]["min"] == 84.0
    assert result["numeric_summary"]["score"]["max"] == 97.0


def test_rejects_path_outside_allowed_root():
    tools = Tools()
    tools.valves.allowed_root = "/tmp/allowed"
    result = json.loads(tools.summarize_csv("/etc/passwd", 10))
    assert result["error"] == "invalid_input"
