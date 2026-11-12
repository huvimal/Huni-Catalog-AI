"""Local SQLite queue with version-bound approval and restartable processing."""
import io
import hashlib
import json
import sqlite3
import zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from catalog import FIELDS, ALLOWED_CATEGORIES, description, fingerprint, safe_csv


def now():
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path='private/catalog.sqlite3'):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS products (
                sku TEXT PRIMARY KEY COLLATE NOCASE, source TEXT NOT NULL, image BLOB,
                status TEXT NOT NULL DEFAULT 'pending', draft TEXT NOT NULL DEFAULT '{}',
                evidence TEXT NOT NULL DEFAULT '{}', issues TEXT NOT NULL DEFAULT '[]',
                metadata TEXT NOT NULL DEFAULT '{}', revision INTEGER NOT NULL DEFAULT 0,
                approval TEXT, error TEXT);
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, sku TEXT NOT NULL, at TEXT NOT NULL,
                action TEXT NOT NULL, details TEXT NOT NULL);
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=20)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def event(self, db, sku, action, details):
        db.execute('INSERT INTO events(sku,at,action,details) VALUES(?,?,?,?)',
                   (sku, now(), action, json.dumps(details, ensure_ascii=False)))

    def import_rows(self, rows):
        counts = {'added': 0, 'unchanged': 0, 'updated': 0}
        with self.connect() as db:
            for source in rows:
                old = db.execute('SELECT * FROM products WHERE sku=?', (source['sku'],)).fetchone()
                text = json.dumps(source, ensure_ascii=False, sort_keys=True)
                if old and old['source'] == text:
                    counts['unchanged'] += 1
                    continue
                if old:
                    db.execute("UPDATE products SET source=?,image=NULL,status='pending',draft='{}',evidence='{}',issues='[]',metadata='{}',approval=NULL,error=NULL,revision=revision+1 WHERE sku=?",
                               (text, source['sku']))
                    counts['updated'] += 1
                else:
                    db.execute('INSERT INTO products(sku,source) VALUES(?,?)', (source['sku'], text))
                    counts['added'] += 1
                self.event(db, source['sku'], 'import', {'source_hash': fingerprint(source)})
        return counts

    def rows(self):
        with self.connect() as db:
            rows = [dict(row) for row in db.execute('SELECT * FROM products ORDER BY sku')]
        for row in rows:
            for field in ('source', 'draft', 'evidence', 'issues', 'metadata', 'approval'):
                row[field] = json.loads(row[field]) if row[field] else None
        return rows

    def get(self, sku):
        return next(row for row in self.rows() if row['sku'].casefold() == sku.casefold())

    def attach(self, sku, image):
        with self.connect() as db:
            db.execute("UPDATE products SET image=?,status='pending',approval=NULL,revision=revision+1 WHERE sku=?", (image, sku))
            self.event(db, sku, 'attach_image', {'sha256': hashlib.sha256(image).hexdigest()})

    def result(self, sku, revision, draft, issues, evidence, metadata):
        with self.connect() as db:
            changed = db.execute("UPDATE products SET draft=?,issues=?,evidence=?,metadata=?,status='review',approval=NULL,error=NULL,revision=revision+1 WHERE sku=? AND revision=?",
                (json.dumps(draft), json.dumps(issues, ensure_ascii=False), json.dumps(evidence, ensure_ascii=False),
                 json.dumps(metadata), sku, revision)).rowcount
            if not changed:
                raise ValueError('Dữ liệu đã thay đổi. Hãy tải lại và thử lại.')
            self.event(db, sku, 'extraction', {'draft': draft, 'evidence': evidence, 'metadata': metadata})

    def failed(self, sku, revision, error):
        with self.connect() as db:
            changed = db.execute("UPDATE products SET status='error',error=?,approval=NULL,revision=revision+1 WHERE sku=? AND revision=?",
                                 (str(error), sku, revision)).rowcount
            if changed:
                self.event(db, sku, 'error', {'message': str(error)})

    def save(self, sku, revision, draft):
        if set(draft) != set(FIELDS):
            raise ValueError('Bản sửa cần đúng năm trường thuộc tính.')
        if any(value is not None and (not isinstance(value, str) or len(value) > 120) for value in draft.values()):
            raise ValueError('Thuộc tính cần là chuỗi tối đa 120 ký tự hoặc null.')
        if draft['category'] is not None and draft['category'] not in ALLOWED_CATEGORIES:
            raise ValueError('Nhóm sản phẩm không hợp lệ.')
        with self.connect() as db:
            changed = db.execute("UPDATE products SET draft=?,status='review',approval=NULL,revision=revision+1 WHERE sku=? AND revision=? AND status IN ('review','approved')",
                                 (json.dumps(draft, ensure_ascii=False), sku, revision)).rowcount
            if not changed:
                raise ValueError('Hãy trích xuất trước hoặc tải lại dữ liệu mới nhất.')
            self.event(db, sku, 'edit', {'draft': draft})

    def approve(self, sku, revision, reviewer, note, checked):
        if not reviewer.strip() or not note.strip() or not checked:
            raise ValueError('Cần tên người duyệt, ghi chú và xác nhận đã đối chiếu nguồn/ứng viên trùng.')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM products WHERE sku=?', (sku,)).fetchone()
            if not row or row['revision'] != revision or row['status'] != 'review':
                raise ValueError('Chỉ duyệt bản đang chờ rà soát và đúng phiên bản hiện tại.')
            draft = json.loads(row['draft'])
            if not any(draft.values()):
                raise ValueError('Không thể duyệt bản hoàn toàn trống.')
            approval = {'reviewer': reviewer.strip()[:100], 'note': note.strip()[:1000], 'at': now(),
                        'revision': revision, 'draft_hash': fingerprint(draft), 'source_hash': fingerprint(json.loads(row['source']))}
            db.execute("UPDATE products SET status='approved',approval=? WHERE sku=?", (json.dumps(approval, ensure_ascii=False), sku))
            self.event(db, sku, 'approve', approval)

    def revoke(self, sku):
        with self.connect() as db:
            db.execute("UPDATE products SET status='review',approval=NULL WHERE sku=? AND status='approved'", (sku,))
            self.event(db, sku, 'revoke', {})

    def export(self):
        with self.connect() as db:
            # One snapshot for catalog and audit even if another process is writing.
            db.execute('BEGIN')
            raw = [dict(row) for row in db.execute("SELECT * FROM products WHERE status='approved' ORDER BY sku")]
            events = [dict(row) for row in db.execute('SELECT * FROM events ORDER BY id')]
        exported, audit = [], []
        for row in raw:
            draft, approval = json.loads(row['draft']), json.loads(row['approval'])
            source = json.loads(row['source'])
            if (approval['draft_hash'] != fingerprint(draft) or approval['revision'] != row['revision']
                    or approval['source_hash'] != fingerprint(source)):
                raise ValueError('Bản duyệt không còn khớp dữ liệu.')
            exported.append({'sku': row['sku'], 'title': source['title'], **draft,
                             'description': description(draft)})
            audit.append({'sku': row['sku'], 'source': source, 'draft': draft,
                          'evidence': json.loads(row['evidence']), 'approval': approval,
                          'metadata': json.loads(row['metadata'])})
        if not exported:
            raise ValueError('Chưa có sản phẩm được duyệt.')
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('catalog.csv', safe_csv(exported, ['sku', 'title', *FIELDS, 'description']))
            skus = {row['sku'].casefold() for row in exported}
            archive.writestr('audit.json', json.dumps({'exported_at': now(), 'records': audit,
                'events': [event for event in events if event['sku'].casefold() in skus]}, ensure_ascii=False, indent=2))
        return output.getvalue()
