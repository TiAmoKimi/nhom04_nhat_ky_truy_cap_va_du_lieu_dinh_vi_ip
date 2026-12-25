# Từ điển dữ liệu

Tài liệu mô tả ý nghĩa, kiểu, đơn vị và miền giá trị của từng cột trong dự án *Phân tích nhật ký truy cập và định vị địa lý IP*. Tên cột lấy đúng theo `cau_hinh.yaml` và mã nguồn trong `src/phan_tich_nhat_ky/`.

Ký hiệu cột "Thiếu": ✔ \= cột có thể thiếu giá trị, ✘ \= không (dòng thiếu bị loại ở khâu nạp hoặc làm sạch).

## 1\. Bảng nhật ký truy cập (`access.log`)

Nguồn: nhật ký máy chủ web (định dạng combined, mỗi dòng một request), hơn 10 triệu dòng, đọc theo khối 200.000 dòng và tách bằng regex `nap.mau_dong_log`. Dòng không khớp khuôn hoặc sai thời gian bị bỏ và được đếm trong log.

### 1.1 Cột sau khi nạp (`NapNhatKyLog`)

| Cột | Kiểu | Ý nghĩa | Đơn vị / Miền giá trị | Thiếu |
| :---- | :---- | :---- | :---- | :---: |
| `ip` | chuỗi | Địa chỉ IPv4 của client gửi request | `a.b.c.d`, mỗi phần 0–255 | ✘ |
| `thoi_gian` | datetime có múi giờ | Thời điểm máy chủ ghi nhận request | Múi giờ `Asia/Tehran` (+03:30); log ghi `22/Jan/2019:03:56:14 +0330` | ✘ |
| `phuong_thuc` | chuỗi | Phương thức HTTP | Thô: GET, POST, HEAD, PUT, DELETE… | ✘ |
| `duong_dan` | chuỗi | URL được yêu cầu, còn nguyên phần query và mã hoá phần trăm | Bắt đầu bằng `/` | ✘ |
| `giao_thuc` | chuỗi | Phiên bản giao thức | Ví dụ `HTTP/1.1` | ✔ |
| `ma_trang_thai` | Int16 | Mã trạng thái HTTP của phản hồi | 100–599; thực tế gặp 200, 301, 302, 304, 400, 403, 404, 499, 500, 502 | ✘ |
| `so_byte` | Int64 | Kích thước phản hồi | byte, ≥ 0; ký hiệu `-` đổi thành 0 | ✔ |
| `referer` | chuỗi | Trang giới thiệu dẫn tới request | URL hoặc `-` | ✔ |
| `user_agent` | chuỗi | Chuỗi nhận diện trình duyệt / bot | Văn bản tự do | ✔ |
| `x_forwarded` | chuỗi | Giá trị `X-Forwarded-For` | IP hoặc `-` | ✔ |

### 1.2 Cột sinh ra ở khâu làm sạch

| Cột | Kiểu | Ý nghĩa | Miền giá trị | Sinh bởi |
| :---- | :---- | :---- | :---- | :---- |
| `phuong_thuc` (đã chuẩn hoá) | chuỗi | Viết hoa, bỏ khoảng trắng | GET, POST, HEAD, PUT, DELETE, OPTIONS, PATCH hoặc `KHAC` | `BoLamSachDuLieu` |
| `loai_thiet_bi` | chuỗi | Nhóm thiết bị suy từ `user_agent` theo từ khoá, kiểm từ trên xuống | `bot`, `di_dong`, `may_tinh`, `khac` | `BoLamSachDuLieu` |
| `duong_dan_chuan` | chuỗi | `duong_dan` đã bỏ query/fragment và giải mã phần trăm | Văn bản Unicode (có chữ Ba Tư) | `BoChuanHoaUrl` |
| `nhom_url` | chuỗi | Mẫu đường dẫn sau khi thay ID, kích thước, bộ lọc | Ví dụ `/image/{id}/productModel/{size}`, `/m/product/{id}`, `/filter/{bo_loc}`, `/browse/{nhom}` | `BoChuanHoaUrl` |
| `la_bot` | bool | `True` nếu `user_agent` chứa `bot`/`crawler`/`spider` hoặc hostname của IP chứa `googlebot.com`/`search.msn.com` | `True` / `False` | `BoLocBot` |

