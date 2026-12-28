"""Pin the complete downloadable directory and its source revision inputs."""

import hashlib
import json
import sys
from pathlib import Path


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def content(folder):
    return {
        "files": {
            p.relative_to(folder).as_posix(): sha(p)
            for p in sorted(folder.rglob("*"))
            if p.is_file() and p.name != "manifest.json"
        },
        "sources": {
            str(p): sha(p)
            for p in sorted(Path("research").rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts
        },
    }


if __name__ == "__main__":
    site = Path(sys.argv[1])
    (site / "manifest.json").write_text(json.dumps(content(site), indent=2) + "\n")
