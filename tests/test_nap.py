from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import yaml

from phan_tich_nhat_ky.cau_hinh import CauHinhDuAn
from phan_tich_nhat_ky.lop_co_so import DinhDangDuLieuError, LoiDuAnNhatKy, ThieuCotError
from phan_tich_nhat_ky.nap import NapGeoIpCsv, NapHostnameCsv, BoPhanGiaiLog, NapNhatKyLog

THU_MUC_GOC = Path(__file__).resolve().parents[1]
TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"

TEP_LOG_MAU = THU_MUC_MAU / "access_tiny.log"
TEP_HOSTNAME_MAU = THU_MUC_MAU / "client_hostname_mini.csv"
TEP_GEOLITE_MAU = THU_MUC_MAU / "geolite_mini.csv"

DONG_LOG_A = (
    '54.36.149.41 - - [22/Jan/2019:03:56:14 +0330] '
    '"GET /product/10214 HTTP/1.1" 404 33617 "-" '
    '"Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)" "-"'
)
DONG_LOG_B = (
    '31.56.96.51 - - [22/Jan/2019:00:26:14 +0000] '
    '"GET /image/123 HTTP/1.1" 200 - "-" "Mozilla/5.0" "-"'
)
DONG_LOG_RAC = "day khong phai dong log hop le"
DONG_LOG_GIO_SAI = (
    '54.36.149.41 - - [99/Jan/2019:03:56:14 +0330] '
    '"GET /filter/27 HTTP/1.1" 200 1234 "-" "Mozilla/5.0" "-"'
)

