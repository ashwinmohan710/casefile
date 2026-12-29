"""A plain Python reading of a Sigma rule, used to check the search engine gives the same answer."""

import re

from sigma.conditions import (
    ConditionAND,
    ConditionFieldEqualsValueExpression,
    ConditionNOT,
    ConditionOR,
    ConditionValueExpression,
)
from sigma.rule import SigmaRule
from sigma.types import SigmaExpansion, SigmaNull, SigmaString, SpecialChars

COMPILED: dict[tuple, re.Pattern] = {}


def pattern(value: SigmaString) -> re.Pattern:
    key = tuple(value.s)
    if key not in COMPILED:
        COMPILED[key] = build(key)
    return COMPILED[key]


def build(pieces: tuple) -> re.Pattern:
    parts = []
    for part in pieces:
        if part == SpecialChars.WILDCARD_MULTI:
            parts.append(".*")
        elif part == SpecialChars.WILDCARD_SINGLE:
            parts.append(".")
        else:
            parts.append(re.escape(str(part)))
    return re.compile("".join(parts), re.IGNORECASE | re.DOTALL)


def equals(value, actual: str) -> bool:
    if isinstance(value, SigmaExpansion):  # one field, several spellings (for example "-" or "/")
        return any(equals(v, actual) for v in value.values)
    if isinstance(value, SigmaString):
        return bool(pattern(value).fullmatch(actual))
    return actual.lower() == str(value).lower()


def holds(node, event: dict) -> bool:
    if isinstance(node, ConditionAND):
        return all(holds(child, event) for child in node.args)
    if isinstance(node, ConditionOR):
        return any(holds(child, event) for child in node.args)
    if isinstance(node, ConditionNOT):
        return not holds(node.args[0], event)
    if isinstance(node, ConditionFieldEqualsValueExpression):
        actual = event.get(node.field)
        if isinstance(node.value, SigmaNull):
            return actual is None
        if actual is None:
            return False
        return equals(node.value, str(actual))
    if isinstance(node, ConditionValueExpression):
        return any(isinstance(v, str) and pattern(node.value).search(v) for v in event.values())
    raise NotImplementedError(type(node).__name__)


def matching(text: str, events: list[dict]) -> set[int]:
    rule = SigmaRule.from_yaml(text)
    trees = [condition.parsed for condition in rule.detection.parsed_condition]
    return {n for n, event in enumerate(events) if any(holds(tree, event) for tree in trees)}
