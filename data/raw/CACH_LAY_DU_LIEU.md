# Cach lay du lieu tho

Tep nay ghi duong dan tai, kich thuoc va ma bam SHA-256 de tai lai va doi chieu.
Du lieu duoc tai ngay 19/11/2026.

## Ba tep du lieu

| Tep | Dat vao | Kich thuoc (byte) | Kich thuoc (xap xi) | So dong | Giay phep |
|---|---|---|---|---|---|
| `access.log` | `data/raw/` | 3502440823 | 3,34 GB | 10.365.152 | CC0 - Public Domain |
| `geolite2-city-ipv4.csv` | `data/external/` | 252857860 | 241 MB | 2.823.586 | CC BY 4.0 |
| `client_hostname.csv` | `data/external/` | 13453944 | 12,8 MB | 258.445 | CC0 - Public Domain |

### Ma bam SHA-256

| Tep | SHA-256 |
|---|---|
| `access.log` | `552FEDF1865952F600D72675D88000C63162D63F080E52F667282BB689D75112` |
| `geolite2-city-ipv4.csv` | `705BE6A145B48AE3F51348A34FB35C4DABAE78A81B8AD164B2481A1B781ED48D` |
| `client_hostname.csv` | `9723B4B40A491F02F235832DA2A39495ADA72B71DB5603BBF65438C63A988229` |

## Nguon tai

Khong can dang nhap Kaggle. Ca hai nguon deu tai ve duoi dang tep `.zip`.

1. **`access.log` va `client_hostname.csv`** (cung mot bo du lieu, giay phep CC0):
   https://www.kaggle.com/datasets/eliasdabbas/web-server-access-logs
2. **`geolite2-city-ipv4.csv`** (giay phep CC BY 4.0): bo du lieu Kaggle **"Global IP Dataset by Location 2023"**,
   mo tu notebook https://www.kaggle.com/code/joebeachcapital/global-ips-by-location-data-import
   (muc Datasets cua notebook). Bo nay co 4 tep, chi dung tep `geolite2-city-ipv4.csv`.
   <!-- DIEN VAO: duong dan truc tiep den trang dataset "Global IP Dataset by Location 2023" -->
   Duong dan dataset: `<DIEN_LINK_DATASET>`

## Cac buoc

1. Tai cac tep `.zip` tu hai nguon tren.
2. Giai nen. Chi lay ba tep trong bang tren, bo qua cac tep khac.
3. Dat tep vao dung thu muc (khong sua noi dung, khong mo bang Excel roi luu lai):

```text
data/
|-- raw/
|   `-- access.log
`-- external/
    |-- geolite2-city-ipv4.csv
    `-- client_hostname.csv
```

4. Kiem tra bang cac lenh duoi day (PowerShell), roi doi chieu voi bang SHA-256 o tren.

## Kiem tra

```powershell
(Get-Item .\data\raw\access.log).Length
(Get-Item .\data\external\geolite2-city-ipv4.csv).Length
(Get-Item .\data\external\client_hostname.csv).Length

(Get-FileHash .\data\raw\access.log -Algorithm SHA256).Hash
(Get-FileHash .\data\external\geolite2-city-ipv4.csv -Algorithm SHA256).Hash
(Get-FileHash .\data\external\client_hostname.csv -Algorithm SHA256).Hash
```

Kich thuoc phai bang cac so byte trong bang. Neu SHA-256 khac, tep da bi sua hoac nguon da cap nhat sau
ngay 19/11/2026; khi do hay tai lai.

## Ghi chu

- `data/raw/` chi doc: khong dong ma nao ghi vao thu muc nay.
- `data/` nam trong `.gitignore` nen khong duoc dua len GitHub.
- Sau khi dat tep dung cho, chay `python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml` (xem `README.md`).