### 1.3 Cột địa lý ghép vào (`BoGhepGeoIp`)

| Cột | Kiểu | Ý nghĩa | Miền giá trị |
| :---- | :---- | :---- | :---- |
| `quoc_gia` | chuỗi | Mã quốc gia của IP | ISO 3166-1 alpha-2 (`AU`, `IR`, `US`…) hoặc `(khong ro)` |
| `bang` | chuỗi | Bang / tỉnh | Tên tiếng Anh hoặc `(khong ro)` |
| `thanh_pho` | chuỗi | Thành phố | Tên tiếng Anh hoặc `(khong ro)` |

IP không nằm trong khoảng nào của bảng GeoIP nhận nhãn `(khong ro)`, không bị loại.

## 2\. Bảng GeoIP (`geolite2-city-ipv4.csv`)

Nguồn: GeoLite2 City IPv4, mỗi dòng là một khoảng IP. Tệp không có dòng tiêu đề; cột được đặt tên theo thứ tự trong `cot.geolite`. Mọi giá trị đọc dạng chuỗi để giữ nguyên mã bưu điện.

| Cột | Kiểu | Ý nghĩa | Đơn vị / Miền giá trị | Thiếu |
| :---- | :---- | :---- | :---- | :---: |
| `ip_bat_dau` | chuỗi | IP đầu khoảng (gồm cả đầu mút) | IPv4 | ✘ |
| `ip_ket_thuc` | chuỗi | IP cuối khoảng (gồm cả đầu mút) | IPv4 | ✘ |
| `quoc_gia` | chuỗi | Mã quốc gia | ISO 3166-1 alpha-2 | ✘ |
| `bang` | chuỗi | Bang / tỉnh | Văn bản | ✔ nhiều |
| `vung` | chuỗi | Vùng cấp nhỏ hơn bang | Văn bản | ✔ gần như luôn |
| `thanh_pho` | chuỗi | Thành phố | Văn bản | ✔ nhiều |
| `ma_buu_dien` | chuỗi | Mã bưu chính, giữ nguyên số 0 đầu | Văn bản | ✔ nhiều |
| `vi_do` | số thực | Vĩ độ | độ, −90 đến 90 | ✘ |
| `kinh_do` | số thực | Kinh độ | độ, −180 đến 180 | ✘ |
| `mui_gio` | chuỗi | Múi giờ | Tên IANA, ví dụ `Australia/Perth` | ✔ |
| `ip_bat_dau_so` | Int64 | `ip_bat_dau` đổi thành số 32 bit để tra khoảng | 0 đến 4.294.967.295; IP sai dạng là `<NA>` | ✔ |
| `ip_ket_thuc_so` | Int64 | `ip_ket_thuc` đổi thành số 32 bit | như trên | ✔ |

Công thức đổi IP: `a·2²⁴ + b·2¹⁶ + c·2⁸ + d`.

## 3\. Bảng IP–hostname (`client_hostname.csv`)

Nguồn: kết quả tra ngược DNS cho từng IP client (khoảng 258.000 dòng, không có dòng trùng hoàn toàn). Dùng để nhận diện bot qua hostname.

