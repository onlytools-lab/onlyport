#!/usr/bin/env python3
"""Create deterministic ONLYTOOLS v1 Release Manifest and Checksums files."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SEMVER = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*)?$",
    re.ASCII,
)
PAYLOAD_TYPES = r"setup|portable|symbols|build-metadata"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_manifest(assets_dir, slug, version):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug, re.ASCII):
        raise ValueError("slug must be lowercase ASCII")
    if not SEMVER.fullmatch(version):
        raise ValueError("version must be complete SemVer without build metadata")

    root = Path(assets_dir).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("assets-dir must be a directory")

    payloads = []
    pattern = re.compile(
        rf"^{re.escape(slug)}-(?:{PAYLOAD_TYPES})-v{re.escape(version)}-windows-x64\.(?:msi|exe|zip|7z|json)$",
        re.ASCII,
    )
    for item in sorted(root.iterdir(), key=lambda p: p.name):
        if item.is_symlink() or not item.is_file():
            raise ValueError(f"asset directory must contain only regular files: {item.name}")
        if not pattern.fullmatch(item.name):
            raise ValueError(f"non-canonical payload filename: {item.name}")
        payloads.append({
            "name": item.name,
            "size": item.stat().st_size,
            "sha256": sha256(item),
        })

    if not payloads:
        raise ValueError("at least one payload asset is required")

    manifest_name = f"{slug}-manifest-v{version}-windows-x64.json"
    checksums_name = f"{slug}-checksums-v{version}-windows-x64.txt"
    checksums_text = "".join(
        f"{entry['sha256']}  {entry['name']}\n"
        for entry in sorted(payloads, key=lambda item: item["name"])
    )
    manifest = {
        "schemaVersion": 1,
        "version": version,
        "checksums": checksums_name,
        "assets": payloads,
    }
    (root / checksums_name).write_text(checksums_text, encoding="utf-8", newline="\n")
    (root / manifest_name).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest_name, checksums_name, manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", required=True)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    try:
        manifest, checksums, data = create_manifest(args.assets_dir, args.slug, args.version)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1
    print(f"Manifest created: {manifest}")
    print(f"Checksums created: {checksums}")
    print(f"Payload assets: {len(data['assets'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
