import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse
from pydantic import BaseModel


class Tools:
    class Valves(BaseModel):
        desktop_enabled: bool = False
        allowed_directory_root: str = "/home"
        max_processes: int = 20

    def __init__(self):
        self.valves = self.Valves()

    def pc_action(self, action: str, target: str = "") -> str:
        """
        Perform one bounded read-only or desktop-opening PC action.

        :param action: One of system_status, list_processes, open_url, or open_directory.
        :param target: URL or directory path; required only for open_url/open_directory.
        :return: Compact JSON result.
        """
        if not isinstance(action, str):
            return json.dumps({"error": "invalid_input", "message": "action must be a string."})

        allowed_actions = {"system_status", "list_processes", "open_url", "open_directory"}
        action = action.strip().lower()
        if action not in allowed_actions:
            return json.dumps({
                "error": "invalid_action",
                "message": "action must be system_status, list_processes, open_url, or open_directory.",
            })

        if action == "system_status":
            if target:
                return json.dumps({"error": "invalid_input", "message": "system_status does not accept target."})
            return self._system_status()

        if action == "list_processes":
            if target:
                return json.dumps({"error": "invalid_input", "message": "list_processes does not accept target."})
            return self._list_processes()

        if action == "open_url":
            return self._open_url(target)

        return self._open_directory(target)

    def _system_status(self) -> str:
        try:
            disk = shutil.disk_usage("/")
        except OSError as exc:
            disk = None
            disk_error = str(exc)
        else:
            disk_error = None

        memory = {}
        try:
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                key, value = line.split(":", 1)
                if key in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
                    memory[key] = value.strip()
        except (OSError, ValueError):
            pass

        result = {
            "error": None,
            "message": "Read-only system status collected.",
            "platform": platform.system(),
            "release": platform.release(),
            "hostname": platform.node(),
            "cpu_count": os.cpu_count(),
            "memory": memory,
        }
        if disk is not None:
            result["disk"] = {
                "total_bytes": disk.total,
                "used_bytes": disk.used,
                "free_bytes": disk.free,
            }
        else:
            result["disk_error"] = disk_error

        return json.dumps(result)

    def _list_processes(self) -> str:
        if not isinstance(self.valves.max_processes, int):
            return json.dumps({"error": "invalid_config", "message": "max_processes must be an integer."})

        limit = min(max(self.valves.max_processes, 1), 100)
        processes = []

        try:
            proc_entries = Path("/proc").iterdir()
        except OSError as exc:
            return json.dumps({"error": "read_failed", "message": f"Could not inspect processes: {exc}"})

        for entry in proc_entries:
            if not entry.name.isdigit():
                continue
            try:
                status = {}
                for line in (entry / "status").read_text(encoding="utf-8").splitlines():
                    if ":" not in line:
                        continue
                    key, value = line.split(":", 1)
                    if key in {"Name", "State", "Pid", "VmRSS"}:
                        status[key] = value.strip()

                cmdline = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
                processes.append({
                    "pid": int(status.get("Pid", entry.name)),
                    "name": status.get("Name", ""),
                    "state": status.get("State", ""),
                    "memory": status.get("VmRSS", ""),
                    "command": cmdline[:300],
                })
            except (OSError, UnicodeDecodeError, ValueError):
                continue

        processes.sort(key=lambda item: item["memory"], reverse=True)
        return json.dumps({
            "error": None,
            "message": "Process list collected.",
            "process_count": len(processes),
            "processes": processes[:limit],
        })

    def _open_url(self, target: str) -> str:
        if not self.valves.desktop_enabled:
            return json.dumps({
                "error": "permission_required",
                "message": "Set desktop_enabled=true explicitly before opening desktop items.",
            })
        if not isinstance(target, str) or not 1 <= len(target) <= 2048:
            return json.dumps({"error": "invalid_input", "message": "target must contain from 1 through 2048 characters."})

        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return json.dumps({"error": "invalid_input", "message": "target must be an http or https URL."})
        if parsed.username or parsed.password:
            return json.dumps({"error": "invalid_input", "message": "URLs containing credentials are not allowed."})

        return self._desktop_open(target)

    def _open_directory(self, target: str) -> str:
        if not self.valves.desktop_enabled:
            return json.dumps({
                "error": "permission_required",
                "message": "Set desktop_enabled=true explicitly before opening desktop items.",
            })
        if not isinstance(target, str) or not target.strip():
            return json.dumps({"error": "invalid_input", "message": "target must be a non-empty directory path."})

        root = Path(self.valves.allowed_directory_root).resolve()
        directory = Path(target).expanduser().resolve()
        try:
            directory.relative_to(root)
        except ValueError:
            return json.dumps({"error": "invalid_input", "message": "target is outside allowed_directory_root."})
        if not directory.is_dir():
            return json.dumps({"error": "invalid_input", "message": "target does not name an existing directory."})

        return self._desktop_open(str(directory))

    def _desktop_open(self, target: str) -> str:
        executable = shutil.which("xdg-open")
        if executable is None:
            return json.dumps({
                "error": "desktop_unavailable",
                "message": "xdg-open is unavailable. Host desktop integration or a desktop bridge is required.",
            })

        try:
            subprocess.Popen(
                [executable, target],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as exc:
            return json.dumps({"error": "open_failed", "message": f"Could not open desktop item: {exc}"})

        return json.dumps({
            "error": None,
            "message": "Desktop open request started.",
            "target": target,
        })
