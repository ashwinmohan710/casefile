"""Turn Sigma rules into OpenSearch queries."""

import re
from dataclasses import dataclass
from pathlib import Path

from sigma.backends.opensearch import OpensearchLuceneBackend
from sigma.rule import SigmaRule


@dataclass
class Rule:
    id: str
    title: str
    level: str
    techniques: list[str]
    query: str


class RuleError(ValueError):
    pass


def compile_rule(text: str) -> Rule:
    try:
        parsed = SigmaRule.from_yaml(text)
        if parsed.logsource.category != "process_creation":
            raise RuleError("Only process_creation rules can run here (set logsource category).")
        if re.search(r"\|re\b", text):
            # Lucene's regular expressions differ from Sigma's and would silently match the wrong things.
            raise RuleError("Regular expression matches (|re) are not supported here.")
        queries = OpensearchLuceneBackend().convert_rule(parsed)
    except RuleError:
        raise
    except Exception as error:  # pySigma raises many types for bad input
        raise RuleError(str(error) or type(error).__name__) from error
    techniques = [
        tag.name.upper() for tag in parsed.tags if tag.namespace == "attack" and tag.name[:1] == "t"
    ]
    return Rule(
        id=str(parsed.id or parsed.title),
        title=parsed.title,
        level=str(parsed.level) if parsed.level else "medium",
        techniques=[t for t in techniques if t[1:2].isdigit()],
        query=" OR ".join(f"({q})" for q in queries),
    )


def load_folder(folder: Path) -> tuple[list[Rule], int]:
    """Every rule that converts, and how many did not."""
    rules, failed = [], 0
    for path in sorted(folder.rglob("*.yml")):
        try:
            rules.append(compile_rule(path.read_text()))
        except RuleError:
            failed += 1
    return rules, failed


def same_technique(rule_techniques: list[str], case_techniques: list[str]) -> bool:
    """Match on the parent technique, so T1053.005 and T1053 count as the same."""
    return bool({t.split(".")[0] for t in rule_techniques} & {t.split(".")[0] for t in case_techniques})
