# Phan tich nhat ky truy cap va dinh vi dia ly IP

## Cau hoi phan tich
10 duong dan URL phat sinh ty le yeu cau gay loi he thong cao nhat, loi tap trung vao khung gio nao trong ngay va luu luong truy cap loi do den tu nhung quoc gia, thanh pho nao?
## Nguon du lieu
- `logfiles.log` (kich thuoc giai nen ~242 MB, dat tai `data/raw/logfiles.log`): nhat ky truy cap dia chi IP, thoi diem truy cap, yeu cau, ma trang thai va kich thuoc phan hoi
- `geolite2-city-ipv4.cvs` (kich thuoc giai nen ~253 MB, dat tai data/external/geolite2-city-ipv4.cvs`): bang du lieu dia ly IPv4 dung de xa IP sang thong tin dia ly
## Cach chay
## Cau truc thu muc
```
nhom04_nhat_ky_truy_cap_va_du_lieu_dinh_vi_ip/
|-- README.md 
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py 
|-- .gitignore
|-- data/
| |-- raw/ 
| |-- external/ 
| |-- interim/
| |-- processed/ 
| `--(ignore by git)
|-- src/
| `-- phan_tich_nhat_ky/
| |-- __init__.py 
| |-- cau_hinh.py 
| |-- lop_co_so.py 
| |-- nap.py 
| |-- lam_sach.py 
| |-- phan_tich.py hoi
| `-- bieu_do.py 
|-- tests/
| |-- du_lieu_mau/ 
| |-- test_nap.py
| |-- test_lam_sach.py
| |-- test_phan_tich.py
| `-- test_bieu_do.py
|-- notebooks/
| `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
| |-- hinh/ 
| |-- bang/ 
| |-- tom_tat.json
| `-- nhat_ky.log 
`-- tai_lieu/
|-- BAO_CAO.pdf
|-- SLIDE.pdf
`-- tu_dien_du_lieu.md
```
## Danh sach lop
| Ten lop | Tep chua no | Trach nhiem trong mot cau |
| :--- | :--- | :--- |
## Quyet dinh lam sach du lieu

## Ket qua chinh
## Moi truong
