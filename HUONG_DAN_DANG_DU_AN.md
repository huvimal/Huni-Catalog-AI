# Đưa Huni Catalog AI lên GitHub, LinkedIn và Upwork

## 1. Chuẩn bị bằng chứng

Chụp ba ảnh từ dữ liệu mẫu:

1. Bảng hàng đợi sau khi xử lý và danh sách ứng viên trùng.
2. Một SKU với nguồn, bằng chứng và thuộc tính đã lưu.
3. Một SKU được duyệt và nội dung catalog.csv sau khi xuất.

Trước khi chụp, làm trống ô API key và thu gọn thanh bên. Không chụp dữ liệu khách hàng.
Quay video khoảng 90 giây: nhập mẫu → trích xuất → kiểm tra biến thể → sửa/lưu → duyệt → xuất.
Ghi rõ nếu phần trình diễn là bộ quy tắc thay vì yêu cầu AI thật.
Đối với Upwork, dùng ảnh/video trực tiếp không chứa thông tin liên hệ.

## 2. Tạo repository

Vào https://github.com/new, đặt tên `Huni-Catalog-AI`, chọn Public.
Để trống các tùy chọn tạo README, .gitignore và license vì đã có mã nguồn cục bộ.

Description:

Python catalog enrichment prototype with optional multimodal AI extraction, evidence checks, duplicate candidates, human review, and approved CSV export.

Topics:

python, streamlit, product-catalog, data-extraction, human-in-the-loop, sqlite, multimodal-ai, ecommerce

## 3. Đẩy mã nguồn bằng PowerShell

Các lệnh này dành cho thư mục dự án chưa được khởi tạo Git và repository GitHub mới còn trống.
Nếu bạn đã tạo Git/remote trước đó, xem `git status` và `git remote -v` để tránh khởi tạo lại cấu hình.

```powershell
cd "C:\Users\LOQ\Documents\Codex\2026-11-06\cj\outputs\Huni-Catalog-AI"
git init -b main
git add .gitignore .github .streamlit/config.toml data tests app.py catalog.py evaluate.py make_demo.py provider.py store.py worker.py requirements.txt README.md HUONG_DAN.md CASE_STUDY.md HUONG_DAN_DANG_DU_AN.md
git diff --cached --stat
git status --short
```

Trong danh sách chuẩn bị commit phải không có `.venv`, `private`, `reports`, `.agents`, `.claude`,
API key hoặc dữ liệu khách hàng. Sau khi xem danh sách:

```powershell
git commit -m "Build catalog enrichment and version-bound human review workflow"
git remote add origin https://github.com/huvimal/Huni-Catalog-AI.git
git push -u origin main
```

Nếu Git yêu cầu đăng nhập, hoàn tất đăng nhập GitHub trên máy. Không gửi token vào chat.
Mở tab Actions và chờ workflow **Catalog checks** hoàn tất. Tạo repo/đẩy code không có nghĩa CI đã qua;
cần xem trạng thái thực tế. Nếu lỗi, đọc bước bị lỗi trước khi công bố.

## 4. GitHub About

Ở trang repo, bấm bánh răng cạnh About, dán Description và Topics ở trên rồi Save changes.
Không điền localhost vào Website vì khách hàng không truy cập được máy của bạn.

## 5. LinkedIn

Chỉ dùng đường dẫn bên dưới sau khi repository thật sự truy cập được.

I built Huni Catalog AI, a personal Python project for turning inconsistent product catalog data into reviewed, structured records.

The workflow supports optional text/image extraction through Groq, attribute normalization, source evidence checks, duplicate candidates, and human approval before CSV export.

A key design choice: editing a saved record invalidates its approval. This keeps exports tied to the version that was actually reviewed.

The local prototype includes 34 automated tests. Its offline rules were also checked against 12 synthetic text fixtures; those results are workflow checks, not a general AI accuracy claim.

This project helped me practice persistent processing, provider error handling, and review-focused interface design.

Code and case study: https://github.com/huvimal/Huni-Catalog-AI

#Python #DataExtraction #Ecommerce #AI #Automation

Đính kèm 2–3 ảnh hoặc video. Mục Projects có thể thêm tên **Huni Catalog AI — Product Catalog Enrichment**,
vai trò Python Developer, ngày thực hiện thực tế và link repo. Không ghi đây là dự án khách hàng.

## 6. Upwork Portfolio

Title: AI Product Catalog Enrichment & Human Review

Role: Python Developer

Description (dưới 600 ký tự):

Personal, AI-assisted Python project for enriching product catalogs from CSV and optional images. Supports Groq-based extraction, attribute normalization, source evidence checks, duplicate candidates, and human review before export. SQLite preserves progress; edits invalidate earlier approvals. Outputs reviewed CSV with an audit trail. Includes 34 automated tests and 12 synthetic text fixtures. Demonstrates a local workflow, not a general extraction-accuracy guarantee.

Skills (chọn tối đa năm mục tương ứng có sẵn): Python, Data Extraction, API Integration, Streamlit, Data Processing.

Thêm ba ảnh/video demo ở bước 1. Xem Preview, kiểm tra nội dung rồi Publish khi bạn muốn công khai.
Không cần thay tiêu đề profile hiện tại; portfolio này bổ sung bằng chứng cho dịch vụ data extraction và automation.

## 7. Phạm vi mô tả đúng

Có thể giới thiệu: local prototype, optional AI extraction, human review, persistent queue, CSV export,
34 automated tests và 12 synthetic fixtures.

Chỉ thêm số liệu live khi có báo cáo được gắn nhãn độc lập. Không đổi điểm bộ quy tắc thành độ chính xác AI;
không gọi đây là SaaS nhiều người dùng, Shopify integration hoặc hệ thống đã phục vụ khách hàng thực tế.
