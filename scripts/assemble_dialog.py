# -*- coding: utf-8 -*-
"""Assemble lux_spark_gap_dialog.py from the ordered dialog_parts files.

Usage:
    python scripts/assemble_dialog.py [output_path]

Without an output path, the assembled journal is written to
dist/lux_spark_gap_dialog.py relative to the repository root.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PARTS_DIR = REPO_ROOT / "dialog_parts"
PART_PATTERN = re.compile(r"^lux_spark_gap_dialog\.py\.part(\d+)$")
DEFAULT_OUTPUT = REPO_ROOT / "dist" / "lux_spark_gap_dialog.py"


def find_parts() -> list[Path]:
    numbered_parts: list[tuple[int, Path]] = []
    for path in PARTS_DIR.iterdir():
        match = PART_PATTERN.match(path.name)
        if path.is_file() and match:
            numbered_parts.append((int(match.group(1)), path))

    if not numbered_parts:
        raise SystemExit(f"No dialog parts found in {PARTS_DIR}")

    numbered_parts.sort(key=lambda item: item[0])
    numbers = [number for number, _ in numbered_parts]
    expected = list(range(1, len(numbers) + 1))
    if numbers != expected:
        raise SystemExit(
            f"Dialog part numbering is not continuous: found {numbers}, "
            f"expected {expected}"
        )
    return [path for _, path in numbered_parts]


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    output = Path(argv[1]).expanduser() if len(argv) == 2 else DEFAULT_OUTPUT
    if not output.is_absolute():
        output = (Path.cwd() / output).resolve()

    parts = find_parts()
    content = b"".join(path.read_bytes() for path in parts)

    # Parse without executing the NXOpen journal or writing __pycache__.
    compile(content, str(output), "exec")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(content)

    digest = hashlib.sha256(content).hexdigest()
    print(f"Assembled {len(parts)} parts -> {output}")
    print(f"Size: {len(content)} bytes")
    print(f"SHA-256: {digest}")
    print("Python syntax check: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
