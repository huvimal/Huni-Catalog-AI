import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class AppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, {'CATALOG_DB': str(Path(self.temp.name) / 'test.sqlite3')})
        self.env.start()
        self.addCleanup(self.env.stop)

    def click(self, app, label):
        next(button for button in app.button if button.label == label).click().run()
        self.assertFalse(app.exception)

    def test_initial_screen_and_demo_batch(self):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
        self.assertFalse(app.exception)
        self.click(app, 'Nạp 12 sản phẩm mẫu')
        self.assertTrue(app.selectbox)
        self.click(app, 'Chạy quy tắc cho hàng đợi')
        self.assertTrue(any(form.value for form in app.text_input if form.label == 'brand'))

    def test_live_disabled_without_consent(self):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
        self.click(app, 'Nạp 12 sản phẩm mẫu')
        button = next(b for b in app.button if b.label == 'Trích xuất bằng AI — SKU này')
        self.assertTrue(button.disabled)

    def test_edit_approve_export_then_edit_revokes(self):
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
        self.click(app, 'Nạp 12 sản phẩm mẫu')
        self.click(app, 'Trích xuất bằng quy tắc — SKU này')
        next(s for s in app.selectbox if s.label == 'category (tùy chọn)').select('apparel')
        self.click(app, 'Lưu bản nháp — hủy duyệt cũ')
        next(t for t in app.text_input if t.label == 'Tên / bí danh người duyệt').set_value('UI Tester')
        next(t for t in app.text_input if t.label.startswith('Ghi chú đối chiếu')).set_value('Source and duplicate candidates checked')
        next(c for c in app.checkbox if c.label.startswith('Tôi đã lưu thay đổi')).check()
        self.click(app, 'Duyệt bản đã lưu')
        from store import Store
        db = Store(os.environ['CATALOG_DB'])
        self.assertEqual(db.get('P001')['status'], 'approved')
        self.assertTrue(db.export())
        next(t for t in app.text_input if t.label == 'color').set_value('white')
        self.click(app, 'Lưu bản nháp — hủy duyệt cũ')
        self.assertEqual(db.get('P001')['status'], 'review')
        with self.assertRaises(ValueError):
            db.export()

    def test_live_failure_updates_visible_status(self):
        from provider import ProviderError
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
        self.click(app, 'Nạp 12 sản phẩm mẫu')
        next(t for t in app.text_input if t.label == 'Groq API key').set_value('fake-test-key').run()
        next(c for c in app.checkbox if c.label.startswith('Tôi được phép gửi')).check().run()
        with patch('provider.extract', side_effect=ProviderError('Groq HTTP 429. Test quota.')) as fake:
            self.click(app, 'Trích xuất bằng AI — SKU này')
        self.assertEqual(fake.call_count, 1)
        self.assertTrue(any('429' in error.value for error in app.error))
        from store import Store
        self.assertEqual(Store(os.environ['CATALOG_DB']).get('P001')['status'], 'error')

