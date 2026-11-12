"""Persistent queue: completed rows skipped; failed rows require explicit retry."""
import argparse
from catalog import local_extract
from provider import extract, ProviderError, MODEL
from store import Store


def process(store, mode, limit=3, retry_errors=False, key='', model=MODEL):
    states = {'pending', 'error'} if retry_errors else {'pending'}
    selected = [row for row in store.rows() if row['status'] in states][:limit]
    summary = {'selected': len(selected), 'succeeded': 0, 'failed': 0}
    for row in selected:
        try:
            if mode == 'local':
                draft, issues, evidence = local_extract(row['source'])
                metadata = {'mode': 'local_rules', 'model': None}
            else:
                draft, issues, evidence, metadata = extract(row['source'], key, model, row['image'])
                metadata['mode'] = 'live'
            store.result(row['sku'], row['revision'], draft, issues, evidence, metadata)
            summary['succeeded'] += 1
        except ProviderError as error:
            store.failed(row['sku'], row['revision'], error)
            summary['failed'] += 1
            # Stop after provider failure, avoiding repeated quota/credential failures.
            break
    return summary


if __name__ == '__main__':
    import os
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['local', 'live'], default='local')
    parser.add_argument('--limit', type=int, choices=range(1, 21), default=3)
    parser.add_argument('--retry-errors', action='store_true')
    parser.add_argument('--model', default=MODEL)
    parser.add_argument('--db', default='private/catalog.sqlite3')
    args = parser.parse_args()
    if args.mode == 'live' and not os.environ.get('GROQ_API_KEY', '').strip():
        parser.error('Cần đặt GROQ_API_KEY trước khi chạy live.')
    report = process(Store(args.db), args.mode, args.limit, args.retry_errors,
                     os.environ.get('GROQ_API_KEY', ''), args.model)
    print(json.dumps(report))
    raise SystemExit(1 if report['failed'] else 0)
