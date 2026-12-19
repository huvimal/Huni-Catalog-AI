"""Catalog parsing, conservative normalization, evidence and duplicate candidates."""
import csv
import hashlib
import io
import json
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FIELDS = ('brand', 'color', 'material', 'size', 'category')
ALLOWED_CATEGORIES = ('apparel', 'footwear', 'accessories', 'home', 'electronics', 'other')
ALIASES = {
    'color': {'đen': 'black', 'black': 'black', 'trắng': 'white', 'white': 'white',
              'đỏ': 'red', 'red': 'red', 'xanh dương': 'blue', 'blue': 'blue'},
    'material': {'cotton': 'cotton', 'da': 'leather', 'leather': 'leather',
                 'polyester': 'polyester', 'thép không gỉ': 'stainless steel'},
}


def norm(value):
    return ' '.join(unicodedata.normalize('NFC', str(value)).casefold().split())


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class Attribute(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    value: str = Field(min_length=1, max_length=120)
    quote: str = Field(min_length=1, max_length=300)
    source: Literal['text', 'image'] = 'text'


class Extraction(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    brand: Attribute | None = None
    color: Attribute | None = None
    material: Attribute | None = None
    size: Attribute | None = None
    category: Literal['apparel', 'footwear', 'accessories', 'home', 'electronics', 'other'] | None = None


def read_csv(data):
    if len(data) > 2_000_000:
        raise ValueError('CSV tối đa 2 MB.')
    try:
        reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
        if reader.fieldnames != ['sku', 'title', 'description']:
            raise ValueError('CSV cần đúng ba cột: sku,title,description (theo thứ tự).')
        rows, seen = [], set()
        for row in reader:
            if len(rows) >= 200:
                raise ValueError('Tối đa 200 sản phẩm mỗi lần nhập.')
            if None in row or any(v is None for v in row.values()):
                raise ValueError('Có dòng CSV sai số cột.')
            row = {k: unicodedata.normalize('NFC', v).strip() for k, v in row.items()}
            sku = row['sku']
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', sku):
                raise ValueError('SKU chỉ gồm chữ Latin, số, _ hoặc -, tối đa 64 ký tự.')
            if sku.casefold() in seen:
                raise ValueError('SKU bị trùng trong tệp CSV.')
            if not row['title'] or len(row['title']) > 300 or len(row['description']) > 6000:
                raise ValueError('Tên cần 1–300 ký tự; mô tả tối đa 6000 ký tự.')
            seen.add(sku.casefold())
            rows.append(row)
        if not rows:
            raise ValueError('CSV rỗng.')
        return rows
    except UnicodeDecodeError:
        raise ValueError('Hãy lưu CSV dạng UTF-8.') from None


def source_text(product):
    return product['title'] + '\n' + product['description']


def canonical(field, value):
    value = norm(value)
    if field in ALIASES:
        return ALIASES[field].get(value, value)
    return value.upper() if field == 'size' else value


def validate_extraction(extraction, product, has_image=False):
    extraction = Extraction.model_validate(extraction)
    text = norm(source_text(product))
    draft, issues = {}, []
    for field in FIELDS[:-1]:
        attr = getattr(extraction, field)
        if attr is None:
            draft[field] = None
            continue
        if attr.source == 'text':
            quote = norm(attr.quote)
            if (not re.search(r'(?<!\w)' + re.escape(quote) + r'(?!\w)', text)
                    or canonical(field, attr.value) != canonical(field, attr.quote)):
                issues.append(f'{field}: bằng chứng văn bản không khớp; đã bỏ giá trị.')
                draft[field] = None
                continue
        elif not has_image:
            issues.append(f'{field}: không có ảnh nguồn; đã bỏ giá trị.')
            draft[field] = None
            continue
        else:
            issues.append(f'{field}: suy ra từ ảnh, cần người dùng xác minh.')
        draft[field] = canonical(field, attr.value)
    draft['category'] = extraction.category
    if extraction.category:
        issues.append('category: nhãn phân loại cần người dùng xác minh.')
    return draft, issues, extraction.model_dump()


def local_extract(product):
    """Offline rule baseline, deliberately not advertised as AI inference."""
    text = source_text(product)
    out = {}
    for field, label in [('brand', 'Thương hiệu'), ('color', 'Màu'), ('material', 'Chất liệu'), ('size', 'Size')]:
        matches = re.findall(r'(?im)(?:^|[;\n])\s*' + label + r'\s*:\s*([^;\n]+)', text)
        if matches and len({canonical(field, m.strip()) for m in matches}) == 1:
            value = matches[0].strip()
            out[field] = {'value': value, 'quote': value, 'source': 'text'}
    return validate_extraction(out, product)


def duplicate_candidates(products, threshold=0.78):
    """Potential duplicates only; never auto-merge variants."""
    matches = []
    for i, left in enumerate(products):
        for right in products[i + 1:]:
            a, b = norm(left['title']), norm(right['title'])
            score = SequenceMatcher(None, a, b).ratio()
            if score >= threshold:
                matches.append({'sku_a': left['sku'], 'sku_b': right['sku'],
                                'score': round(score, 3), 'reason': 'similar_title; review variants'})
    return matches


def identical_images(rows):
    groups = {}
    for row in rows:
        if row.get('image'):
            digest = hashlib.sha256(row['image']).hexdigest()
            groups.setdefault(digest, []).append(row['sku'])
    return [{'skus': ', '.join(skus), 'sha256': digest} for digest, skus in groups.items() if len(skus) > 1]


def description(draft):
    labels = {'brand': 'Thương hiệu', 'color': 'Màu', 'material': 'Chất liệu', 'size': 'Size', 'category': 'Nhóm'}
    return '; '.join(f'{labels[k]}: {draft[k]}' for k in FIELDS if draft.get(k))


def safe_csv(rows, fields):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
    writer.writeheader()
    for row in rows:
        clean = {}
        for field in fields:
            value = str(row.get(field) or '')
            clean[field] = "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) or value.startswith(('\t', '\r')) else value
        writer.writerow(clean)
    return stream.getvalue().encode('utf-8-sig')
