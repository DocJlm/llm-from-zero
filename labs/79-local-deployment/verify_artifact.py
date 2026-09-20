"""Read-only size/SHA-256 verification; no network or model dependencies."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


CHUNK_BYTES = 1024 * 1024
SPEC_PATH = Path(__file__).resolve().with_name("artifact.json")


class VerificationError(Exception):
    """The local file does not match the expected artifact identity."""


def verify_file(
    path: str | Path, *, expected_size: int, expected_sha256: str
) -> dict[str, str | int]:
    """Stream local bytes once; return identity only when both checks pass.

    Explicit expectations let small independent test files use this same
    reader. This function never opens the input for writing.
    """
    if type(expected_size) is not int or expected_size < 0:
        raise ValueError("expected_size must be a nonnegative integer")
    if not isinstance(expected_sha256, str) or not re.fullmatch(
        r"[0-9a-fA-F]{64}", expected_sha256
    ):
        raise ValueError("expected_sha256 must contain exactly 64 hex digits")

    file_path = Path(path)
    digest = hashlib.sha256()
    actual_size = 0
    with file_path.open("rb") as source:
        while True:
            chunk = source.read(CHUNK_BYTES)
            if not chunk:
                break
            actual_size += len(chunk)
            digest.update(chunk)
    actual_sha256 = digest.hexdigest()

    if actual_size != expected_size:
        raise VerificationError(
            f"大小不符：实际 {actual_size} 字节，期望 {expected_size} 字节"
        )
    if actual_sha256 != expected_sha256.lower():
        raise VerificationError(
            f"SHA-256 不符：实际 {actual_sha256}，期望 {expected_sha256.lower()}"
        )
    return {
        "path": str(file_path.resolve()),
        "size_bytes": actual_size,
        "sha256": actual_sha256,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="只读核对本地文件的大小和 SHA-256；不下载或加载模型。"
    )
    parser.add_argument("file", type=Path, help="本地待验文件，可使用尚未更名的 .part 文件")
    args = parser.parse_args(argv)
    try:
        specification = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
        if specification.get("schema") != "llm-from-zero.local-artifact.v1":
            raise ValueError("artifact.json 的 schema 不受支持")
        result = verify_file(
            args.file,
            expected_size=specification["size_bytes"],
            expected_sha256=specification["sha256"],
        )
    except (OSError, ValueError, KeyError, VerificationError) as error:
        print(f"校验失败：{error}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "verified", **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