| Cột | Kiểu | Ý nghĩa | Miền giá trị | Thiếu |
| :---- | :---- | :---- | :---- | :---: |
| `client` | chuỗi | IP của client, khoá nối với `ip` của bảng log | IPv4 | ✘ |
| `hostname` | chuỗi | Tên máy tra ngược được | Tên miền, ví dụ `crawl-66-249-66-194.googlebot.com` | ✔ (rất ít) |
| `alias_list` | list\[str\] | Danh sách bí danh, đã tách từ chuỗi `"['a', 'b']"` | List, có thể rỗng `[]` | ✘ |
| `address_list` | list\[str\] | Danh sách địa chỉ phân giải ngược | List; rỗng với đa số dòng (chỉ khoảng 2% có giá trị) | ✔ |

## 4\. Quy tắc làm sạch

Các ngưỡng và quy tắc nằm trong `cau_hinh.yaml`, mục `lam_sach`. Số lượng xử lý được `BoDanhGiaChatLuong.xuat_bao_cao` đếm và ghi vào khoá `thong_ke_lam_sach` của `tom_tat.json`.

| Khuyết tật | Khoá trong `thong_ke_lam_sach` | Cách phát hiện | Cách xử lý |
| :---- | :---- | :---- | :---- |
| Giá trị thiếu | `gia_tri_thieu` | `NA`, chuỗi rỗng hoặc ký hiệu `-` | Đổi về `<NA>`; loại dòng thiếu một trong `cot_bat_buoc` (`ip`, `thoi_gian`, `phuong_thuc`, `duong_dan`, `ma_trang_thai`); điền `referer`, `x_forwarded` \= `(khong co)`, `user_agent` \= `(khong ro)`, `so_byte` \= 0 |
| Bản ghi trùng | `ban_ghi_trung` | Dòng trùng (từ bản sao thứ hai) theo `cot_xac_dinh_trung`; danh sách rỗng nghĩa là so trên mọi cột | Giữ bản đầu tiên |
| Kiểu sai | `kieu_sai` | Ô có giá trị nhưng không đổi được sang kiểu khai báo trong `kieu_cot` (`ma_trang_thai`, `so_byte` → số nguyên; `thoi_gian` → datetime) | Đổi kiểu bằng `errors="coerce"`; ô hỏng thành `<NA>` rồi rơi vào quy tắc thiếu |
| Danh mục chưa chuẩn hoá | `danh_muc_chuan_hoa` | Số nhãn khác nhau của cột gốc trừ số nhãn của cột chuẩn (`phuong_thuc`, `user_agent` → `loai_thiet_bi`, `duong_dan` → `nhom_url`) | Viết hoa và gom về danh sách hợp lệ; gom URL về mẫu; gom user-agent về nhóm thiết bị |

Dữ liệu trong `data/raw/` không bị sửa; mọi bước làm sạch trả về bảng mới.

## 5\. Chỉ số và nhóm phân tích

| Tên | Định nghĩa | Đơn vị / Tham số |
| :---- | :---- | :---- |
| Request lỗi 5xx | Request có `ma_trang_thai` thuộc `phan_tich.ma_loi_5xx` | Mặc định 500–504 |
| `ty_le_loi` | Số request 5xx của nhóm chia tổng số request của nhóm | Tỷ lệ 0–1 (hoặc %) |
| Ngưỡng tối thiểu | Nhóm có ít hơn `nguong_toi_thieu_request` request bị bỏ để tránh tỷ lệ nhiễu | Mặc định 100 (tạm thời) |
| Tầng 1: `top_url_loi` | `top_n` giá trị `nhom_url` có `ty_le_loi` cao nhất | `top_n` \= 10 |
| Tầng 2: `loi_theo_gio` | Số request lỗi và `ty_le_loi` theo giờ trong ngày | Giờ 0–23, múi giờ `Asia/Tehran` |
| Tầng 3: `loi_theo_dia_ly` | Lưu lượng lỗi theo `quoc_gia` và `thanh_pho` | Số request; nhãn `(khong ro)` nếu IP không tra được |

Biểu đồ xuất ra `ket_qua/hinh/` dạng PNG, từ 150 dpi, kích thước 10 × 6 inch.