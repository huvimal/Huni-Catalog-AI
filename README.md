# Huni Catalog AI

Local product catalog enrichment and human review prototype by Huni. Import a CSV,
extract supported product attributes, flag possible duplicates, review saved drafts,
and export approved records with an audit trail.

Read the [case study](CASE_STUDY.md) for the problem, review workflow and validation scope.
Vietnamese publication steps: [GitHub, LinkedIn and Upwork](HUONG_DAN_DANG_DU_AN.md).

## Quick start (Windows PowerShell, Python 3.11+)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8507
```

Open http://127.0.0.1:8507. Follow [HUONG_DAN.md](HUONG_DAN.md) for the complete
Vietnamese walkthrough and expected results.

## Pipeline

```mermaid
flowchart LR
    CSV[CSV and optional image] --> DB[SQLite local queue]
    DB --> RULES[Offline rules baseline]
    DB --> AI[Explicit Groq request]
    RULES --> E[Evidence validation]
    AI --> E
    E --> D[Saved editable draft]
    D --> H[Human source and duplicate review]
    H --> A[Version-bound approval]
    A --> ZIP[Catalog CSV and audit JSON]
    D -->|any edit| H
```

## Implemented

- UTF-8 CSV ingestion with SKU uniqueness, input limits and idempotent reimport.
- Four extracted attributes: brand, color, material, size; provisional category label.
- Text evidence must quote an attribute value present in the source, with conservative
  color/material normalization. Unsupported attributes are removed and flagged.
- Optional one-image multimodal Groq extraction. Image claims require human verification;
  the system cannot prove their visual correctness. No automatic provider calls/retries.
- Editable drafts, source/evidence and extraction history in SQLite. Source/image changes,
  new results, edits or provider errors invalidate approval. Stale revisions cannot overwrite edits.
- Title-similarity duplicate candidates and byte-identical image groups. No automatic merges.
  Different sizes/colors may be legitimate variants. Reviewer records their decision in a note.
- Resume pending jobs after restart; completed jobs skipped, errors retried only explicitly.
- Token usage and latency captured when provided. Optional cost estimate uses user-entered rates.
- Approved-only ZIP containing formula-escaped CSV and review/extraction audit JSON.
- Descriptions composed deterministically from reviewed attributes, without additional marketing claims.

## Offline versus AI

The offline baseline reads explicit labels such as `Màu: đen` using rules. It is **not AI**.
The live adapter calls Groq with a user-selected model, default `qwen/qwen3.8-27b`.
Only the selected product text and attached image are sent. Models, permissions and pricing
can change; consult [Groq vision documentation](https://console.groq.com/docs/vision).
Never commit API keys, private products, exports, screenshots with secrets, or the SQLite DB.

## Evaluation

```powershell
.\.venv\Scripts\python.exe evaluate.py --mode local --limit 12 --output reports/local-v1.json
```

The 12 hand-authored synthetic text fixtures exercise canonicalization, missing fields,
a prompt-injection-shaped input and near-duplicate variants. References were authored alongside
the fixtures. They are not an independent held-out benchmark. Category, duplicate recall,
image extraction accuracy and customer outcomes are **not** measured by this script.
Local perfect fixture scores do not establish real AI quality.

For a small live text-only check, enter a key locally and choose a new report filename:

```powershell
$catalogKey = Read-Host "Groq API key" -AsSecureString
$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', $catalogKey).Password
.\.venv\Scripts\python.exe evaluate.py --mode live --limit 3 --output reports/live-v1.json
Remove-Item Env:GROQ_API_KEY
```

The evaluator saves a checkpoint after each case, stops after a provider error, reports coverage,
and includes failed cases in the processed exact-record denominator. Exit 0 means no request/schema
error in processed cases, **not** that all attributes match or all 12 cases were evaluated.
It refuses to overwrite existing reports. It does not resume evaluation reports; use the persistent
worker for resumable enrichment, and choose a new evaluation output file for each run.

## Persistent worker

Import via the app first, then run from this directory:

```powershell
.\.venv\Scripts\python.exe worker.py --mode local --limit 3
# Live uses GROQ_API_KEY and processes only pending records:
.\.venv\Scripts\python.exe worker.py --mode live --limit 3
# Explicitly include error records after resolving the cause:
.\.venv\Scripts\python.exe worker.py --mode live --limit 3 --retry-errors
```

Run one worker at a time. There is no distributed job lease. Optimistic revisions reject stale
writes but do not prevent duplicate external API requests from concurrent workers.

## Project layout

- `catalog.py`: schema, CSV parsing, evidence, canonicalization, duplicate candidates, CSV safety.
- `provider.py`: image validation and single-request Groq adapter.
- `store.py`: persistent drafts, approval, audit, ZIP export.
- `worker.py`: bounded restartable queue processing.
- `app.py`: Streamlit review interface.
- `data/`: synthetic input CSV and reference attributes.
- `evaluate.py`: separately labeled rule/live fixture evaluation.
- `tests/`: core, provider-mock, persistence and Streamlit smoke tests.

## Limits and next milestones

This is a single-user local prototype, not a deployed SaaS. Reviewer aliases are not authenticated
identities, the local audit is not tamper-proof, and manual edits rely on honest source review.
Do not publicly host the app with its shared local database. No inventory, pricing, Shopify writeback,
image embedding similarity, per-attribute confidence calibration, or automatic duplicate resolution.
Input instructions are treated as data but this is not a demonstrated prompt-injection defense.

Before strong portfolio claims: collect diverse permitted product data with independent labels,
freeze a held-out set, score multimodal extraction and duplicate detection separately, record latency
and cost, and document failures. The current fixtures only demonstrate the workflow.
