export type Lang = 'vi' | 'en'
const vi = {
  switch: 'English', switchTo: 'en' as Lang, n: (x: number) => x.toLocaleString('vi'), money: (x: number) => x.toLocaleString('vi', { maximumFractionDigits: 2 }), p: (x: number) => x.toLocaleString('vi', { style: 'percent', maximumFractionDigits: 0 }),
  title: 'Cùng một món, hai cái tên', lead: 'Ghép sản phẩm trùng nhau giữa hai danh mục, kể cả khi mỗi nơi gọi một kiểu.', a: 'Danh mục A', b: 'Danh mục B', open: 'Mở tệp', kinds: 'CSV hoặc JSON', items: (x: string) => `${x} sản phẩm`, name: 'Cột tên', price: 'Cột giá', none: 'Không có', sample: 'Dùng danh mục mẫu', working: 'Đang so từng sản phẩm',
  zones: { sure: 'Gần như chắc', check: 'Nên xem lại', weak: 'Có thể' }, hints: { sure: '', check: 'Tên hoặc mã khác nhau đôi chỗ.', weak: 'Giống vài từ nhưng thường là món khác.' },
  yes: 'Đúng', no: 'Không phải', undo: 'Xét lại', allSure: 'Nhận hết nhóm này', instead: 'Món khác', sureness: (x: string) => `chắc ${x}`, cheaper: (x: string) => `B rẻ hơn ${x}`, dearer: (x: string) => `B đắt hơn ${x}`, equal: 'giá bằng nhau',
  count: (x: string, y: string) => `Đã nhận ${x} trong ${y} cặp`, only: (s: string, x: string) => `Chỉ có ở ${s}: ${x}`, save: 'Tải bảng đã ghép', saveHint: 'Gồm cặp đã nhận và sản phẩm chỉ có ở một bên.',
  private: 'Danh mục được so ngay trong trình duyệt và không gửi đi đâu.', limit: 'Mô hình học từ danh mục tiếng Anh về điện tử, phần mềm và đồ gia dụng. Với ngành khác hoặc tên không có mã, hãy xem kỹ hơn.', code: 'Mã nguồn và kết quả đo', problem: 'Không đọc được tệp này. Cần bảng CSV hoặc JSON, tối đa 20.000 sản phẩm.', nothing: 'Không có cặp nào đủ giống.',
}
const en: typeof vi = {
  switch: 'Tiếng Việt', switchTo: 'vi', n: (x) => x.toLocaleString('en'), money: (x) => x.toLocaleString('en', { maximumFractionDigits: 2 }), p: (x) => x.toLocaleString('en', { style: 'percent', maximumFractionDigits: 0 }),
  title: 'One product, two names', lead: 'Pair up the same products in two catalogues, even when each shop words them its own way.', a: 'Catalogue A', b: 'Catalogue B', open: 'Open file', kinds: 'CSV or JSON', items: (x) => `${x} products`, name: 'Name column', price: 'Price column', none: 'None', sample: 'Use the sample catalogues', working: 'Comparing every product',
  zones: { sure: 'Almost certain', check: 'Worth a look', weak: 'Possible' }, hints: { sure: '', check: 'The name or model number differs in places.', weak: 'Shares a few words but is usually another product.' },
  yes: 'Same', no: 'Different', undo: 'Reconsider', allSure: 'Accept this group', instead: 'Another product', sureness: (x) => `${x} sure`, cheaper: (x) => `B is ${x} cheaper`, dearer: (x) => `B is ${x} dearer`, equal: 'same price',
  count: (x, y) => `Accepted ${x} of ${y} pairs`, only: (s, x) => `Only in ${s}: ${x}`, save: 'Download matched table', saveHint: 'Holds accepted pairs and the products found on one side only.',
  private: 'Catalogues are compared in your browser and sent nowhere.', limit: 'The model learned from English catalogues of electronics, software and household goods. Look closer in other trades or when names carry no model number.', code: 'Source code and measurements', problem: 'This file could not be read. It needs a CSV or JSON table of at most 20,000 products.', nothing: 'No pair is similar enough.',
}
export const texts = { vi, en }
export type T = typeof vi
