#!/usr/bin/env python3
"""Verify that every asset file selected by prepare_html5.py reached Lime's web manifests."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import quote


def verify(web_dir: Path, report_path: Path, output_path: Path) -> int:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    asset_groups = report.get("assetManifestFiles")
    if not isinstance(asset_groups, dict) or not asset_groups:
        raise RuntimeError("Build report has no assetManifestFiles inventory.")

    manifest_names = {
        "default": "default.json",
        "songs": "songs.json",
    }
    manifests: dict[str, str] = {}
    for group, filename in manifest_names.items():
        required = asset_groups.get(group, [])
        if not isinstance(required, list):
            raise RuntimeError(f"Build report asset group '{group}' is not a list.")
        manifest_path = web_dir / "manifest" / filename
        if not manifest_path.is_file():
            raise FileNotFoundError(f"Compiled asset manifest is missing: {manifest_path}")
        manifests[group] = manifest_path.read_text(encoding="utf-8")

    missing: list[dict[str, str]] = []
    verified_counts: dict[str, int] = {}
    for group, filename in manifest_names.items():
        manifest_text = manifests[group]
        required = asset_groups.get(group, [])
        verified = 0
        for asset_path in required:
            if not isinstance(asset_path, str):
                missing.append({"group": group, "path": str(asset_path), "reason": "invalid path entry"})
                continue
            encoded_path = quote(asset_path, safe="")
            if encoded_path not in manifest_text:
                missing.append({"group": group, "path": asset_path, "reason": f"not present in manifest/{filename}"})
            else:
                verified += 1
        verified_counts[group] = verified

    result = {
        "song": report.get("song"),
        "week": report.get("week"),
        "activeCharacters": report.get("activeCharacters", []),
        "assetInventory": report.get("assetInventory", {}),
        "verifiedAssetCounts": verified_counts,
        "totalVerifiedAssets": sum(verified_counts.values()),
        "missingAssets": missing,
        "success": len(missing) == 0,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(result, ensure_ascii=False, indent=2))
    if missing:
        print(f"ERROR: {len(missing)} asset file(s) did not reach the compiled HTML5 manifest.", file=sys.stderr)
        return 1
    print(f"Verified {result['totalVerifiedAssets']} assets in the compiled HTML5 manifests.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--web-dir", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    return verify(args.web_dir.resolve(), args.report.resolve(), args.output.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
