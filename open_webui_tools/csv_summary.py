import csv
import json
import math
from pathlib import Path
from pydantic import BaseModel


class Tools:
    class Valves(BaseModel):
        allowed_root: str = "/data"
        max_file_bytes: int = 25 * 1024 * 1024

    def __init__(self):
        self.valves = self.Valves()

    def _contained_path(self, raw_path: str) -> tuple[Path | None, str | None]:
        if not isinstance(raw_path, str) or not raw_path.strip():
            return None, "file_path must be a non-empty string."

        root = Path(self.valves.allowed_root).resolve()
        candidate = Path(raw_path).expanduser().resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            return None, "file_path is outside the allowed_root."

        if not candidate.is_file():
            return None, "file_path does not name an existing file."
        if candidate.suffix.lower() != ".csv":
            return None, "file_path must point to a CSV file."

        try:
            if candidate.stat().st_size > self.valves.max_file_bytes:
                return None, "CSV file exceeds the configured size limit."
        except OSError as exc:
            return None, f"Could not inspect file: {exc}"

        return candidate, None

    def summarize_csv(self, file_path: str, max_rows: int = 10000) -> str:
        """
        Summarize a CSV file below the configured allowed_root.

        :param file_path: Absolute path to a CSV file.
        :param max_rows: Maximum CSV rows to inspect, from 1 through 100000.
        :return: Compact JSON summary.
        """
        if not isinstance(max_rows, int) or isinstance(max_rows, bool):
            return json.dumps({"error": "invalid_input", "message": "max_rows must be an integer."})
        if max_rows < 1 or max_rows > 100000:
            return json.dumps({"error": "invalid_input", "message": "max_rows must be from 1 through 100000."})

        path, error = self._contained_path(file_path)
        if error:
            return json.dumps({"error": "invalid_input", "message": error})

        missing = {}
        numeric = {}
        column_names = []
        row_count = 0

        try:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    return json.dumps({"error": "empty_file", "message": "The CSV has no header row."})

                column_names = [name.strip() or f"column_{index + 1}"
                                for index, name in enumerate(reader.fieldnames)]
                missing = {name: 0 for name in column_names}
                numeric_values = {name: [] for name in column_names}

                for row in reader:
                    if row_count >= max_rows:
                        break
                    row_count += 1
                    for index, name in enumerate(column_names):
                        original_name = reader.fieldnames[index]
                        raw = row.get(original_name)
                        value = raw.strip() if isinstance(raw, str) else ""
                        if not value:
                            missing[name] += 1
                            continue
                        try:
                            number = float(value)
                            if math.isfinite(number):
                                numeric_values[name].append(number)
                        except (TypeError, ValueError):
                            pass

            numeric = {}
            for name, values in numeric_values.items():
                if values:
                    numeric[name] = {
                        "min": min(values),
                        "max": max(values),
                        "mean": sum(values) / len(values),
                        "numeric_count": len(values),
                    }

            return json.dumps({
                "error": None,
                "message": "CSV summary created.",
                "row_count": row_count,
                "limit_reached": row_count == max_rows,
                "columns": column_names,
                "missing_values": missing,
                "numeric_summary": numeric,
            })
        except UnicodeDecodeError:
            return json.dumps({"error": "unsupported_encoding", "message": "The CSV must be UTF-8 encoded."})
        except csv.Error as exc:
            return json.dumps({"error": "invalid_csv", "message": f"Could not parse CSV: {exc}"})
        except OSError as exc:
            return json.dumps({"error": "read_failed", "message": f"Could not read CSV: {exc}"})
