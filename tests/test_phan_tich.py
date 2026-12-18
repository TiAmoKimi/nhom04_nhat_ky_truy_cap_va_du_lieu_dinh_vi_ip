"""Kiem thu BoPhanTichNhatKy bang bang mau 12 dong co dap an tinh tay.

Bang mau (ma_trang_thai, nhom_url, gio, quoc_gia, thanh_pho); None = khong ro dia ly.
Loi 5xx: 500, 503, 502, 500 -> 4 loi (ma 404 khong phai loi 5xx).
- Theo URL:       P 4/2, F 3/1, I 3/1, A 2/0
- Theo gio:       3h: 4/1, 4h: 4/2, 5h: 4/1
- Theo quoc gia:  IR 7/2, US 3/1 (bo 2 dong khong ro)
- Theo thanh pho: (IR, Tehran) 4/2, (IR, Shiraz) 3/0, (US, Seattle) 3/1
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from phan_tich_nhat_ky.cau_hinh import CauHinhDuAn
from phan_tich_nhat_ky.lop_co_so import DinhDangDuLieuError, LoiDuAnNhatKy, ThieuCotError
from phan_tich_nhat_ky.phan_tich import BoPhanTichNhatKy

THU_MUC_GOC = Path(__file__).resolve().parents[1]
TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"

URL_P = "/product/{id}"
URL_F = "/filter/{bo_loc}"
URL_I = "/image/{id}/x"
URL_A = "/ajaxFilter/{bo_loc}"

HANG_MAU = [
    (200, URL_P, 3, "IR", "Tehran"),
    (500, URL_P, 3, "IR", "Tehran"),
    (503, URL_P, 4, "US", "Seattle"),
    (200, URL_P, 4, "US", "Seattle"),
    (200, URL_F, 3, "IR", "Tehran"),
    (200, URL_F, 5, None, None),
    (502, URL_F, 5, None, None),
    (404, URL_I, 3, "IR", "Shiraz"),
    (500, URL_I, 4, "IR", "Tehran"),
    (200, URL_I, 4, "US", "Seattle"),
    (200, URL_A, 5, "IR", "Shiraz"),
    (200, URL_A, 5, "IR", "Shiraz"),
]


def _tao_cau_hinh(nguong: int = 1, top_n: int = 10) -> CauHinhDuAn:
    """Doc cau_hinh.yaml that, doi tam nguong toi thieu va top_n cho bai test."""
    du_lieu = yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8"))
    du_lieu["phan_tich"]["nguong_toi_thieu_request"] = nguong
    du_lieu["phan_tich"]["top_n"] = top_n
    return CauHinhDuAn(du_lieu, THU_MUC_GOC)


def _ten_cot(cau_hinh: CauHinhDuAn) -> dict[str, str]:
    """Lay ten cac cot tu muc phan_tich.cot trong cau_hinh.yaml."""
    ten = ("ma_trang_thai", "thoi_gian", "url", "quoc_gia", "thanh_pho")
    return {k: cau_hinh.lay("phan_tich", "cot", k) for k in ten}


@pytest.fixture
def cau_hinh() -> CauHinhDuAn:
    return _tao_cau_hinh()


@pytest.fixture
def bang_mau(cau_hinh: CauHinhDuAn) -> pd.DataFrame:
    """Tao bang 12 dong da lam sach va ghep GeoIP."""
    cot = _ten_cot(cau_hinh)
    cot_bang = [cot["ma_trang_thai"], cot["url"], "gio", cot["quoc_gia"], cot["thanh_pho"]]
    bang = pd.DataFrame(HANG_MAU, columns=cot_bang)
    bang[cot["ma_trang_thai"]] = bang[cot["ma_trang_thai"]].astype("Int16")

    nhan = cau_hinh.lay("lam_sach", "geo", "nhan_khong_ro")
    bang[cot["quoc_gia"]] = bang[cot["quoc_gia"]].fillna(nhan)
    bang[cot["thanh_pho"]] = bang[cot["thanh_pho"]].fillna(nhan)
    bang[cot["thoi_gian"]] = [
        pd.Timestamp(f"2019-01-22 {gio:02d}:10:00", tz="Asia/Tehran")
        for gio in bang.pop("gio")
    ]
    return bang


def test_tinh_ty_le_loi_va_top_url(cau_hinh: CauHinhDuAn, bang_mau: pd.DataFrame) -> None:
    """Kiem tra tinh ty le loi theo URL, ep kieu chuoi, loc nguong va top_n."""
    cot = _ten_cot(cau_hinh)
    bo = BoPhanTichNhatKy(cau_hinh)
    bang_goc = bang_mau.copy()

    #Tinh ty le loi
    bang = bo.tinh_ty_le_loi(bang_mau, [cot["url"]])
    assert list(bang.columns) == [cot["url"], "so_request", "so_loi", "ty_le_loi", "ty_le_trong_loi"]
    assert list(bang[cot["url"]]) == [URL_P, URL_F, URL_I, URL_A]
    assert list(bang["so_request"]) == [4, 3, 3, 2]
    assert list(bang["so_loi"]) == [2, 1, 1, 0]
    assert list(bang["ty_le_loi"]) == [0.5, 1 / 3, 1 / 3, 0.0]
    assert list(bang["ty_le_trong_loi"]) == [0.5, 0.25, 0.25, 0.0]
    assert bang_mau.equals(bang_goc)  # khong sua bang dau vao

    #Ma trang thai dang chuoi ("500") van cho cung ket qua
    bang_chu = bang_mau.copy()
    bang_chu[cot["ma_trang_thai"]] = bang_chu[cot["ma_trang_thai"]].astype(str)
    assert list(bo.tinh_ty_le_loi(bang_chu, [cot["url"]])["so_loi"]) == [2, 1, 1, 0]

    #Loc nguong toi thieu va cat top_n
    bang4 = BoPhanTichNhatKy(_tao_cau_hinh(nguong=4)).tinh_ty_le_loi(bang_mau, [cot["url"]])
    assert list(bang4[cot["url"]]) == [URL_P]
    assert list(bang4["ty_le_trong_loi"]) == [0.5]
    assert BoPhanTichNhatKy(_tao_cau_hinh(nguong=5)).tinh_ty_le_loi(bang_mau, [cot["url"]]).empty

    top = BoPhanTichNhatKy(_tao_cau_hinh(nguong=1, top_n=2)).top_url_loi(bang_mau)
    assert list(top[cot["url"]]) == [URL_P, URL_F]


def test_loi_theo_gio_va_dia_ly(cau_hinh: CauHinhDuAn, bang_mau: pd.DataFrame) -> None:
    """Kiem tra thong ke theo gio (tang dan) va theo dia ly (bo nhan khong ro)."""
    cot = _ten_cot(cau_hinh)
    bo = BoPhanTichNhatKy(cau_hinh)
    nhan = cau_hinh.lay("lam_sach", "geo", "nhan_khong_ro")

    #Theo gio va chia them theo quoc gia
    gio = bo.loi_theo_gio(bang_mau)
    assert list(gio["gio"]) == [3, 4, 5]
    assert list(gio["so_loi"]) == [1, 2, 1]
    assert list(gio["ty_le_loi"]) == [0.25, 0.5, 0.25]
    assert bo.loi_theo_gio(bang_mau, [cot["quoc_gia"]])["so_request"].sum() == 12

    #Theo quoc gia
    nuoc = bo.loi_theo_dia_ly(bang_mau, "quoc_gia")
    assert list(nuoc[cot["quoc_gia"]]) == ["US", "IR"]
    assert list(nuoc["so_request"]) == [3, 7]
    assert list(nuoc["ty_le_loi"]) == [1 / 3, 2 / 7]
    assert list(nuoc["ty_le_trong_loi"]) == [1 / 3, 2 / 3]
    assert nhan not in list(nuoc[cot["quoc_gia"]])

    #Theo thanh pho
    thanh_pho = bo.loi_theo_dia_ly(bang_mau, "thanh_pho")
    ten = list(zip(thanh_pho[cot["quoc_gia"]], thanh_pho[cot["thanh_pho"]]))
    assert ten == [("IR", "Tehran"), ("US", "Seattle"), ("IR", "Shiraz")]
    assert list(thanh_pho["so_loi"]) == [2, 1, 0]


def test_tra_loi_tong_hop(cau_hinh: CauHinhDuAn, bang_mau: pd.DataFrame) -> None:
    """Kiem tra tu dien tra loi khop dap an tinh tay, ghi duoc JSON va cac ca dac biet."""
    cot = _ten_cot(cau_hinh)
    bo = BoPhanTichNhatKy(_tao_cau_hinh(nguong=3, top_n=2))

    ket_qua = bo.tra_loi(bang_mau)
    mong_doi = {
        "tong_request": 12,
        "tong_loi_5xx": 4,
        "ty_le_loi_chung": 0.3333,
        "nguong_toi_thieu_request": 3,
        "top_url_loi": f"{URL_P}; {URL_F}",
        "url_ty_le_cao_nhat": URL_P, "url_ty_le_cao_nhat_gia_tri": 0.5,
        "url_nhieu_loi_nhat": URL_P, "url_nhieu_loi_nhat_gia_tri": 2,
        "gio_ty_le_cao_nhat": "4", "gio_ty_le_cao_nhat_gia_tri": 0.5,
        "gio_nhieu_loi_nhat": "4", "gio_nhieu_loi_nhat_gia_tri": 2,
        "quoc_gia_ty_le_cao_nhat": "US", "quoc_gia_ty_le_cao_nhat_gia_tri": 0.3333,
        "quoc_gia_nhieu_loi_nhat": "IR", "quoc_gia_nhieu_loi_nhat_gia_tri": 2,
        "thanh_pho_ty_le_cao_nhat": "IR, Tehran", "thanh_pho_ty_le_cao_nhat_gia_tri": 0.5,
        "thanh_pho_nhieu_loi_nhat": "IR, Tehran", "thanh_pho_nhieu_loi_nhat_gia_tri": 2,
    }
    assert ket_qua == mong_doi
    json.dumps(ket_qua)  # dam bao khong con kieu so cua numpy

    #Ca khong co loi 5xx va ca nguong qua cao
    bang_sach = bang_mau.copy()
    bang_sach[cot["ma_trang_thai"]] = 200
    ket_sach = bo.tra_loi(bang_sach)
    assert ket_sach["tong_loi_5xx"] == 0 and ket_sach["url_nhieu_loi_nhat"] is None

    ket_cao = BoPhanTichNhatKy(_tao_cau_hinh(nguong=100)).tra_loi(bang_mau)
    assert ket_cao["top_url_loi"] == "" and ket_cao["url_nhieu_loi_nhat"] is None


def test_ca_bien_va_ngoai_le(cau_hinh: CauHinhDuAn, bang_mau: pd.DataFrame) -> None:
    """Kiem tra cac tinh huong loi dau vao: rong, thieu cot, sai kieu va tham so sai."""
    cot = _ten_cot(cau_hinh)
    bo = BoPhanTichNhatKy(cau_hinh)
    theo_url = [cot["url"]]
    nhan = cau_hinh.lay("lam_sach", "geo", "nhan_khong_ro")

    #Bang rong -> DinhDangDuLieuError
    with pytest.raises(DinhDangDuLieuError):
        bo.tinh_ty_le_loi(bang_mau.iloc[0:0], theo_url)

    #Thieu cot -> ThieuCotError kem ten cot thieu
    with pytest.raises(ThieuCotError) as loi_cot:
        bo.tinh_ty_le_loi(bang_mau.drop(columns=[cot["url"]]), theo_url)
    assert loi_cot.value.cot_thieu == [cot["url"]]

    #Cot toan gia tri thieu -> DinhDangDuLieuError
    bang_thieu = bang_mau.copy()
    bang_thieu[cot["ma_trang_thai"]] = pd.NA
    with pytest.raises(DinhDangDuLieuError):
        bo.tinh_ty_le_loi(bang_thieu, theo_url)

    #Danh sach cot nhom rong -> LoiDuAnNhatKy
    with pytest.raises(LoiDuAnNhatKy) as loi_nhom:
        bo.tinh_ty_le_loi(bang_mau, [])
    assert loi_nhom.type is LoiDuAnNhatKy

    #Thoi_gian chua phai datetime -> DinhDangDuLieuError
    bang_chuoi = bang_mau.copy()
    bang_chuoi[cot["thoi_gian"]] = "2019-01-22 03:10:00"
    with pytest.raises(DinhDangDuLieuError):
        bo.loi_theo_gio(bang_chuoi)

    # Vi tri dia ly sai -> LoiDuAnNhatKy
    with pytest.raises(LoiDuAnNhatKy) as loi_muc:
        bo.loi_theo_dia_ly(bang_mau, "tinh")
    assert loi_muc.type is LoiDuAnNhatKy

    #Toan bo dong deu khong ro vi tri -> DinhDangDuLieuError
    bang_khong_ro = bang_mau.copy()
    bang_khong_ro[cot["quoc_gia"]] = nhan
    with pytest.raises(DinhDangDuLieuError):
        bo.loi_theo_dia_ly(bang_khong_ro, "quoc_gia")