def _tao_cau_hinh(kich_thuoc_khoi: int | None = None) -> CauHinhDuAn:
    """Doc cau_hinh.yaml that, cho phep doi tam kich_thuoc_khoi neu can"""
    du_lieu = yaml.safe_load((THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu.setdefault("phan_tich", {}).setdefault("nguong_ma_loi", 500) #can sua cau hinh
    if kich_thuoc_khoi is not None:
        du_lieu["nap"]["kich_thuoc_khoi"] = kich_thuoc_khoi
    return CauHinhDuAn(du_lieu, THU_MUC_GOC)


@pytest.fixture
def cau_hinh() -> CauHinhDuAn:
    return _tao_cau_hinh()


def _dem_dong(tep: Path) -> int:
    """Dem tong so dong trong mot tep van ban."""
    noi_dung = tep.read_text(encoding="utf-8", errors="replace")
    return len(noi_dung.splitlines())


def test_nap_geoip_thuong(cau_hinh: CauHinhDuAn, tmp_path: Path) -> None:
    """Nap geolite_mini.csv: du dong, du cot Int64, IP dau <= IP cuoi."""
    #Kiem tra tren tep mau geolite_mini.csv
    bang_mau = NapGeoIpCsv(cau_hinh, TEP_GEOLITE_MAU).nap()

    cot_goc = cau_hinh.lay("cot", "geolite")
    cot_ip_so = ["ip_bat_dau_so", "ip_ket_thuc_so"]
    cot_mong_doi = cot_goc + cot_ip_so

    assert len(bang_mau) == _dem_dong(TEP_GEOLITE_MAU)
    assert list(bang_mau.columns) == cot_mong_doi
    assert all(str(bang_mau[c].dtype) == "Int64" for c in cot_ip_so)
    assert bang_mau["ip_bat_dau_so"].notna().all()
    assert (bang_mau[cot_ip_so[0]] <= bang_mau[cot_ip_so[1]]).all()

    #Kiem tra: doi IP dung, giu so 0 dau, IP sai -> NA
    tep = tmp_path / "geo_tay.csv" 
    tep.write_text("1.2.3.0,1.2.3.255,VN,Ho Chi Minh,,Quan 1,07000,10.7769,106.7009,Asia/Ho_Chi_Minh\n"
        "255.255.255.0,255.255.255.255,AU,Victoria,,Moondarra,3825,-38.0248,146.3710,Australia/Melbourne\n"
        "abc,1.0.0.255,CN,,,,,34.7732,113.7220,Asia/Shanghai\n",
        encoding="utf-8",
    )
    bang_tay = NapGeoIpCsv(cau_hinh, tep).nap()
    assert len(bang_tay) == 3

    assert bang_tay.loc[0, "ip_bat_dau_so"] == 16909056
    assert bang_tay.loc[0, "ip_ket_thuc_so"] == 16909311
    assert bang_tay.loc[0, "ma_buu_dien"] == "07000"

    assert bang_tay.loc[1, "ip_bat_dau_so"] == 4294967040
    assert bang_tay.loc[1, "ip_ket_thuc_so"] == 4294967295
    assert bang_tay.loc[1, "ma_buu_dien"] == "3825"

    assert pd.isna(bang_tay.loc[2, "ip_bat_dau_so"])
    assert bang_tay.loc[2, "ip_ket_thuc_so"] == 16777471


def test_nap_hostname_thuong(cau_hinh: CauHinhDuAn, tmp_path: Path) -> None:
    """Nap hostname: chuyen chuoi thanh list that, 'Unknown host' thanh list rong."""
    bang_mau = NapHostnameCsv(cau_hinh, TEP_HOSTNAME_MAU).nap()
    assert list(bang_mau.columns) == cau_hinh.lay("cot", "hostname")
    for o in bang_mau["alias_list"]:
        assert isinstance(o, list)
    for o in bang_mau["address_list"]:
        assert isinstance(o, list)

    #Kiem tra: list that va loi 'Unknown host' -> []
    tep = tmp_path / "hostname_tay.csv"
    tep.write_text(
        "client,hostname,alias_list,address_list\n"
        "31.56.102.211,31-56-102-211.shatel.ir,['211.102.56.31.in-addr.arpa'],['31.56.102.211']\n"
        "5.123.144.95,5.123.144.95,[Errno 1] Unknown host,\n",
        encoding="utf-8",
    )

    bang = NapHostnameCsv(cau_hinh, tep).nap()
    assert bang.loc[0, "alias_list"] == ["211.102.56.31.in-addr.arpa"]
    assert bang.loc[0, "address_list"] == ["31.56.102.211"]
    assert bang.loc[1, "alias_list"] == []
    assert bang.loc[1, "address_list"] == []


def test_phan_giai_log_thuong(cau_hinh: CauHinhDuAn) -> None:
    """BoPhanGiaiLog: tach dong tho 10 truong va tach khoi doi kieu, mui gio, dem loi"""
    bo = BoPhanGiaiLog(cau_hinh)

    #Cat mot dong dung khuon: giu chuoi tho, khong doi khi co \n cuoi dong
    ban_ghi = bo.phan_giai_dong(DONG_LOG_A)
    assert set(ban_ghi) == set(BoPhanGiaiLog.COT)
    assert ban_ghi["ip"] == "54.36.149.41"
    assert ban_ghi["thoi_gian"] == "22/Jan/2019:03:56:14 +0330"
    assert ban_ghi["phuong_thuc"] == "GET"
    assert ban_ghi["duong_dan"] == "/product/10214"
    assert ban_ghi["ma_trang_thai"] == "404"
    assert ban_ghi["so_byte"] == "33617"
    assert "bingbot" in ban_ghi["user_agent"]
    assert bo.phan_giai_dong(DONG_LOG_A + "\n") == ban_ghi

    #Cat khoi 4 dong: giu dong hop le, doi kieu, dem loi
    bang = bo.phan_giai_khoi([DONG_LOG_A, DONG_LOG_B, DONG_LOG_RAC, DONG_LOG_GIO_SAI])
    assert len(bang) == 2
    assert list(bang["ip"]) == ["54.36.149.41", "31.56.96.51"]
    assert bo.so_dong_loi == 2
    assert list(bang.columns) == list(BoPhanGiaiLog.COT)

    assert str(bang["ma_trang_thai"].dtype) == "Int16"
    assert str(bang["so_byte"].dtype) == "Int64"
    assert bang.loc[0, "ma_trang_thai"] == 404
    assert bang.loc[0, "so_byte"] == 33617
    assert bang.loc[1, "so_byte"] == 0

    assert cau_hinh.lay("nap", "mui_gio_server") in str(bang["thoi_gian"].dtype)
    assert bang.loc[0, "thoi_gian"] == bang.loc[1, "thoi_gian"]
    assert bang.loc[0, "thoi_gian"].hour == 3
    assert bang.loc[0, "thoi_gian"].minute == 56

def test_nap_nhat_ky_log_thuong(cau_hinh: CauHinhDuAn, tmp_path: Path) -> None:
    """Nap access_tiny.log theo khoi va kiem tra tinh tay tren tep 5 dong"""

    #Tep mau: du cot, bao toan dong, doi kich thuoc khoi thi ket qua van khong doi
    bo_nap = NapNhatKyLog(cau_hinh, TEP_LOG_MAU)
    bang = bo_nap.nap()

    assert list(bang.columns) == list(BoPhanGiaiLog.COT)
    assert len(bang) > 0
    assert len(bang) + bo_nap.so_dong_khong_khop == _dem_dong(TEP_LOG_MAU)

    for kich_thuoc in (40, 7):
        bang_khac = NapNhatKyLog(_tao_cau_hinh(kich_thuoc), TEP_LOG_MAU).nap()
        assert bang_khac.equals(bang)

    #Tep 5 dong tinh tay: giu dong lap, truyen san BoPhanGiaiLog, reset dem khi nap lai
    tep = tmp_path / "log_tay.log"
    cac_dong = [DONG_LOG_A, DONG_LOG_RAC, DONG_LOG_B, DONG_LOG_GIO_SAI, DONG_LOG_A]
    tep.write_text("\n".join(cac_dong) + "\n", encoding="utf-8")

    bo_phan_giai = BoPhanGiaiLog(cau_hinh)
    bo_nap_tay = NapNhatKyLog(cau_hinh, tep, bo_phan_giai)
    bang_tay = bo_nap_tay.nap()

    assert len(bang_tay) == 3
    assert list(bang_tay["ip"]) == ["54.36.149.41", "31.56.96.51", "54.36.149.41"]
    assert bo_nap_tay.so_dong_khong_khop == 2
    assert bo_nap_tay.bo_phan_giai is bo_phan_giai
    assert bo_phan_giai.so_dong_loi == 2

    bo_nap_tay.nap()
    assert bo_nap_tay.so_dong_khong_khop == 2

def test_nap_ca_bien(cau_hinh: CauHinhDuAn, tmp_path: Path) -> None:
    """Ca bien chung cho 4 lop: thieu tep, tep rong, sai cot/khuon, regex hong, khoi 0."""
    ca_bien = [
        (NapGeoIpCsv, None, LoiDuAnNhatKy),
        (NapHostnameCsv, None, LoiDuAnNhatKy),
        (NapNhatKyLog, None, LoiDuAnNhatKy),
        (NapGeoIpCsv, "", ThieuCotError),
        (NapHostnameCsv, "", ThieuCotError),
        (NapNhatKyLog, "", ThieuCotError),
        (NapGeoIpCsv, "1.0.0.0,1.0.0.255,AU\n", ThieuCotError),
        (NapHostnameCsv, "client,hostname\n1.1.1.1,a\n", ThieuCotError),
        (NapGeoIpCsv, "1,2,3,4,5,6,7,8,9,10,11\n", DinhDangDuLieuError),
        (NapNhatKyLog, "rac 1\nrac 2\n", DinhDangDuLieuError),
    ]
    for lop, noi_dung, loi_mong_doi in ca_bien:
        if noi_dung is None:
            tep = tmp_path / "khong_co.txt"
        else:
            tep = tmp_path / "tep_thu.txt"
            tep.write_text(noi_dung, encoding="utf-8")

        with pytest.raises(loi_mong_doi) as thong_tin:
            lop(cau_hinh, tep).nap()
        assert thong_tin.type is loi_mong_doi

    # Kich thuoc khoi 0 -> LoiDuAnNhatKy
    cau_hinh_khoi_0 = _tao_cau_hinh()
    cau_hinh_khoi_0._du["nap"]["kich_thuoc_khoi"] = 0
    with pytest.raises(LoiDuAnNhatKy):
        NapNhatKyLog(cau_hinh_khoi_0, TEP_LOG_MAU).nap()

    # Ca bien cua BoPhanGiaiLog
    bo = BoPhanGiaiLog(cau_hinh)
    with pytest.raises(DinhDangDuLieuError) as thong_tin:
        bo.phan_giai_dong(DONG_LOG_RAC, so_dong=5)
    assert thong_tin.value.dong == 5

    bang_rac = bo.phan_giai_khoi([DONG_LOG_RAC, DONG_LOG_RAC])
    assert bang_rac.empty
    assert list(bang_rac.columns) == list(BoPhanGiaiLog.COT)
    assert bo.so_dong_loi == 2

    assert bo.phan_giai_khoi([]).empty
    assert bo.so_dong_loi == 2

    with pytest.raises(LoiDuAnNhatKy):
        BoPhanGiaiLog(cau_hinh, mau_dong_log="(thieu dong ngoac")

    assert BoPhanGiaiLog().phan_giai_dong(DONG_LOG_A)["ip"] == "54.36.149.41"