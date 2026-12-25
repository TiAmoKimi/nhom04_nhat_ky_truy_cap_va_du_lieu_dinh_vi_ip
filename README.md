# Phan tich khong gian va hanh vi truy cap may chu: ket hop nhat ky truy cap (Access Log) va du lieu dinh vi IP (GeoIP)

Do an cuoi ky MTH10605 (lop MTH10605_25KDL)\
Nhom 04, huong de tai 3.4: Nhat ky he thong va dang van ban co cau truc\
Thanh vien: Ruong Thi Yen Nhi (25280116, nhom truong), Ly Tu Dung (25280013), Nguyen Thuy Duyen (25280015).

## Cau hoi phan tich

> 10 duong dan URL phat sinh ty le yeu cau gay loi he thong cao nhat, loi tap trung vao khung gio nao trong ngay, va luu luong truy cap loi do den tu nhung quoc gia, thanh pho nao?

Cau hoi  duoc tra loi theo ba tang: URL (`nhom_url`), gio nao trong ngay (0-23, gio may chu Asia/Tehran), vi tri dia ly (quoc gia, thanh pho). Chi xet nhom co tu 100 request tro len (`phan_tich.nguong_toi_thieu_request`) de tranh ty le ao tu mau nho.

## Nguon du lieu

| Nguon | Tep (dat tai) | Quy mo | Giay phep |
|---|---|---|---|
| Nhat ky truy cap web | `data/raw/access.log` | khoang 3,34 GB, 10.365.152 dong | CC0 - Public Domain |
| GeoLite2 City IPv4 | `data/external/geolite2-city-ipv4.csv` | 2.823.586 dong | CC BY 4.0 |
| Hostname cua IP khach | `data/external/client_hostname.csv` | 258.445 dong | CC0 - Public Domain (cung bo voi access log) |

- `access.log` va `client_hostname.csv`: https://www.kaggle.com/datasets/eliasdabbas/web-server-access-logs
- `geolite2-city-ipv4.csv`: https://www.kaggle.com/code/joebeachcapital/global-ips-by-location-data-import

## Cach chay

Cac lenh duoi day dung cho PowerShell tren Windows.

