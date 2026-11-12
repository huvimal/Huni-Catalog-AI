from pathlib import Path
import json
import os
import streamlit as st

from catalog import FIELDS, ALLOWED_CATEGORIES, read_csv, duplicate_candidates, identical_images, description, local_extract
from provider import MODEL, extract, prepare_image, ProviderError
from store import Store
from worker import process

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='Huni Catalog AI', page_icon='🛍️', layout='wide')
store = Store(os.environ.get('CATALOG_DB', str(ROOT / 'private' / 'catalog.sqlite3')))
st.title('Huni Catalog AI')
st.caption('Product data enrichment · Evidence · Human review · CSV export')
if 'provider_error' in st.session_state:
    st.error(st.session_state.pop('provider_error'))
st.info('Bản chạy cục bộ. Dữ liệu và ảnh lưu trong private/. Chỉ gửi sản phẩm được chọn tới Groq khi bạn bấm xử lý AI. '
        'Chế độ quy tắc chạy không cần API và không phải suy luận AI. Tên người duyệt là nhãn, không phải tài khoản xác thực.')

with st.sidebar:
    st.header('Xử lý AI tùy chọn')
    key = st.text_input('Groq API key', type='password')
    model = st.text_input('Model ID hỗ trợ ảnh', value=MODEL)
    consent = st.checkbox('Tôi được phép gửi văn bản/ảnh đã chọn tới Groq')
    st.caption('Không tự gọi API. Không lưu API key vào database. Model và hạn mức phụ thuộc tài khoản Groq.')
    in_rate = st.number_input('Giá input USD / 1M token (tự nhập)', min_value=0.0, value=0.0, format='%.4f')
    out_rate = st.number_input('Giá output USD / 1M token (tự nhập)', min_value=0.0, value=0.0, format='%.4f')

with st.expander('1. Nhập danh mục', expanded=not store.rows()):
    st.caption('CSV UTF-8: sku,title,description. SKU là mã ổn định. Nhập lại cùng nội dung không làm mất bản duyệt; đổi nội dung sẽ yêu cầu xử lý lại.')
    upload = st.file_uploader('CSV danh mục', type=['csv'])
    left, right = st.columns(2)
    if left.button('Nạp 12 sản phẩm mẫu'):
        st.success(store.import_rows(read_csv((ROOT / 'data' / 'products.csv').read_bytes())))
    if right.button('Nhập CSV đã chọn', disabled=upload is None):
        try:
            st.success(store.import_rows(read_csv(upload.getvalue())))
        except ValueError as error:
            st.error(str(error))

rows = store.rows()
if not rows:
    st.stop()
st.subheader('2. Hàng đợi và tiến độ')
st.dataframe([{'sku': r['sku'], 'title': r['source']['title'], 'status': r['status'],
               'revision': r['revision'], 'error': r['error']} for r in rows], hide_index=True, width='stretch')
limit = st.slider('Số sản phẩm quy tắc mỗi lần', 1, 20, 3)
retry = st.checkbox('Bao gồm sản phẩm bị lỗi (thử lại có chủ ý)')
if st.button('Chạy quy tắc cho hàng đợi'):
    st.session_state['last_batch'] = process(store, 'local', limit, retry)
    st.rerun()
if 'last_batch' in st.session_state:
    st.write(st.session_state['last_batch'])

rows = store.rows()
candidates = duplicate_candidates([row['source'] for row in rows])
with st.expander('Ứng viên trùng tên — cần tự đối chiếu biến thể', expanded=bool(candidates)):
    st.caption('Độ giống tên không phải xác suất trùng. Không tự ghép/xóa; màu và size khác có thể là sản phẩm riêng.')
    st.dataframe(candidates, hide_index=True)
    st.write('Ảnh giống hệt từng byte (không phát hiện ảnh đổi kích thước/cắt):')
    st.dataframe(identical_images(rows), hide_index=True)

