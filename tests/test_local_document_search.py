import json
import tempfile
from pathlib import Path

from open_webui_tools.local_document_search import Tools


def test_searches_documents_and_limits_results():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "notes.md").write_text(
            "# Revenue\nQuarterly revenue increased.\nNo match here.\n",
            encoding="utf-8",
        )
        tools = Tools()
        tools.valves.allowed_root = directory

        result = json.loads(tools.search_documents(directory, "quarterly revenue", 20))

    assert result["error"] is None
    assert result["match_count"] == 1
    assert "Quarterly revenue" in result["matches"][0]["excerpt"]


def test_rejects_invalid_limit():
    tools = Tools()
    result = json.loads(tools.search_documents("/documents", "test", 101))
    assert result["error"] == "invalid_input"
