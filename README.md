# Casefile

An investigation desk for recorded attacks. Open a recording, walk its process tree, pin evidence, and
see which public detection rules caught it. Then write your own Sigma rule and run it on every recording.

![A recorded attack and the rules that fired](docs/desk.png)

![The rule bench](docs/bench.png)

## Data

- Attack recordings from [OTRF Security-Datasets](https://github.com/OTRF/Security-Datasets): Windows
  Sysmon logs captured while known attack tools ran in a lab.
- Detection rules from [SigmaHQ](https://github.com/SigmaHQ/sigma).

Both are downloaded at a fixed commit and are not copied into this repository.

## What the public rules catch

99 recordings contain process events (1,434 processes). 1,147 process creation rules run against them.

| | Recordings |
| --- | --- |
| A rule for the labelled technique fired | 35 |
| Only other rules fired | 38 |
| Nothing fired | 26 |

This is not a grade for Sigma. It uses process creation events only, and many techniques mostly show up
in other logs. A rule firing for another technique is not always a false alarm either.

46 rules are left out: those using regular expressions would be translated into a different regular
expression dialect and match the wrong things, and one does not convert.

## Checking the search

A query translation that is slightly wrong fails quietly, so `python -m casefile.crosscheck` evaluates
every rule a second time in plain Python and compares the two. All 1,147 agree.

## Run it

```bash
docker compose up --build
```

Open http://localhost:8097. The first start downloads the data and runs every rule, about a minute.

## Develop

```bash
docker compose up -d opensearch
pip install -r requirements-dev.txt
python -m casefile.ingest
(cd web && npm ci && npm run build)
uvicorn casefile.server:app --port 8097
pytest
```

## Stack

Python, FastAPI, OpenSearch, pySigma, Docker, React, TypeScript.
