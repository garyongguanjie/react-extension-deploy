#!/usr/bin/env python3
import argparse
import base64
import hashlib
import json
from pathlib import Path


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def restore_bundle(bundle_path: Path, output_dir: Path, overwrite: bool) -> int:
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))

    if bundle.get("format") != "combined-files-v1":
        raise SystemExit("Unsupported bundle format")

    restored = 0
    for entry in bundle.get("files", []):
        destination = output_dir / Path(entry["path"])
        destination.parent.mkdir(parents=True, exist_ok=True)

        if destination.exists() and not overwrite:
            raise SystemExit(
                f"Refusing to overwrite existing file without --overwrite: {destination}"
            )

        encoding = entry["encoding"]
        content = entry["content"]

        if encoding == "utf-8":
            raw = content.encode("utf-8")
        elif encoding == "base64":
            raw = base64.b64decode(content)
        else:
            raise SystemExit(f"Unsupported encoding for {entry['path']}: {encoding}")

        expected_hash = entry.get("sha256")
        actual_hash = sha256_bytes(raw)
        if expected_hash and actual_hash != expected_hash:
            raise SystemExit(f"Hash mismatch for {entry['path']}")

        destination.write_bytes(raw)
        restored += 1

    return restored


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Restore files from a combined JSON bundle."
    )
    parser.add_argument("bundle", help="Combined JSON file")
    parser.add_argument("output", help="Directory to restore files into")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow overwriting existing files",
    )
    args = parser.parse_args()

    bundle_path = Path(args.bundle).resolve()
    output_dir = Path(args.output).resolve()

    if not bundle_path.exists() or not bundle_path.is_file():
        raise SystemExit(f"Bundle file does not exist: {bundle_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    restored = restore_bundle(bundle_path, output_dir, args.overwrite)

    print(f"Restored {restored} files into {output_dir}")


if __name__ == "__main__":
    main()
