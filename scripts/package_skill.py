"""Build a reproducible skill ZIP and exercise it outside the source tree."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "github-harness-bootstrap"
FILES = (
    "LICENSE",
    "SKILL.md",
    "SKILL.zh-CN.md",
    "assets/delivery.md",
    "assets/delivery.zh-CN.md",
    "assets/harness.py",
    "assets/release.yml.template",
    "scripts/bootstrap.py",
    "scripts/test_bootstrap.py",
)


def package(tag, output):
    if not tag.startswith("v") or len(tag.splitlines()) != 1:
        raise ValueError("Expected a single-line v-prefixed version tag.")
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        temp = Path(work)
        archive = temp / "skill.zip"
        with ZipFile(archive, "w") as bundle:
            for path in (*FILES, "VERSION"):
                data = (tag + "\n").encode() if path == "VERSION" else (ROOT / path).read_bytes()
                info = ZipInfo(f"{NAME}/{path}")
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                bundle.writestr(info, data, compress_type=ZIP_DEFLATED)
        with ZipFile(archive) as bundle:
            bundle.extractall(temp)
        extracted = temp / NAME
        if (extracted / "VERSION").read_text().strip() != tag:
            raise ValueError("Packaged version differs from the requested tag.")
        subprocess.run([sys.executable, "scripts/test_bootstrap.py", "-v"], cwd=extracted, check=True)
        archive.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.tag, args.output.resolve())
