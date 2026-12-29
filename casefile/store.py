"""The OpenSearch index of process events."""

import os

from opensearchpy import OpenSearch, helpers

INDEX = "process-events"

# Sigma matching ignores case, so every text field is a lowercased keyword.
SETTINGS = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "analysis": {"normalizer": {"lower": {"type": "custom", "filter": ["lowercase"]}}},
    },
    "mappings": {
        "dynamic_templates": [
            {
                "text": {
                    "match_mapping_type": "string",
                    "mapping": {"type": "keyword", "normalizer": "lower", "ignore_above": 8000},
                }
            }
        ]
    },
}


def client() -> OpenSearch:
    return OpenSearch(os.environ.get("OPENSEARCH_URL", "http://localhost:9200"), timeout=60)


def reindex(es: OpenSearch, cases: list[dict]) -> int:
    if es.indices.exists(index=INDEX):
        es.indices.delete(index=INDEX)
    es.indices.create(index=INDEX, body=SETTINGS)
    actions = [
        {"_index": INDEX, "_id": f"{case['id']}:{n}", "_source": {**event, "case": case["id"], "n": n}}
        for case in cases
        for n, event in enumerate(case["events"])
    ]
    helpers.bulk(es, actions, refresh=True)
    return len(actions)


def matches(es: OpenSearch, queries: list[str]) -> list[list[tuple[str, int]]]:
    """For each query, the (case, event number) pairs it matches."""
    results = []
    for start in range(0, len(queries), 50):
        body = []
        for query in queries[start : start + 50]:
            body.append({"index": INDEX})
            body.append(
                {
                    "size": 2000,
                    "_source": ["case", "n"],
                    "query": {"query_string": {"query": query, "analyze_wildcard": True}},
                }
            )
        for response in es.msearch(body=body)["responses"]:
            if "error" in response:
                results.append([])
                continue
            results.append([(h["_source"]["case"], h["_source"]["n"]) for h in response["hits"]["hits"]])
    return results
