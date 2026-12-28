import json
from datetime import date
from pathlib import Path


class StateStore:
    def __init__(self, path: str = "data/state.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
        if not self.path.read_text().strip():
            self.path.write_text(json.dumps({"uploads": {}, "jobs": []}))

    def _read(self) -> dict:
        return json.loads(self.path.read_text())

    def _write(self, value: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(value, indent=2))
        tmp.replace(self.path)

    def upload_count_today(self) -> int:
        today = date.today().isoformat()
        return int(self._read().get("uploads", {}).get(today, 0))

    def increment_upload(self) -> int:
        state = self._read()
        today = date.today().isoformat()
        uploads = state.setdefault("uploads", {})
        uploads[today] = int(uploads.get(today, 0)) + 1
        self._write(state)
        return uploads[today]

    def record_job(self, job: dict) -> None:
        state = self._read()
        jobs = state.setdefault("jobs", [])
        jobs.insert(0, job)
        state["jobs"] = jobs[:200]
        self._write(state)
