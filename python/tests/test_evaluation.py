import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import evaluate
from provider import ProviderError


class EvaluationTests(unittest.TestCase):
    def test_local_full_fixture_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'report.json'
            with patch('sys.argv', ['evaluate.py', '--limit', '12', '--output', str(output)]), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(evaluate.main(), 0)
            report = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(report['mode'], 'local')
            self.assertTrue(report['complete_dataset'])
            self.assertEqual(report['exact_records'], 12)
            self.assertEqual(report['attribute_metrics']['brand']['false_fills'], 0)
            self.assertIn('code_hash', report)

    def test_provider_failure_remains_in_denominator_and_stops(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'report.json'
            with patch('sys.argv', ['evaluate.py', '--mode', 'live', '--output', str(output)]), \
                 patch.dict(os.environ, {'GROQ_API_KEY': 'fake-test-key'}), \
                 patch('evaluate.extract', side_effect=ProviderError('Groq HTTP 429')) as fake, \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(evaluate.main(), 1)
            report = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(fake.call_count, 1)
            self.assertEqual(report['processed'], 1)
            self.assertEqual(report['errors'], 1)
            self.assertFalse(report['complete_dataset'])
            self.assertEqual(report['exact_rate_processed_including_errors'], 0)
            self.assertEqual(report['attribute_metrics']['brand']['accuracy'], 0)

    def test_report_overwrite_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'report.json'
            output.write_text('prior report', encoding='utf-8')
            with patch('sys.argv', ['evaluate.py', '--output', str(output)]), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as context:
                evaluate.main()
            self.assertEqual(context.exception.code, 2)
            self.assertEqual(output.read_text(encoding='utf-8'), 'prior report')
