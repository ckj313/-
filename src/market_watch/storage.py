from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class JSONFileStore:
    def __init__(self, path: Path, default: Any):
        self.path = path
        self.default = default
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.write(default)

    def read(self) -> Any:
        with self._lock:
            if not self.path.exists():
                return self.default
            try:
                return json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return self.default

    def write(self, data: Any) -> None:
        with self._lock:
            temp_path = self.path.with_suffix(self.path.suffix + ".tmp")
            temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            temp_path.replace(self.path)
