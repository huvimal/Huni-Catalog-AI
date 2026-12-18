import csv
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from urllib.error import HTTPError

from catalog import read_csv, local_extract, validate_extraction, duplicate_candidates, identical_images, safe_csv
from provider import extract, ProviderError, prepare_image
from store import Store
from worker import process

PRODUCT = {'sku': 'A1', 'title': 'Áo Huni', 'description': 'Thương hiệu: Huni; Màu: đen; Size: M'}


class CatalogTests(unittest.TestCase):
    def test_missing_attributes_stay_null(self):
        draft, _, _ = local_extract(PRODUCT)
        self.assertEqual(draft['color'], 'black')
        self.assertEqual(draft['size'], 'M')
        self.assertIsNone(draft['material'])

    def test_false_evidence_removed(self):
        draft, issues, _ = validate_extraction({'material': {'value': 'silk', 'quote': 'silk'}}, PRODUCT)
        self.assertIsNone(draft['material'])
        self.assertTrue(issues)

    def test_supported_quote_cannot_justify_different_value(self):
        draft, _, _ = validate_extraction({'color': {'value': 'red', 'quote': 'đen'}}, PRODUCT)
        self.assertIsNone(draft['color'])

    def test_partial_word_not_evidence(self):
        draft, _, _ = validate_extraction({'material': {'value': 'da', 'quote': 'da'}},
                                         {**PRODUCT, 'description': 'data'})
        self.assertIsNone(draft['material'])

    def test_image_requires_actual_image(self):
        draft, _, _ = validate_extraction({'color': {'value': 'red', 'quote': 'red object', 'source': 'image'}}, PRODUCT)
        self.assertIsNone(draft['color'])

    def test_image_claims_are_flagged(self):
        draft, issues, _ = validate_extraction({'color': {'value': 'red', 'quote': 'red object', 'source': 'image'}}, PRODUCT, True)
        self.assertEqual(draft['color'], 'red')
        self.assertTrue(issues)

    def test_ambiguous_rule_attribute_abstains(self):
        draft, _, _ = local_extract({**PRODUCT, 'description': 'Màu: đỏ; Màu: đen'})
        self.assertIsNone(draft['color'])

    def test_unicode_decomposed_color(self):
        import unicodedata
        # Imported CSV normalizes NFC before extraction.
        data = ('sku,title,description\nA1,Áo,' + unicodedata.normalize('NFD', 'Màu: đen')).encode()
        normalized, _, _ = local_extract(read_csv(data)[0])
        self.assertEqual(normalized['color'], 'black')

    def test_duplicate_sku_case_insensitive(self):
        with self.assertRaises(ValueError):
            read_csv(b'sku,title,description\nA1,x,y\na1,x,y')

    def test_wrong_csv_shape_rejected(self):
        for text in ['sku,title,description\nA1,x', 'sku,title,description\nA1,x,y,z', 'sku,title\nA1,x']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_csv(text.encode())

    def test_empty_and_unsafe_sku_rejected(self):
        for text in ['sku,title,description\n', 'sku,title,description\n../x,title,desc']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_csv(text.encode())

    def test_variant_candidates_not_merged(self):
        sources = [PRODUCT, {**PRODUCT, 'sku': 'A2', 'title': 'Áo Huni L'}]
        matches = duplicate_candidates(sources, .5)
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(sources), 2)

    def test_identical_images(self):
        self.assertEqual(len(identical_images([{'sku': 'A', 'image': b'x'}, {'sku': 'B', 'image': b'x'}])), 1)

    def test_formula_export_is_escaped(self):
        for value in ['=SUM(A1)', '  +cmd', '@x', '\tformula']:
            parsed = list(csv.DictReader(io.StringIO(safe_csv([{'x': value}], ['x']).decode('utf-8-sig'))))
            self.assertTrue(parsed[0]['x'].startswith("'"))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'db.sqlite3'
        self.store = Store(self.path)
        self.store.import_rows([PRODUCT])

    def review(self):
        process(self.store, 'local', 1)
        return self.store.get('A1')

    def approve(self):
        row = self.review()
        self.store.approve('A1', row['revision'], 'Tester', 'Checked source and variants', True)

    def test_resume_does_not_overwrite_completed(self):
        first = process(self.store, 'local', 1)
        second = process(Store(self.path), 'local', 1)
        self.assertEqual(first['succeeded'], 1)
        self.assertEqual(second['selected'], 0)

    def test_import_same_is_idempotent(self):
        self.approve()
        result = self.store.import_rows([PRODUCT])
        self.assertEqual(result['unchanged'], 1)
        self.assertEqual(self.store.get('A1')['status'], 'approved')

    def test_source_change_revokes_and_removes_image(self):
        self.store.attach('A1', b'fake bytes')
        self.approve()
        self.store.import_rows([{**PRODUCT, 'description': 'Changed'}])
        row = self.store.get('A1')
        self.assertEqual(row['status'], 'pending')
        self.assertIsNone(row['approval'])
        self.assertIsNone(row['image'])

    def test_edit_revokes_approval(self):
        self.approve()
        row = self.store.get('A1')
        self.store.save('A1', row['revision'], {**row['draft'], 'color': 'white'})
        self.assertIsNone(self.store.get('A1')['approval'])
        with self.assertRaises(ValueError):
            self.store.export()

    def test_stale_result_cannot_overwrite(self):
        row = self.review()
        self.store.save('A1', row['revision'], row['draft'])
        with self.assertRaises(ValueError):
            self.store.result('A1', row['revision'], {}, [], {}, {})

    def test_approval_requires_checks(self):
        row = self.review()
        for reviewer, note, checked in [('', 'x', True), ('x', '', True), ('x', 'x', False)]:
            with self.subTest(reviewer=reviewer, note=note), self.assertRaises(ValueError):
                self.store.approve('A1', row['revision'], reviewer, note, checked)

    def test_export_excludes_pending_and_has_audit(self):
        self.store.import_rows([{**PRODUCT, 'sku': 'A2'}])
        self.approve()
        with zipfile.ZipFile(io.BytesIO(self.store.export())) as archive:
            rows = list(csv.DictReader(io.StringIO(archive.read('catalog.csv').decode('utf-8-sig'))))
            self.assertEqual([r['sku'] for r in rows], ['A1'])
            audit = json.loads(archive.read('audit.json'))
            self.assertTrue(audit['records'][0]['approval']['draft_hash'])
            self.assertTrue(audit['events'])

    def test_provider_failure_revokes_and_retry_explicit(self):
        self.approve()
        row = self.store.get('A1')
        self.store.failed('A1', row['revision'], 'Groq HTTP 429')
        self.assertIsNone(self.store.get('A1')['approval'])
        self.assertEqual(process(self.store, 'local', 1)['selected'], 0)
        self.assertEqual(process(self.store, 'local', 1, True)['succeeded'], 1)

    def test_revoke(self):
        self.approve()
        self.store.revoke('A1')
        self.assertEqual(self.store.get('A1')['status'], 'review')


