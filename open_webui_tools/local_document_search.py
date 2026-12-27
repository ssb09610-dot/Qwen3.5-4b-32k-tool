import json
from pathlib import Path
from pydantic import BaseModel


TEXT_EXTENSIONS = {".txt", ".md", ".rst", ".csv", ".json", ".yaml", ".yml"}


class Tools:
    class Valves(BaseModel):
        allowed_root: str = "/documents"
        max_file_bytes: int = 5 * 1024 * 1024

    def __init__(self):
        self.valves = self.Valves()

    def search_documents(self, directory: str, query: str, max_results: int = 20) -> str:
        """
        Search text documents below the configured allowed_root.

        :param directory: Absolute directory to search.
        :param query: Text to find, from 1 through 200 characters.
        :param max_results: Maximum matches, from 1 through 100.
        :return: Compact JSON search results.
        """
        if not isinstance(directory, str) or not directory.strip():
            return json.dumps({"error": "invalid_input", "message": "directory must be a non-empty string."})
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 200:
            return json.dumps({"error": "invalid_input", "message": "query must contain from 1 through 200 characters."})
        if not isinstance(max_results, int) or isinstance(max_results, bool):
            return json.dumps({"error": "invalid_input", "message": "max_results must be an integer."})
        if max_results < 1 or max_results > 100:
            return json.dumps({"error": "invalid_input", "message": "max_results must be from 1 through 100."})

        root = Path(self.valves.allowed_root).resolve()
        target = Path(directory).expanduser().resolve()
        try:
            target.relative_to(root)
        except ValueError:
            return json.dumps({"error": "invalid_input", "message": "directory is outside the allowed_root."})
        if not target.is_dir():
            return json.dumps({"error": "invalid_input", "message": "directory does not name an existing directory."})

        needle = query.strip().lower()
        matches = []
        scanned_files = 0

        try:
            for path in sorted(target.rglob("*")):
                if len(matches) >= max_results:
                    break
                if not path.is_file() or path.suffix.lower() not in TEXT_EXTENSIONS:
                    continue
                try:
                    if path.stat().st_size > self.valves.max_file_bytes:
                        continue
                    with path.open("r", encoding="utf-8") as handle:
                        scanned_files += 1
                        for line_number, line in enumerate(handle, start=1):
                            if needle in line.lower():
                                excerpt = " ".join(line.strip().split())
                                matches.append({
                                    "path": str(path),
                                    "line": line_number,
                                    "excerpt": excerpt[:300],
                                })
                                if len(matches) >= max_results:
                                    break
                except (OSError, UnicodeDecodeError):
                    continue
        except OSError as exc:
            return json.dumps({"error": "search_failed", "message": f"Could not search directory: {exc}"})

        return json.dumps({
            "error": None,
            "message": "Document search completed.",
            "query": query.strip(),
            "match_count": len(matches),
            "scanned_files": scanned_files,
            "matches": matches,
        })