sku = st.selectbox('3. Chọn SKU để xử lý / duyệt', [row['sku'] for row in rows])
row = store.get(sku)
left, right = st.columns([1, 1])
with left:
    st.write('**Nguồn gốc**')
    st.text(row['source']['title'] + '\n' + row['source']['description'])
    image_upload = st.file_uploader('Ảnh đúng của SKU này (JPG/PNG)', type=['jpg', 'jpeg', 'png'], key='image_' + sku)
    if st.button('Gắn ảnh và yêu cầu xử lý lại', disabled=image_upload is None):
        try:
            # Validate before storing original bytes.
            prepare_image(image_upload.getvalue())
            store.attach(sku, image_upload.getvalue())
            st.rerun()
        except ValueError as error:
            st.error(str(error))
    if row['image']:
        st.image(row['image'], caption='Ảnh do người dùng gắn với SKU', width=320)
    st.warning('Trích xuất lại sẽ thay bản nháp và hủy bản duyệt trước đó. Chỉ bấm khi cần.')
    if st.button('Trích xuất bằng quy tắc — SKU này'):
        draft, issues, evidence = local_extract(row['source'])
        store.result(sku, row['revision'], draft, issues, evidence, {'mode': 'local_rules'})
        st.rerun()
    if st.button('Trích xuất bằng AI — SKU này', disabled=not (key and consent and model)):
        try:
            with st.spinner('Đang gửi một yêu cầu tới Groq...'):
                draft, issues, evidence, metadata = extract(row['source'], key, model, row['image'])
            metadata['mode'] = 'live'
            store.result(sku, row['revision'], draft, issues, evidence, metadata)
            st.rerun()
        except (ProviderError, ValueError) as error:
            store.failed(sku, row['revision'], str(error))
            st.session_state['provider_error'] = str(error)
            st.rerun()

with right:
    st.write('**Bản nháp và bằng chứng**')
    st.write('Trạng thái:', row['status'])
    if row['error']:
        st.error(row['error'])
    for issue in row['issues']:
        st.warning(issue)
    with st.expander('JSON bằng chứng và thông tin lần chạy'):
        st.json({'evidence': row['evidence'], 'metadata': row['metadata']})
    meta = row['metadata']
    if meta.get('prompt_tokens') is not None and meta.get('completion_tokens') is not None:
        if in_rate or out_rate:
            cost = (meta['prompt_tokens'] * in_rate + meta['completion_tokens'] * out_rate) / 1_000_000
            st.caption(f'Chi phí ước tính theo giá bạn nhập: ${cost:.6f}; không phải hóa đơn Groq.')
        else:
            st.caption('Đã lưu số token; nhập giá để tính chi phí ước tính.')
    if row['status'] in ('review', 'approved'):
        # Revision in key discards stale widget drafts after a new extraction/save.
        with st.form(f'edit_{sku}_{row["revision"]}'):
            draft = {}
            for field in FIELDS[:-1]:
                value = st.text_input(field, value=row['draft'].get(field) or '', max_chars=120)
                draft[field] = value.strip() or None
            options = [''] + list(ALLOWED_CATEGORIES)
            draft['category'] = st.selectbox('category (tùy chọn)', options,
                index=options.index(row['draft'].get('category') or '')) or None
            st.caption('Để trống trường không có bằng chứng. Mọi giá trị sửa tay cần đối chiếu nguồn.')
            saved = st.form_submit_button('Lưu bản nháp — hủy duyệt cũ')
        if saved:
            store.save(sku, row['revision'], draft)
            st.rerun()
        st.write('**Mô tả xuất từ các trường đã lưu:**')
        st.text(description(row['draft']) or '(chưa có thuộc tính)')
        if row['status'] == 'review':
            with st.form(f'approve_{sku}_{row["revision"]}'):
                reviewer = st.text_input('Tên / bí danh người duyệt', max_chars=100)
                note = st.text_input('Ghi chú đối chiếu, gồm quyết định về ứng viên trùng', max_chars=1000)
                checked = st.checkbox('Tôi đã lưu thay đổi và đối chiếu bản đang lưu với nguồn, ảnh và ứng viên trùng')
                approved = st.form_submit_button('Duyệt bản đã lưu')
            if approved:
                try:
                    store.approve(sku, row['revision'], reviewer, note, checked)
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))
        else:
            st.success('Đã duyệt bản đã lưu.')
            st.json(row['approval'])
            if st.button('Thu hồi duyệt'):
                store.revoke(sku)
                st.rerun()

st.subheader('4. Xuất danh mục đã duyệt')
st.caption('ZIP chỉ gồm bản đã duyệt: catalog.csv và audit.json. Bản đang chờ/lỗi không được đưa vào. '
           'Mô tả được ghép từ thuộc tính đã duyệt, không sinh thêm cam kết quảng cáo. Audit chứa nội dung nguồn; kiểm tra trước khi chia sẻ.')
try:
    data = store.export()
    st.download_button('Tải ZIP đã duyệt', data, 'catalog-reviewed.zip', mime='application/zip')
except ValueError as error:
    st.caption(str(error))
