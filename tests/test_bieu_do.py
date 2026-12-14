"""Kiem thu khau ve bieu do: ve_bieu_do va lop BoVeBieuDo (matplotlib dung backend Agg)."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # chay duoc tu moi thu muc
from PIL import Image

from phan_tich_nhat_ky.bieu_do import BoVeBieuDo, ve_bieu_do
from phan_tich_nhat_ky.cau_hinh import CauHinhDuAn
from phan_tich_nhat_ky.lop_co_so import DinhDangDuLieuError, ThieuCotError

matplotlib.use("Agg")   # backend khong can man hinh, de test chay duoc tren may chu/CI


@pytest.fixture
def df_sach_mau(cau_hinh: CauHinhDuAn) -> pd.DataFrame:
    """Bang sach + GeoIP: moi to hop (gio, nhom URL) co dung `nguong` request."""
    n = cau_hinh.lay("phan_tich", "nguong_toi_thieu_request")
    khoi = []
    for gio in (3, 15):
        for url, qg, tp, loi in (("/product/{id}", "IR", "Tehran", n // 5),
                                 ("/filter/{bo_loc}", "US", "Ashburn", n // 2),
                                 ("/", "IR", "Tehran", 0)):
            khoi.append(pd.DataFrame({
                "nhom_url": url, "quoc_gia": qg, "thanh_pho": tp,
                "ma_trang_thai": pd.array([500] * loi + [200] * (n - loi), dtype="Int16"),
                "thoi_gian": pd.Timestamp(f"2019-01-22 {gio:02d}:00", tz="Asia/Tehran")
                + pd.to_timedelta(np.arange(n), unit="s")}))
    return pd.concat(khoi, ignore_index=True)


def test_ve_bieu_do_ghi_ba_tep_png(df_sach_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Truong hop thuong: ghi du 3 anh png >= 150 dpi chi trong tmp_path, khong sua df."""
    truoc = df_sach_mau.copy(deep=True)
    thu_muc_ra = tmp_path / "hinh"
    cac_tep = ve_bieu_do(df_sach_mau, thu_muc_ra)
    assert [t.name for t in cac_tep] == ["h1_top_url.png", "h2_heatmap_gio.png",
                                         "h3_theo_quoc_gia.png"]
    assert {t.name for t in thu_muc_ra.iterdir()} == {t.name for t in cac_tep}
    for tep in cac_tep:
        with Image.open(tep) as anh:
            assert anh.format == "PNG" and round(anh.info["dpi"][0]) >= 150
    assert plt.get_fignums() == []   # figure tao ngoai pyplot nen khong bi giu lai
    pd.testing.assert_frame_equal(df_sach_mau, truoc)


@pytest.mark.parametrize("sua, loi, thong_diep", [
    (lambda df: df.iloc[0:0], DinhDangDuLieuError, "bang rong"),
    (lambda df: df.drop(columns="quoc_gia"), ThieuCotError, "quoc_gia"),
    (lambda df: df.assign(quoc_gia=pd.NA), DinhDangDuLieuError, "toan gia tri thieu"),
], ids=["bang_rong", "thieu_cot_bat_buoc", "cot_toan_gia_tri_thieu"])
def test_ve_bieu_do_ca_bien(df_sach_mau: pd.DataFrame, tmp_path: Path, sua,
                            loi: type[Exception], thong_diep: str) -> None:
    """Ca bien: bang rong, thieu cot, cot toan gia tri thieu; loi thi khong ghi tep nao."""
    with pytest.raises(loi, match=thong_diep):
        ve_bieu_do(sua(df_sach_mau), tmp_path / "hinh")
    assert not (tmp_path / "hinh").exists() and plt.get_fignums() == []


def test_ve_bieu_do_nhom_duoi_nguong_bao_loi_ro_rang(tmp_path: Path) -> None:
    """Ca bien: moi nhom deu duoi nguong request thi bao DinhDangDuLieuError, khong ghi tep."""
    df = pd.DataFrame({
        "nhom_url": ["/a", "/b"], "ma_trang_thai": pd.array([500, 200], dtype="Int16"),
        "thoi_gian": pd.to_datetime(["2019-01-22", "2019-01-23"]).tz_localize("Asia/Tehran"),
        "quoc_gia": ["IR", "US"], "thanh_pho": ["Tehran", "Ashburn"]})
    with pytest.raises(DinhDangDuLieuError, match="khong nhom nao du"):
        ve_bieu_do(df, tmp_path / "hinh")
    assert not (tmp_path / "hinh").exists()


def test_bo_ve_bieu_do_top_url_va_heatmap(cau_hinh: CauHinhDuAn,
                                          df_sach_mau: pd.DataFrame) -> None:
    """BoVeBieuDo: top URL xep dung thu tu, heatmap che o thieu, thieu cot thi bao loi."""
    bo_ve = BoVeBieuDo(cau_hinh)
    ax = bo_ve.ve_top_url(df_sach_mau).axes[0]
    assert len(ax.patches) == 3 and ax.get_xlim()[0] == 0
    assert [t.get_text() for t in ax.get_yticklabels()] == ["/filter/{bo_loc}",
                                                            "/product/{id}", "/"]
    assert ax.get_xlabel() and ax.get_ylabel() and ax.get_legend() is not None
    mang = bo_ve.ve_heatmap_gio(df_sach_mau).axes[0].images[0].get_array()
    mat_na = np.ma.getmaskarray(mang)
    assert mang[0, 3] == pytest.approx(50.0) and mang[1, 15] == pytest.approx(20.0)
    assert mang[2, 3] == 0 and not mat_na[2, 3]   # 0% that: khong che
    assert mat_na[0, 4] and mat_na[1, 0]          # gio khong co du request: che
    with pytest.raises(ThieuCotError):
        bo_ve.ve_top_url(df_sach_mau.drop(columns="ma_trang_thai"))