class ProviderTests(unittest.TestCase):
    def response(self, content):
        body = {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(content)}}],
                'usage': {'prompt_tokens': 100, 'completion_tokens': 30}}
        return io.BytesIO(json.dumps(body).encode())

    def test_mocked_response_and_usage(self):
        draft, _, _, meta = extract(PRODUCT, 'test-not-real', opener=lambda *a, **k: self.response(
            {'brand': {'value': 'Huni', 'quote': 'Huni', 'source': 'text'}}))
        self.assertEqual(draft['brand'], 'huni')
        self.assertEqual(meta['prompt_tokens'], 100)

    def test_unknown_schema_keys_rejected(self):
        with self.assertRaises(ProviderError):
            extract(PRODUCT, 'test-not-real', opener=lambda *a, **k: self.response({'unexpected': 'x'}))

    def test_error_does_not_echo_secret_or_body(self):
        def fail(*args, **kwargs):
            raise HTTPError('https://example.test', 429, 'sensitive body', {}, io.BytesIO(b'secret'))
        with self.assertRaises(ProviderError) as context:
            extract(PRODUCT, 'private-api-key', opener=fail)
        self.assertIn('429', str(context.exception))
        self.assertNotIn('private-api-key', str(context.exception))
        self.assertNotIn('sensitive', str(context.exception))

    def test_bad_image_rejected(self):
        with self.assertRaises(ValueError):
            prepare_image(b'not an image')


if __name__ == '__main__':
    unittest.main()
