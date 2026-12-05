"""Write a stand-in for the GitHub profile page around a built README.

The page has GitHub's README column widths (846 px from 1280 up, 594 at 1012,
426 at 768, 308 on a 390 phone) and loads the local SVGs instead of the raw
GitHub ones. Serve the repository root and open the printed path:

    uv run tools/preview.py            # the real README -> .lab/preview.html
    uv run tools/preview.py .lab/demo  # a build made with --out
"""

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (Path(__file__).with_name("preview.html")).read_text(encoding="utf-8")  # %README% marks the spot


def write(folder: Path) -> Path:
    folder = folder.resolve()
    target = (ROOT / ".lab" if folder == ROOT else folder) / "preview.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    prefix = os.path.relpath(folder / "assets", target.parent)
    readme = (folder / "README.md").read_text(encoding="utf-8")
    readme = re.sub(r"https://raw\.githubusercontent\.com/[^\"]+/assets/([^?\"]+)\?v=[0-9a-f]+",
                    lambda m: f"{prefix}/{m.group(1)}", readme)
    avatar = os.path.relpath(ROOT / "tools/preview-avatar.webp", target.parent)
    target.write_text(PAGE.replace("%AVATAR%", avatar).replace("%README%", readme), encoding="utf-8")
    return target


if __name__ == "__main__":
    path = write(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT)
    print(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)
