import json

import pytest

from casefile import reference, rules
from casefile.recordings import process_events

RULE = """
title: Task created
tags: [attack.t1053.005, attack.persistence]
logsource: {category: process_creation, product: windows}
detection:
  selection:
    Image|endswith: '\\schtasks.exe'
    CommandLine|contains|windash: ' /create '
  condition: selection
"""


def test_rule_becomes_a_query_with_its_technique():
    rule = rules.compile_rule(RULE)
    assert rule.techniques == ["T1053.005"]
    assert "schtasks.exe" in rule.query


def test_regular_expression_rules_are_refused_not_mistranslated():
    with pytest.raises(rules.RuleError, match="Regular expression"):
        rules.compile_rule(RULE.replace("|endswith", "|re"))


def test_bad_input_gives_a_readable_error():
    with pytest.raises(rules.RuleError):
        rules.compile_rule("title: nothing here")


def test_parent_and_sub_technique_count_as_the_same():
    assert rules.same_technique(["T1053.005"], ["T1053"])
    assert not rules.same_technique(["T1003"], ["T1053"])


def test_reference_matcher_handles_case_and_dash_spellings():
    events = [
        {"Image": r"C:\Windows\SCHTASKS.EXE", "CommandLine": "schtasks -Create /tn x"},
        {"Image": r"C:\Windows\cmd.exe", "CommandLine": "cmd /create "},
    ]
    assert reference.matching(RULE, events) == {0}


def test_only_process_creations_are_kept_with_their_later_activity():
    def line(event_id, **extra):
        base = {"EventID": event_id, "Channel": "Microsoft-Windows-Sysmon/Operational", "ProcessGuid": "g"}
        return json.dumps(base | extra).encode()

    found = process_events([line(1, Image="a.exe", UtcTime="1"), line(3), line(3), line(11)])
    assert len(found) == 1
    assert (found[0]["connections"], found[0]["files_written"]) == (2, 1)
