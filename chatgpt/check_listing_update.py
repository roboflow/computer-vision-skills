"""Check a listing-only update against local copies of published and pending ZIPs."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from validate import SEMVER


def snapshot(path):
    # Compare contents, ignoring archive order, compression and timestamps.
    with ZipFile(path) as archive:
        files = [info for info in archive.infolist() if not info.is_dir()]
        if len(files) != len({f.filename for f in files}):
            raise ValueError("Duplicate package entries")
        if sum(f.file_size for f in files) > 64 * 1024 * 1024:
            raise ValueError("Package exceeds the 64 MiB comparison limit")
        manifest = json.loads(archive.read("plugin.json"))
        version = manifest.pop("version")
        if not isinstance(version, str) or not SEMVER.fullmatch(version):
            raise ValueError("Expected a numeric major.minor.patch version")
        connection = json.loads(archive.read("mcp.json"))
        if not connection["mcpServers"]["roboflow"]["url"]:
            raise ValueError("Missing Roboflow server URL")
        payload = {f.filename: hashlib.sha256(archive.read(f)).digest()
                   for f in files if f.filename not in {"plugin.json", "mcp.json"}}
    extension = manifest["extensions"]["com.openai"]
    # Only copy, release notes and the version can change in this release path.
    manifest.pop("description", None)
    extension.get("publication", {}).pop("release_notes", None)
    for field in ("shortDescription", "longDescription", "defaultPrompt"):
        extension["interface"].pop(field, None)
    return tuple(map(int, version.split("."))), manifest, connection, payload


def compare(published, candidate, pending=None):
    version, metadata, connection, payload = snapshot(candidate)
    issues = []
    references = [("published", published)]
    if pending is not None:
        references.append(("pending", pending))
    for label, path in references:
        old, fields, server, files = snapshot(path)
        if version <= old:
            issues.append(f"{label}: use a newer version than {'.'.join(map(str, old))}")
        if fields != metadata:
            issues.append(f"{label}: non-copy manifest fields changed")
        if connection != server:
            issues.append(f"{label}: MCP configuration changed")
        changed = {key for key in payload.keys() | files.keys() if payload.get(key) != files.get(key)}
        skills = sum(key.startswith("skills/") for key in changed)
        if skills:
            issues.append(f"{label}: {skills} bundled skill files differ")
        if len(changed) > skills:
            issues.append(f"{label}: {len(changed) - skills} other package files differ")
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("published", type=Path)
    parser.add_argument("candidate", type=Path)
    draft = parser.add_mutually_exclusive_group(required=True)
    draft.add_argument("--pending", type=Path)
    draft.add_argument("--no-pending", action="store_true")
    args = parser.parse_args()
    try:
        findings = compare(args.published, args.candidate, args.pending)
    except (OSError, BadZipFile, ValueError, TypeError, AttributeError, KeyError, RuntimeError):
        parser.error("Cannot read package. Check ZIP integrity, size and root manifests.")
    for issue in findings:
        print(issue)
    if findings:
        raise SystemExit(1)
    print("Listing-only comparison passed. Verify copy and release notes separately.")
