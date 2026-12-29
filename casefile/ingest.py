"""Fetch, index, and run every public rule over every recording: python -m casefile.ingest"""

import json
from collections import defaultdict

from . import recordings, rules, store
from .sources import DATA, fetch


def coverage(cases: list[dict], alerts: dict) -> dict:
    labelled = [c for c in cases if c["techniques"]]
    any_alert = sum(bool(alerts.get(c["id"])) for c in cases)
    right = sum(
        any(rules.same_technique(a["techniques"], c["techniques"]) for a in alerts.get(c["id"], []))
        for c in labelled
    )
    return {"recordings": len(cases), "any_alert": any_alert, "labelled": len(labelled), "right": right}


def main() -> None:
    fetch()
    cases = recordings.load(DATA / "recordings")
    es = store.client()
    total = store.reindex(es, cases)
    compiled, failed = rules.load_folder(DATA / "sigma/rules/windows/process_creation")
    alerts = defaultdict(list)
    for rule, found in zip(compiled, store.matches(es, [r.query for r in compiled]), strict=True):
        by_case = defaultdict(list)
        for case, n in found:
            by_case[case].append(n)
        for case, events in by_case.items():
            alerts[case].append(
                {
                    "rule": rule.id,
                    "title": rule.title,
                    "level": rule.level,
                    "techniques": rule.techniques,
                    "events": sorted(events),
                }
            )
    summary = coverage(cases, alerts) | {"events": total, "rules": len(compiled), "rules_skipped": failed}
    (DATA / "cases.json").write_text(json.dumps(cases))
    (DATA / "alerts.json").write_text(json.dumps(alerts))
    (DATA / "summary.json").write_text(json.dumps(summary))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
