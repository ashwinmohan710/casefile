"""Compare OpenSearch with the reference reading, rule by rule: python -m casefile.crosscheck"""

import json
import sys

from . import reference, rules, store
from .sources import DATA


def main() -> None:
    cases = json.loads((DATA / "cases.json").read_text())
    events, keys = [], []
    for case in cases:
        for n, event in enumerate(case["events"]):
            events.append(event)
            keys.append((case["id"], n))
    texts, compiled = [], []
    for path in sorted((DATA / "sigma/rules/windows/process_creation").rglob("*.yml")):
        try:
            compiled.append(rules.compile_rule(path.read_text()))
            texts.append(path.read_text())
        except rules.RuleError:
            continue
    found = store.matches(store.client(), [r.query for r in compiled])
    different, unchecked = [], 0
    for rule, text, hits in zip(compiled, texts, found, strict=True):
        try:
            expected = {keys[i] for i in reference.matching(text, events)}
        except NotImplementedError:
            unchecked += 1
            continue
        if expected != set(hits):
            different.append((rule.title, len(expected), len(hits)))
    print(f"{len(compiled)} rules, {len(different)} disagree, {unchecked} not checked")
    for title, expected, found_count in different[:15]:
        print(f"  {title}: expected {expected}, search found {found_count}")
    sys.exit(1 if different else 0)


if __name__ == "__main__":
    main()
