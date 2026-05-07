from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path


class DownloadService:
    def __init__(self, download_dir: Path) -> None:
        self.download_dir = download_dir
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def sanitize_filename(self, filename: str) -> str:
        safe = re.sub(r"[^\w.\-]", "_", os.path.basename(filename))
        if not safe or safe.startswith("."):
            raise ValueError("Invalid filename")
        return safe

    def save(
        self, filename: str, content: str, media_type: str | None = None
    ) -> tuple[str, Path, str, int]:
        safe_name = self.sanitize_filename(filename)
        file_path = self.download_dir / safe_name
        if file_path.exists():
            stem = file_path.stem
            suffix = file_path.suffix
            ts = dt.datetime.now(tz=dt.UTC).strftime("%Y%m%d%H%M%S")
            safe_name = f"{stem}_{ts}{suffix}"
            file_path = self.download_dir / safe_name

        encoded = content.encode("utf-8")
        file_path.write_bytes(encoded)

        mime = media_type or _infer_media_type(safe_name)
        return safe_name, file_path, mime, len(encoded)


def _infer_media_type(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    mapping = {
        ".md": "text/markdown; charset=utf-8",
        ".csv": "text/csv; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".bibtex": "application/x-bibtex; charset=utf-8",
        ".bib": "application/x-bibtex; charset=utf-8",
        ".ris": "application/x-research-info-systems; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
    }
    return mapping.get(ext, "application/octet-stream")
