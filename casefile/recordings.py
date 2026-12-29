"""Read each recording into process events, with the ATT&CK techniques it was recorded for."""

import json
import zipfile
from collections import Counter
from pathlib import Path

import yaml

KEEP = (
    "Image",
    "CommandLine",
    "ParentImage",
    "ParentCommandLine",
    "User",
    "OriginalFileName",
    "IntegrityLevel",
    "CurrentDirectory",
    "Description",
    "Product",
    "Company",
    "Hashes",
    "LogonId",
    "ProcessGuid",
    "ParentProcessGuid",
)


def labels(metadata_dir: Path) -> dict[str, dict]:
    """Map each recording's file name to its title, description and technique ids."""
    found = {}
    for path in sorted(metadata_dir.glob("*.yaml")):
        meta = yaml.safe_load(path.read_text())
        techniques = sorted(
            {
                m["technique"] + (f".{m['sub-technique']}" if m.get("sub-technique") else "")
                for m in meta.get("attack_mappings") or []
                if m.get("technique")
            }
        )
        for file in meta.get("files") or []:
            found[file["link"].rsplit("/", 1)[-1]] = {
                "title": meta["title"],
                "description": " ".join((meta.get("description") or "").split()),
                "techniques": techniques,
            }
    return found


def process_events(lines) -> list[dict]:
    """Sysmon process creations, each with a count of what that process went on to do."""
    created, activity = [], Counter()
    for raw in lines:
        if b"Sysmon" not in raw:
            continue
        event = json.loads(raw)
        if "Sysmon" not in event.get("Channel", ""):
            continue
        kind = event.get("EventID")
        if kind == 1:
            row = {key: event[key] for key in KEEP if event.get(key)}
            row["time"] = event.get("UtcTime") or event.get("EventTime", "")
            row["host"] = event.get("Hostname") or event.get("Computer") or event.get("host", "")
            created.append(row)
        elif kind in (3, 11, 13):
            activity[(event.get("ProcessGuid"), kind)] += 1
    for row in created:
        guid = row.get("ProcessGuid")
        row["connections"] = activity[(guid, 3)]
        row["files_written"] = activity[(guid, 11)]
        row["registry_writes"] = activity[(guid, 13)]
    return sorted(created, key=lambda r: r["time"])


def load(root: Path) -> list[dict]:
    meta = labels(root / "datasets/atomic/_metadata")
    cases = []
    for archive in sorted((root / "datasets/atomic/windows").glob("*/host/*.zip")):
        label = meta.get(archive.name)
        if not label or any(c["id"] == archive.stem for c in cases):
            continue
        with zipfile.ZipFile(archive) as bundle:
            events = []
            for name in bundle.namelist():
                if name.endswith(".json"):
                    with bundle.open(name) as handle:
                        events += process_events(handle)
        if events:
            tactic = archive.parts[-3].replace("_", " ")
            cases.append({"id": archive.stem, "tactic": tactic, **label, "events": events})
    return cases
