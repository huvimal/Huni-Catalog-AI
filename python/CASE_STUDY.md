# Huni Catalog AI — Product Catalog Enrichment and Review

## Problem

Product catalogs often contain inconsistent attribute names, missing information and near-duplicate
listings. Extracting fields alone is insufficient: a reviewer must be able to inspect evidence,
correct errors, distinguish product variants and export the reviewed version.

## Scope and role

Personal, AI-assisted Python project developed and manually exercised by Huni. This is a local
prototype demonstrating a workflow, not a paid client delivery or deployed multi-user service.

## Workflow

1. Import a UTF-8 CSV with stable SKU identifiers.
2. Process explicit labels using an offline rule baseline, or explicitly request Groq text/image extraction.
3. Normalize brand, color, material and size; inspect evidence and provisional category labels.
4. Examine title-similarity candidates and byte-identical image groups; record variant/duplicate decisions.
5. Edit and save a draft, then approve that exact revision.
6. Export approved records as CSV with an audit JSON file.

## Engineering decisions

- SQLite preserves pending jobs and review state across restarts. Completed records are skipped.
- Text attributes require a source quote and a supported normalization. This checks textual support,
  not whether every source statement is factually correct.
- Image-derived attributes are flagged for human inspection; no claim of automatic visual verification.
- Updating source, attaching an image, saving edits, re-extracting or recording a provider error revokes approval.
- Optimistic revision checks prevent a stale extraction result from overwriting newer saved data.
- Descriptions are composed from reviewed fields rather than generated with additional product claims.
- Duplicate candidates never automatically merge or delete SKUs.
- Live calls are explicit and bounded. Usage and latency are recorded when the provider supplies them.

## Validation evidence

At the initial local verification on 2026-11-12, 34 automated tests passed, covering parsing,
evidence checks, persistence, stale writes, approval invalidation, export, mocked provider failures,
evaluation accounting and Streamlit interaction flows.

The offline rule baseline matched the four referenced attributes on 12/12 synthetic text fixtures.
The fixtures and references were authored together and contain labels designed for that baseline.
This is a reproducible workflow check, not an independent estimate of AI accuracy.

Huni subsequently reported that the instructed manual workflow worked. The local review database
also contained live-mode extraction records at publication preparation. These are development
examples, not an independently labeled live benchmark. No live extraction accuracy percentage,
time saving or customer outcome is claimed here. Private development records are not included.

Reproduce the tests with:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe evaluate.py --mode local --limit 12 --output reports/local-new.json
```

Use a fresh report filename. Generated reports and the local database are ignored by Git.

## Limits

Single-user local storage; reviewer aliases are not authenticated identities. No distributed worker
lease, automatic catalog writeback, image embedding deduplication or independent multimodal benchmark.
The local audit is not tamper-proof. Manual edits require genuine source review.

## Next evaluation milestone

Collect diverse product records that may legally be used, label attributes and duplicate/variant
relationships independently, freeze a held-out set, and evaluate extraction and duplicate detection
separately. Report provider failures, coverage, false fills, latency and token cost alongside accuracy.
