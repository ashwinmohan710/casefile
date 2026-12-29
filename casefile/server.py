"""Web API and the built investigation desk."""

import json
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from opensearchpy.exceptions import OpenSearchException
from pydantic import BaseModel, Field

from . import rules, store
from .sources import DATA

app = FastAPI(title="Casefile")


@lru_cache(maxsize=1)
def files() -> tuple[dict, dict, dict]:
    cases = {c["id"]: c for c in json.loads((DATA / "cases.json").read_text())}
    alerts = json.loads((DATA / "alerts.json").read_text())
    summary = json.loads((DATA / "summary.json").read_text())
    return cases, alerts, summary


def verdict(case: dict, alerts: list[dict]) -> str:
    if any(rules.same_technique(a["techniques"], case["techniques"]) for a in alerts):
        return "caught"
    return "off-target" if alerts else "missed"


@app.get("/api/cases")
def list_cases() -> dict:
    cases, alerts, summary = files()
    rows = [
        {
            "id": c["id"],
            "title": c["title"],
            "tactic": c["tactic"],
            "techniques": c["techniques"],
            "processes": len(c["events"]),
            "rules_fired": len(alerts.get(c["id"], [])),
            "verdict": verdict(c, alerts.get(c["id"], [])),
        }
        for c in cases.values()
    ]
    return {"summary": summary, "cases": rows}


@app.get("/api/cases/{case_id}")
def one_case(case_id: str) -> dict:
    cases, alerts, _ = files()
    if case_id not in cases:
        raise HTTPException(404, "no such recording")
    case = cases[case_id]
    fired = [
        a | {"on_target": rules.same_technique(a["techniques"], case["techniques"])}
        for a in alerts.get(case_id, [])
    ]
    return case | {"alerts": fired}


class Hunt(BaseModel):
    rule: str = Field(min_length=10, max_length=6000)


@app.post("/api/hunt")
def hunt(body: Hunt) -> dict:
    cases, _, _ = files()
    try:
        rule = rules.compile_rule(body.rule)
        found = store.matches(store.client(), [rule.query])[0]
    except rules.RuleError as error:
        raise HTTPException(422, str(error)[:300]) from error
    except OpenSearchException as error:
        raise HTTPException(503, "The search engine is not reachable.") from error
    hits: dict[str, list[int]] = {}
    for case_id, n in found:
        hits.setdefault(case_id, []).append(n)
    targets = [c["id"] for c in cases.values() if rules.same_technique(rule.techniques, c["techniques"])]
    return {
        "title": rule.title,
        "query": rule.query,
        "techniques": rule.techniques,
        "targets": len(targets),
        "caught": sum(t in hits for t in targets),
        "missed": [t for t in targets if t not in hits],
        "other": sum(c not in targets for c in hits),
        "hits": [
            {"id": c, "title": cases[c]["title"], "events": sorted(n), "target": c in targets}
            for c, n in sorted(hits.items(), key=lambda item: (item[0] not in targets, item[0]))
        ],
    }


if (DATA.parent / "web" / "dist").exists():
    app.mount("/", StaticFiles(directory=DATA.parent / "web" / "dist", html=True), name="web")