```powershell
git clone https://github.com/TiAmoKimi/nhom04_nhat_ky_truy_cap_va_du_lieu_dinh_vi_ip
cd nhom04_nhat_ky_truy_cap_va_du_lieu_dinh_vi
py -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Tai du lieu tho tu 2 duong dan Kaggle o muc tren, roi dat tep dung cho (khong sua tep trong `data/raw/`): `access.log` vao `data/raw/`; `geolite2-city-ipv4.csv` va `client_hostname.csv` vao `data/external/`.
```powershell
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml   # chay toan bo, khoang 5 phut
python chay.py --giai-doan nap          # tung giai doan: nap | lam-sach | phan-tich | bieu-do
pytest -q                               # kiem thu, khong can mang, khong can tep trong data/
```

- Moi giai doan xong in mot dong dang `[xong] nap`; chi tiet ghi vao `ket_qua/nhat_ky.log`.
- Ket qua sinh ra: `ket_qua/tom_tat.json`, `ket_qua/bang/*.csv`, `ket_qua/hinh/*.png`.
- Moi duong dan, nguong, regex, seed nam trong `cau_hinh.yaml`; muon doi nguong chi sua tep nay.

## Cau truc thu muc

```text
nhom04_nhat_ky_truy_cap_va_du_lieu_dinh_vi/
|-- README.md, PHAN_CONG.md, requirements.txt, cau_hinh.yaml, .gitignore
|-- chay.py                  # diem vao duy nhat (argparse, LuongXuLy)
|-- data/
|   |-- raw/                 # access.log (chi doc)
|   |   `-- CACH_LAY_DU_LIEU.md
|   |-- external/            # geolite2-city-ipv4.csv, client_hostname.csv
|   |-- interim/             # *_tho.pkl (sau buoc nap)
|   `-- processed/           # nhat_ky_sach.pkl (sau lam sach)
|-- src/phan_tich_nhat_ky/
|   |-- __init__.py          # xuat 6 ham cong khai va cac lop chinh
|   |-- cau_hinh.py          # doc va kiem tra cau_hinh.yaml
|   |-- lop_co_so.py         # ngoai le rieng, lop truu tuong BoNapDuLieu
|   |-- nap.py               # cac bo nap va bo phan giai log
|   |-- lam_sach.py          # lam sach, chuan hoa URL, loc bot, ghep GeoIP
|   |-- phan_tich.py         # ty le loi 5xx theo URL, gio, dia ly
|   `-- bieu_do.py           # ve bieu do
|-- tests/                   # conftest.py, test_*.py, tao_du_lieu_mau.py, du_lieu_mau/ (tep mau nho)
|   |-- du_lieu_mau
|   |-- conftest.py          
|   |-- test_nap.py          
|   |-- test_lam_sach.py         
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py               
|-- notebooks/1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/                 # thu muc ket_qua da bi gitignore loai nen khong co tren git
|   |-- hinh                 
|   |-- bang
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/                
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

| Ten lop | Tep | Trach nhiem |
|---|---|---|
| `CauHinhDuAn` | `cau_hinh.py` | Doc, kiem tra va cap quyen truy cap chi doc `cau_hinh.yaml`. |
| `LoiDuAnNhatKy` | `lop_co_so.py` | Ngoai le goc cua du an. |
| `ThieuCotError` | `lop_co_so.py` | Bao loi khi bang thieu cot bat buoc. |
| `DinhDangDuLieuError` | `lop_co_so.py` | Bao loi khi sai du lieu dinh dang (IP, thoi gian, status). |
| `BoNapDuLieu` | `lop_co_so.py` | Lop truu tuong (ABC) thong nhat giao dien `nap()` cho moi bo nap. |
| `NapNhatKyLog` | `nap.py` | Doc `access.log` theo khoi de khong tran bo nho. |
| `NapGeoIpCsv` | `nap.py` | Doc CSV GeoIP, dat ten cot, doi IP sang so nguyen. |
| `NapHostnameCsv` | `nap.py` | Doc CSV hostname, doi chuoi `alias_list`/`address_list` thanh list. |
| `BoPhanGiaiLog` | `nap.py` | Tach dong log bang regex thanh cac truong va chuan hoa thoi gian. |
| `BoLamSachDuLieu` | `lam_sach.py` | Ep kieu, xu ly gia tri thieu, ban ghi trung, chuan hoa danh muc. |
| `BoChuanHoaUrl` | `lam_sach.py` | Giai ma phan tram, bo query, thay ID bang mau duong dan. |
| `BoLocBot` | `lam_sach.py` | Nhan dien bot tu hostname user-agent, danh dau hoac loai. |
| `BoDanhGiaChatLuong` | `lam_sach.py` | Dem khuyet tat truoc va sau lam sach, lam so lieu cho bao cao. |
| `BoGhepGeoIp` | `lam_sach.py` | Tra IP vao khoang IP GeoIP roi ghep thong tin dia ly vao log. |
| `BoPhanTichNhatKy` | `phan_tich.py` | Tinh ty le loi 5xx theo URL, gio, quoc gia, thanh pho. |
| `BoVeBieuDo` | `bieu_do.py` | Dung va luu bieu do top URL, heatmap theo gio, quoc gia/ththanh pho. |
| `LuongXuLy` | `chay.py` | Dieu phoi pipeline nap, lam sach, phan tich, ve dung thu tu. |

## Quyet dinh lam sach du lieu

| Khuyet tat | Cach xu ly | Ly do chon |
|---|---|---|
| Dong log sai khuon (75/10.365.152) | Loai khoi bang, ghi canh bao theo khoi vao nhat ky | Khong tach duoc truong nen khong dung duoc; so dong bo van dem duoc. |
| Gia tri thieu (`-`, rong) | Doi thanh NA; loai dong thieu cot bat buoc; dien `(khong co)`, `(khong ro)`, `0` cho cot con lai | Giu toi da dong cho phep dem du request; cot bat buoc thieu thi dong vo nghia. |
| Kieu du lieu sai | Ep `ma_trang_thai`, `so_byte` ve so nguyen, `thoi_gian` ve datetime mui gio Asia/Tehran; gia tri khong duoc ep thanh NA | Can dung kieu de nhom theo gio va so khop ma 5xx. |
| Ban ghi trung (khao sat: 108.126 dong) | Giu nguyen, khong loai | Dau thoi gian chi den giay, hai request giong nhau trong cung giay co the la truy cap that. |
| Danh muc chua chuan hoa | `phuong_thuc` ngoai danh sach thanh `KHAC`; gom `user_agent` thanh `loai_thiet_bi`; gom URL thanh `nhom_url` | Hang tram nghin URL rieng le khong so sanh duoc; gom ve mau moi co ty le loi co nghia. |
| Bot/crawler (1.119.035 dòng) | Chi danh dau cot `la_bot`, khong loai | Loi do bot gay ra van la loi he thong; cho phep loc lai khi can. |
| IP khong co trong GeoIP (369/258.594 IP duy nhat) | Giu dong, dien `(khong ro)`; bo nhom nay khi xep hang dia ly | Tranh mat du lieu im lang; nhan khong ro khong duoc coi la mot quoc gia. |

## Ket qua chinh

Trich tu `ket_qua/tom_tat.json` (chay ngay 19/12/2026, 391,6 giay):

- Dong sau khi nap vao va sau khi lam sach: 10.365.077 (bo 75 dong sai khuon). Tong loi 5xx: 15.167, ty le chung 0,15%. Bieu do o `ket_qua/hinh/` (h1-h3), bang o `ket_qua/bang/` (b1-b4).
- Thong ke lam sach: gia tri thieu 12.001.724; ban ghi trung 0; kieu sai 0; danh muc chuan hoa 901.205.
- **URL:** ty le cao nhat la `/basket/changeCount/{id}` (14,2%, n=1.021); nhieu loi nhat la `/rapidGrails/jsonList` (13.157 loi, 6,7% tren n=196.912).
- **10 nhom URL co ty le loi cao nhat** (thu tu giam dan):
  1. `/basket/changeCount/{id}`
  2. `/rapidGrails/jsonList`
  3. `/orderAdministration/producerList`
  4. `/orderAdministration/act/{id}`
  5. `/orderAdministration/saveActionDescription`
  6. `/product/{id}`
  7. `/product/uploadImage`
  8. `/m/track`
  9. `/order/track`
  10. `/orderAdministration/list/Search`
- **Gio:** loi tap trung luc **19 gio** (gio may chu): 6.550 loi, ty le 1,16%.
- **Quoc gia:** US dan dau ca ve so loi (12.318) lan ty le (0,77%) trong nhom du nguong.
- **Thanh pho:** Buffalo, US: 11.505 loi, ty le 15,0% (n=76.830), gan nhu toan bo loi cua US.
- Gioi han: nguong 1.000 request loai phan lon nhom hiem (URL: 20.026/20.183; quoc gia: 77/121; thanh pho: 1.284/1.461; gio: 0/24).
- Gioi han: 45.880 dong khong ro quoc gia bi bo khoi xep hang quoc gia; 5.955.105 dong (khoang 57,5%) khong dinh vi duoc thanh pho nen bi bo khoi xep hang thanh pho.

## Moi truong

- He dieu hanh da kiem thu: Windows 11.
- Python 3.14.7, moi truong ao `.venv`; thu vien ghim phien ban chinh xac trong `requirements.txt`; `seed: 20262` trong `cau_hinh.yaml`.
