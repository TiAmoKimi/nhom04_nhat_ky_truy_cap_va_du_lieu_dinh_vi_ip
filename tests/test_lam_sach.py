"""Kiem thu BoLamSachDuLieu, BoChuanHoaUrl, BoLocBot va thong ke lam sach."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # chay duoc tu moi thu muc

from phan_tich_nhat_ky.cau_hinh import CauHinhDuAn  # noqa: E402
from phan_tich_nhat_ky.lam_sach import (BoChuanHoaUrl, BoLamSachDuLieu, BoLocBot,
                                        thong_ke_lam_sach)
from phan_tich_nhat_ky.lop_co_so import ThieuCotError  # noqa: E402

THOI_GIAN_LOG = "22/Jan/2019:03:56:14 +0330"
UA_WIN = "Mozilla/5.0 (Windows NT 10.0)"
UA_DI_DONG = "Mozilla/5.0 (Android 8; Mobile)"
UA_GOOGLE = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
UA_BING = "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)"
HOST_GOOGLE = "crawl-66-249-66-194.googlebot.com"

# (ip, phuong_thuc, duong_dan, ma_trang_thai, so_byte, referer, user_agent); dong 5 giong het dong 0
DONG_TAY = [("1.1.1.1", "get", "/product/1/a", "200", "100", "-", UA_WIN),
            ("2.2.2.2", "GET", "/product/2/b", "404", "-", "-", UA_DI_DONG),
            ("3.3.3.3", "POST", "/image/10/productModel/150x150", "500", "20", "http://x", "-"),
            ("4.4.4.4", "get", "/product/3/c?x=1", "200", "30", "-", UA_GOOGLE),
            ("5.5.5.5", "GET", "/", "200", "4x0", "-", "UA"),
            ("1.1.1.1", "get", "/product/1/a", "200", "100", "-", UA_WIN)]


def lay_cau_hinh():
    """Doc cau_hinh.yaml o thu muc goc kho ma."""
    return CauHinhDuAn.tai_cau_hinh()


def tao_bang_tho():
    """Bang tho 6 dong co dap an tinh tay: cot chu la chuoi, thoi_gian da la datetime."""
    bang = pd.DataFrame(DONG_TAY, columns=["ip", "phuong_thuc", "duong_dan", "ma_trang_thai",
                                           "so_byte", "referer", "user_agent"])
    gio = pd.Timestamp("2019-01-22 03:56:14", tz="Asia/Tehran")
    return bang.assign(thoi_gian=gio, giao_thuc="HTTP/1.1", x_forwarded="-")


def test_bo_lam_sach_du_lieu_khong_sua_df_dau_vao():
    """Cac buoc lam sach tra ve bang moi, bang dau vao giu nguyen."""
    cau_hinh = lay_cau_hinh()
    df = tao_bang_tho()
    ban_dau = df.copy()
    bo = BoLamSachDuLieu(cau_hinh)
    bo.chay_tat_ca(df)
    bo.loai_ban_ghi_trung(df)
    assert df.equals(ban_dau)


def test_bo_lam_sach_du_lieu_xu_ly_gia_tri_thieu():
    """'-' thanh thieu roi duoc dien; dong thieu cot bat buoc bi loai."""
    cau_hinh = lay_cau_hinh()
    bo = BoLamSachDuLieu(cau_hinh)
    sau = bo.xu_ly_gia_tri_thieu(bo.ep_kieu(tao_bang_tho()))
    assert len(sau) == 6
    assert sau["so_byte"].tolist() == [100, 0, 20, 30, 0, 100]
    assert sau["referer"].tolist() == ["(khong co)"] * 2 + ["http://x"] + ["(khong co)"] * 3
    assert sau["user_agent"].iloc[2] == "(khong ro)"
    assert sau["x_forwarded"].tolist() == ["(khong co)"] * 6
    assert sau.isna().sum().sum() == 0
    df = tao_bang_tho()
    df.loc[2, "ip"] = "-"
    sau = bo.xu_ly_gia_tri_thieu(bo.ep_kieu(df))
    assert sau["ip"].tolist() == ["1.1.1.1", "2.2.2.2", "4.4.4.4", "5.5.5.5", "1.1.1.1"]


def test_bo_lam_sach_du_lieu_loai_ban_ghi_trung():
    """Dong trung giu dong dau tien, giu nguyen chi so cua cac dong con lai."""
    cau_hinh = lay_cau_hinh()
    df = tao_bang_tho()
    sau = BoLamSachDuLieu(cau_hinh).loai_ban_ghi_trung(df)
    assert df.duplicated().sum() == 1
    assert len(sau) == 5
    assert sau.index.tolist() == [0, 1, 2, 3, 4]
    assert sau.duplicated().sum() == 0


def test_bo_lam_sach_du_lieu_ep_kieu():
    """Ep kieu dung; gia tri khong ep duoc thanh thieu; bang dau vao khong doi."""
    cau_hinh = lay_cau_hinh()
    df = pd.DataFrame({"ma_trang_thai": ["200", "abc"], "so_byte": ["5", "-"],
                       "thoi_gian": [THOI_GIAN_LOG, "sai"]})
    sau = BoLamSachDuLieu(cau_hinh).ep_kieu(df)
    assert sau["ma_trang_thai"].iloc[0] == 200
    assert sau["ma_trang_thai"].isna().tolist() == [False, True]
    assert sau["so_byte"].isna().tolist() == [False, True]
    assert str(sau["thoi_gian"].dtype).startswith("datetime64")
    assert sau["thoi_gian"].isna().tolist() == [False, True]
    assert sau["thoi_gian"].dt.hour.iloc[0] == 3
    assert df["ma_trang_thai"].tolist() == ["200", "abc"]


def test_bo_chuan_hoa_url_gom_mau_duong_dan():
    """Gom URL ve mau (bo query, doi ID/kich thuoc/bo loc); khong sua df vao; thieu cot bao loi."""
    cau_hinh = lay_cau_hinh()
    cac_url = ["/image/60844/productModel/200x200", "/m/product/32574/62991/ten-sp",
               "/filter/b41,b665,p56", "/m/filter/b2,p6?page=2", "/ajaxFilter/p65,b1?page=1",
               "/m/browse/gas-heater/abc", "/static/images/amp/blog.png", "/"]
    df = pd.DataFrame({"duong_dan": cac_url})
    ket = BoChuanHoaUrl(cau_hinh).phan_nhom_url(df)
    assert ket["nhom_url"].tolist() == [
        "/image/{id}/productModel/{size}", "/m/product/{id}", "/filter/{bo_loc}",
        "/m/filter/{bo_loc}", "/ajaxFilter/{bo_loc}", "/m/browse/{nhom}",
        "/static/images/amp/blog.png", "/"]
    assert list(df.columns) == ["duong_dan"]
    giai_ma = BoChuanHoaUrl.giai_ma_url(pd.Series(["/a%20b?x=1#f"]))
    assert giai_ma.tolist() == ["/a b"]
    with pytest.raises(ThieuCotError):
        BoChuanHoaUrl(cau_hinh).phan_nhom_url(pd.DataFrame({"ip": ["1.1.1.1"]}))


def test_bo_loc_bot_nhan_dien_googlebot_bingbot():
    """Nhan dien bot tu user-agent va hostname; chi danh dau, khong loai dong; thieu cot bao loi."""
    cau_hinh = lay_cau_hinh()
    bo = BoLocBot(cau_hinh)
    ua = pd.Series([UA_GOOGLE, UA_BING, UA_WIN])
    assert bo.nhan_dien_tu_user_agent(ua).tolist() == [True, True, False]
    ten = pd.Series([HOST_GOOGLE, "msnbot-40-77-167-129.search.msn.com", "host.example.ir"])
    assert bo.nhan_dien_tu_hostname(ten).tolist() == [True, True, False]
    df = pd.DataFrame({"ip": ["66.249.66.194", "1.1.1.1", "40.77.167.129"],
                       "user_agent": [UA_WIN, UA_WIN, UA_BING]})
    hostname = pd.DataFrame({"client": ["66.249.66.194", "1.1.1.1"],
                             "hostname": [HOST_GOOGLE, "host.example.ir"]})
    ket = bo.loc_bot(df, hostname)
    assert ket["la_bot"].tolist() == [True, False, True]
    assert len(ket) == len(df)
    assert "la_bot" not in df.columns
    with pytest.raises(ThieuCotError):
        bo.loc_bot(df.drop(columns="user_agent"))


def test_thong_ke_lam_sach_so_tay():
    """Bat bien: bon so lieu khop dap an tinh tay tren bang tho.

    gia_tri_thieu 13 = referer 5 + so_byte 1 + user_agent 1 + x_forwarded 6.
    ban_ghi_trung 0: quy trinh khong loai dong trung nen truoc va sau cung 1 dong trung.
    kieu_sai 1: o so_byte '4x0' khong ep duoc thanh so.
    danh_muc_chuan_hoa 3 = phuong_thuc 3 -> 2 (1) + user_agent 4 -> loai_thiet_bi 4 (0)
                           + duong_dan 5 -> nhom_url 3 (2).
    """
    cau_hinh = lay_cau_hinh()
    truoc = tao_bang_tho()
    sach = BoLamSachDuLieu(cau_hinh).chay_tat_ca(truoc)
    sau = BoChuanHoaUrl(cau_hinh).phan_nhom_url(sach)
    ket = thong_ke_lam_sach(truoc, sau)
    assert ket == {"gia_tri_thieu": 13, "ban_ghi_trung": 0, "kieu_sai": 1,
                   "danh_muc_chuan_hoa": 3}
    for gia_tri in ket.values():
        assert isinstance(gia_tri, int)
