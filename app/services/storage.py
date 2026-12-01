import hashlib
from pathlib import Path

_EXTENSIONS = {"application/pdf": ".pdf", "text/plain": ".txt"}


class LocalStorage:
    """Content-addressed file storage: files are stored under their SHA-256."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def save(self, data: bytes, content_type: str) -> tuple[str, Path]:
        digest = hashlib.sha256(data).hexdigest()
        target = self.root / digest[:2] / f"{digest}{_EXTENSIONS.get(content_type, '')}"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_bytes(data)
        return digest, target
