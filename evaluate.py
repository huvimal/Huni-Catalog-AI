"""Separate local-rule and real provider evaluation; never silently substitute fixtures."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from catalog import read_csv, local_extract, FIELDS, fingerprint
from provider import extract, MODEL, ProviderError

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['local', 'live'], default='local')
    parser.add_argument('--limit', type=int, choices=range(1, 13), default=3)
    parser.add_argument('--model', default=MODEL)
    parser.add_argument('--output')
    args = parser.parse_args()
    key = os.environ.get('GROQ_API_KEY', '')
    if args.mode == 'live' and not key.strip():
        parser.error('Cần GROQ_API_KEY.')
    output = Path(args.output or f'reports/evaluation-{args.mode}.json')
    if output.exists():
        parser.error('Report đã tồn tại. Chọn --output mới để giữ lịch sử.')
    products = read_csv((ROOT / 'data' / 'products.csv').read_bytes())
    references = json.loads((ROOT / 'data' / 'references.json').read_text(encoding='utf-8'))
    report = {'mode': args.mode, 'model': args.model if args.mode == 'live' else None,
              'created_at': datetime.now(timezone.utc).isoformat(),
              'code_hash': fingerprint({name: (ROOT / name).read_text(encoding='utf-8') for name in ('catalog.py', 'provider.py', 'evaluate.py')}),
              'dataset_hash': fingerprint({'products': products, 'references': references}),
              'scope': '12 synthetic text fixtures; no independent accuracy estimate; category and images not scored',
              'cases': [], 'dataset_cases': len(products), 'requested_cases': args.limit}
    for product in products[:args.limit]:
        result = {'sku': product['sku']}
        try:
            if args.mode == 'local':
                draft, issues, evidence = local_extract(product)
                meta = {}
            else:
                draft, issues, evidence, meta = extract(product, key, args.model)
            gold = references[product['sku']]
            differences = {f: {'expected': gold[f], 'actual': draft[f]} for f in FIELDS[:-1] if draft[f] != gold[f]}
            result.update({'draft': draft, 'issues': issues, 'metadata': meta, 'differences': differences,
                'matched_fields': 4 - len(differences), 'exact': not differences,
                'false_fills': sum(gold[f] is None and draft[f] is not None for f in FIELDS[:-1])})
        except ProviderError as error:
            result['error'] = str(error)
        report['cases'].append(result)
        # Checkpoint after every provider call, including failures.
        report['processed'] = len(report['cases'])
        report['errors'] = sum('error' in case for case in report['cases'])
        report['exact_records'] = sum(case.get('exact', False) for case in report['cases'])
        report['exact_rate_processed_including_errors'] = report['exact_records'] / report['processed']
        report['coverage'] = report['processed'] / len(products)
        report['complete_dataset'] = report['processed'] == len(products)
        report['attribute_metrics'] = {}
        for field in FIELDS[:-1]:
            correct = sum('error' not in case and case['draft'][field] == references[case['sku']][field] for case in report['cases'])
            false_fills = sum('error' not in case and references[case['sku']][field] is None and case['draft'][field] is not None for case in report['cases'])
            report['attribute_metrics'][field] = {'correct': correct, 'processed_including_errors': report['processed'],
                                                  'accuracy': correct / report['processed'], 'false_fills': false_fills}
        output.parent.mkdir(parents=True, exist_ok=True)
        checkpoint = output.with_suffix(output.suffix + '.tmp')
        checkpoint.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        checkpoint.replace(output)
        if 'error' in result:
            break
    print(json.dumps({k: v for k, v in report.items() if k != 'cases'}, ensure_ascii=False, indent=2))
    print('Report:', output)
    return 1 if report['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
