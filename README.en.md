# langgraph-data-pipeline

[![tests](https://github.com/YannickAit/langgraph-data-pipeline/actions/workflows/tests.yml/badge.svg)](https://github.com/YannickAit/langgraph-data-pipeline/actions/workflows/tests.yml) · [Version française](README.md)

Cleans a messy CSV and loads it into a database, using AI agents that stay under control:
**the AI proposes** a cleaning plan, **plain code checks it**, and **a human approves** before anything is written.

Python · LangGraph · Gemini · Pydantic · pandas · SQLAlchemy

```mermaid
flowchart LR
    CSV --> profile --> analysis_agent --> cleaning_agent --> check
    check -- "errors (3 attempts max)" --> cleaning_agent
    check -- OK --> approval{human approval}
    check -- "3 failures" --> stop
    approval -- yes --> load --> DB[(Database)]
    approval -- no --> stop
```

Code, comments and console output are in French; node names are translated in this diagram.

## A real run

The AI strips "kg" from the values but drops the unit from the column name. The code rejects the
plan ("unit 'kg' is lost: 'poids' must end with '_kg'") and the AI fixes it:

```text
[agent_nettoyage]
[verifier]
  - L'unité 'kg' est perdue : 'poids' doit finir par '_kg'.
[agent_nettoyage]
[verifier]

Plan proposé :
  Poids -> poids_kg (decimal, retire 'kg', vide si ['inconnu'])
```

## Results

Evaluated on 10 tricky CSV files (ambiguous dates, mixed units, postal codes with leading zeros,
an instruction hidden in a cell...) with `gemini-3.5-flash-lite`:

| Version | Score | What changed |
|---|---|---|
| 1 | 9/10 | mixed kg and lb: a wrong plan passed the check |
| 2 | 10/10 | lb are converted to kg by code, not by the AI |

Per-case details are in [resultats.md](resultats.md) (in French).

## Run it

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python pipeline.py patients.csv
```

On Windows, use `.venv\Scripts\python` instead of `.venv/bin/python`, and `copy` instead of `cp`.
Put a key from [aistudio.google.com/apikey](https://aistudio.google.com/apikey) in `.env`.
Answer `oui` to approve the plan. The result is written to `resultat.db` (SQLite).

| Command | Purpose |
|---|---|
| `python pipeline.py file.csv` | clean a file, ask for approval, load it |
| `python evaluer.py` | run the 10 cases in `cas/` and compute the score |
| `python -m pytest` | test the code without a key: the AI is replaced by a fake model |

## Design choices

- **The AI never executes anything.** It fills in a plan with a fixed format (Pydantic) and a short list of operations.
- **A value that cannot be converted is an error**, sent back to the AI so it can fix its plan.
- **Code does the maths**: the lb to kg factor is a constant, not an AI answer.
- **LangGraph** handles the correction loop and the pause for human approval.

## Limitations

- The 10 cases were used to improve the pipeline, so the score guarantees nothing on unseen files.
- The AI can still wrongly declare a real value as "missing". Only the human approval step catches it.
- PostgreSQL is planned through `DATABASE_URL` but has not been tested yet.
- Sample values from the CSV are sent to the API: do not use real personal data.
  All data in this repository is fictional.
