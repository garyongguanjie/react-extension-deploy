#!/usr/bin/env python3
import argparse
import base64
import hashlib
import json
import mimetypes
from pathlib import Path


TEXT_EXTENSIONS = {
    ".css",
    ".csv",
    ".html",
    ".js",
    ".json",
    ".map",
    ".md",
    ".svg",
    ".txt",
    ".ts",
    ".tsx",
    ".xml",
    ".yml",
    ".yaml",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def looks_like_text(path: Path, data: bytes) -> bool:
    if path.suffix.lower() in TEXT_EXTENSIONS:
        return True

    mime_type, _ = mimetypes.guess_type(path.name)
    if mime_type and (
        mime_type.startswith("text/")
        or mime_type in {"application/json", "application/javascript", "image/svg+xml"}
    ):
        return True

    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def build_bundle(source_dir: Path) -> dict:
    files = []

    for path in sorted(source_dir.rglob("*")):
        if not path.is_file():
            continue

        relative_path = path.relative_to(source_dir).as_posix()
        raw = path.read_bytes()

        if looks_like_text(path, raw):
            files.append(
                {
                    "path": relative_path,
                    "encoding": "utf-8",
                    "content": raw.decode("utf-8"),
                    "sha256": sha256_bytes(raw),
                }
            )
        else:
            files.append(
                {
                    "path": relative_path,
                    "encoding": "base64",
                    "content": base64.b64encode(raw).decode("ascii"),
                    "sha256": sha256_bytes(raw),
                }
            )

    return {
        "format": "combined-files-v1",
        "source_root": source_dir.name,
        "file_count": len(files),
        "files": files,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Combine all files in a directory into one portable JSON file."
    )
    parser.add_argument("source", help="Directory to combine")
    parser.add_argument(
        "-o",
        "--output",
        default="combined_files.json",
        help="Output file path (default: combined_files.json)",
    )
    args = parser.parse_args()

    source_dir = Path(args.source).resolve()
    output_file = Path(args.output).resolve()

    if not source_dir.exists() or not source_dir.is_dir():
        raise SystemExit(f"Source directory does not exist: {source_dir}")

    bundle = build_bundle(source_dir)
    output_file.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Combined {bundle['file_count']} files into {output_file}")


if __name__ == "__main__":
    main()
