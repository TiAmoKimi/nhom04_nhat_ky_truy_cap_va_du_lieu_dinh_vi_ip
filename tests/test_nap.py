from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import yaml

from phan_tich_nhat_ky.cau_hinh import CauHinhDuAn
from phan_tich_nhat_ky.nap import NapGeoIpCsv, NapHostnameCsv

THU_MUC_GOC = Path(__file__).resolve().parents[1]
TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"

TEP_LOG_MAU = THU_MUC_MAU / "access_tiny.log"
TEP_HOSTNAME_MAU = THU_MUC_MAU / "client_hostname_mini.csv"
TEP_GEOLITE_MAU = THU_MUC_MAU / "geolite_mini.csv"

def _tao_cau_hinh(kich_thuoc_khoi: int | None = None) -> CauHinhDuAn:
    """Doc cau_hinh.yaml that, cho phep doi tam kich_thuoc_khoi neu can"""
    du_lieu = yaml.safe_load((THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu["phan_tich"].setdefault("nguong_ma_loi", 500)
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
