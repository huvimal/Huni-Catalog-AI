# Hướng dẫn Huni Catalog AI — phiên bản 0.1

## 1. Cài đặt

Mở PowerShell, chạy từng dòng:

```powershell
cd "C:\Users\LOQ\Documents\Codex\2026-11-06\cj\outputs\Huni-Catalog-AI"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8507
```

Mở http://127.0.0.1:8507. Giữ cửa sổ PowerShell đang chạy. Muốn dừng, nhấn Ctrl+C.
Nếu cổng 8507 bận, đổi sang 8508 ở lệnh chạy và địa chỉ mở.

## 2. Chạy mẫu không tốn API

1. Bấm **Nạp 12 sản phẩm mẫu**. Bảng có P001 đến P012, trạng thái `pending`.
2. Để số sản phẩm mỗi lần bằng 3, bấm **Chạy quy tắc cho hàng đợi**.
3. P001–P003 chuyển sang `review`; 9 sản phẩm còn lại vẫn `pending`.
4. Chọn **P001**. Kỳ vọng: brand `huni`, color `black`, material `cotton`, size `M`.
   Category trống vì bộ quy tắc không phân loại.
5. Xem ứng viên trùng: P001/P002 có tên giống nhau; P003 gần giống nhưng size L khác size M.
   Đây là gợi ý đối chiếu, không phải lệnh xóa bản ghi.
6. Chọn category `apparel`, bấm **Lưu bản nháp — hủy duyệt cũ**.
7. Nhập tên người duyệt và ghi chú, ví dụ: “Đã đối chiếu nguồn. P002 có thể là bản ghi trùng;
   P003 là biến thể L. Chỉ xuất P001 trong lần này.”
8. Tích xác nhận, bấm **Duyệt bản đã lưu**. Trạng thái chuyển sang `approved`.
9. Bấm **Tải ZIP đã duyệt**. Giải nén: `catalog.csv` chỉ có P001, `audit.json` chứa lịch sử.
10. Quay lại P001, sửa color và **lưu**. Bản duyệt mất hiệu lực, cần đối chiếu và duyệt lại.
    Sửa xong hãy trả về giá trị có trong nguồn; không duyệt màu sai để xuất.
11. Đóng/mở app: tiến độ còn nguyên trong `private/catalog.sqlite3`.

Điểm quan trọng: bản được duyệt là **bản đã lưu**, không phải nội dung đang gõ chưa bấm lưu.
Nhập lại mẫu không đặt lại trạng thái; dùng chức năng trích xuất riêng SKU nếu muốn làm lại.

## 3. Thử AI thật

1. Trong thanh bên nhập Groq API key và model ID được cấp quyền. Không gửi key trong chat.
2. Chọn P004. Nếu có ảnh sản phẩm được phép chia sẻ, tải lên và bấm **Gắn ảnh và yêu cầu xử lý lại**.
   Ảnh cần đúng SKU, JPG/PNG, tối đa 5 MB. Không bắt buộc có ảnh cho xử lý văn bản.
3. Tích đồng ý gửi dữ liệu đã chọn tới Groq.
4. Bấm **Trích xuất bằng AI — SKU này**. Mỗi lần bấm gửi một yêu cầu, không xử lý toàn bộ danh mục.
5. Xem bằng chứng, cảnh báo, số token và thời gian. Các giá trị từ ảnh cần đối chiếu bằng mắt.
6. Sửa/lưu, rồi duyệt. Không duyệt chỉ vì API trả về thành công.

Lỗi 401: kiểm tra key; 403/404: quyền model hoặc ID; 429: hạn mức. Không bấm liên tục.
Không có tự động thử lại. Kết quả lỗi được lưu, bản duyệt cũ bị thu hồi.
Không tuyên bố đã kiểm chứng AI thật nếu mới chạy quy tắc hoặc kiểm thử giả lập.

## 4. Báo cáo kiểm tra

```powershell
.\.venv\Scripts\python.exe evaluate.py --mode local --limit 12 --output reports/local-v1.json
Get-Content reports/local-v1.json -Encoding utf8
```

Kỳ vọng bộ quy tắc khớp bốn trường tham chiếu trên 12 mẫu giả lập; P011/P012 để trống thuộc tính.
Điểm này phản ánh dữ liệu có nhãn sẵn cho quy tắc, không phải độ chính xác AI trên hàng hóa thực tế.
Nếu file đã tồn tại, đổi thành `local-v2.json`; không ghi đè lịch sử.

Xem README để chạy báo cáo live với tối đa ba yêu cầu và cách chạy worker tiếp tục hàng đợi.

## 5. Những gì cần làm trước khi đưa lên portfolio

- Chạy quy trình mẫu và xem CSV xuất thực tế.
- Chạy ít nhất một thử nghiệm AI thật có quyền sử dụng dữ liệu, ghi lại lỗi và chi phí.
- Chuẩn bị bộ sản phẩm đa dạng, gắn nhãn độc lập; giữ riêng phần kiểm tra cuối.
- Quay video: CSV lộn xộn → trích xuất → đối chiếu trùng → sửa → duyệt → xuất.
- Ghi rõ bản local, dữ liệu giả lập, giới hạn phát hiện trùng và phạm vi đánh giá.
- Khi đưa lên GitHub chỉ đưa mã nguồn/dữ liệu mẫu; không đưa `private/`, `reports/`, API key hoặc dữ liệu khách hàng.

Bản này là nền tảng chạy được. Chưa bao gồm tìm trùng ảnh bằng embedding, tài khoản nhiều người,
kết nối ghi vào Shopify hoặc đánh giá lớn độc lập. Chỉ giới thiệu tính năng đã chạy và kiểm chứng.
