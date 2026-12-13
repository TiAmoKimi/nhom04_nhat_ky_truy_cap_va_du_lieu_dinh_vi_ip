"""Kiem thu khau lam sach: lam_sach, thong_ke_lam_sach, BoLamSachDuLieu, BoChuanHoaUrl, BoLocBot."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from phan_tich_nhat_ky.lam_sach import (BoChuanHoaUrl, BoLamSachDuLieu, BoLocBot, lam_sach,
                                        thong_ke_lam_sach)
from phan_tich_nhat_ky.lop_co_so import DinhDangDuLieuError, ThieuCotError
from phan_tich_nhat_ky.nap import nap_du_lieu

THOI_GIAN = '[22/Jan/2019:03:56:14 +0330]'
UA_WIN = "Mozilla/5.0 (Windows NT 10.0)"
UA_GOOGLE = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
UA_BING = "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)"
HOST_GOOGLE = "crawl-66-249-66-194.googlebot.com"
# (ip, phuong_thuc, duong_dan, status, byte, referer, user_agent); dong 5 giong het dong 0
DONG_TAY = [("1.1.1.1", "get", "/product/1/a", "200", "100", "-", UA_WIN),
            ("2.2.2.2", "GET", "/product/2/b", "404", "-", "-", "Mozilla/5.0 (Android 8; Mobile)"),
            ("3.3.3.3", "POST", "/image/10/productModel/150x150", "500", "20", "http://x", "-"),
            ("4.4.4.4", "get", "/product/3/c?x=1", "200", "30", "-", UA_GOOGLE),
            ("5.5.5.5", "GET", "/", "200", "40", "-", "UA"),
            ("1.1.1.1", "get", "/product/1/a", "200", "100", "-", UA_WIN)]


@pytest.fixture
def bang_tho(tmp_path: Path) -> pd.DataFrame:
    """Bang tho 6 dong nap tu tep log nho co dap an tinh tay (dong cuoi trung dong dau)."""
    dong = [f'{ip} - - {THOI_GIAN} "{pt} {url} HTTP/1.1" {st} {byte} "{ref}" "{ua}" "-"'
            for ip, pt, url, st, byte, ref, ua in DONG_TAY]
    tep = tmp_path / "access_tay.log"
    tep.write_text("\n".join(dong) + "\n", encoding="utf-8")
    return nap_du_lieu(tep)


def test_lam_sach_log_mau(df_log_mau: pd.DataFrame) -> None:
    """Truong hop thuong: khong sua df vao, goi hai lan ra cung ket qua, them cot moi, du dong."""
    truoc = df_log_mau.copy(deep=True)
    sau = lam_sach(df_log_mau)
    pd.testing.assert_frame_equal(df_log_mau, truoc)
    pd.testing.assert_frame_equal(sau, lam_sach(df_log_mau))
    assert len(sau) == len(truoc)
    assert {"duong_dan_chuan", "nhom_url", "loai_thiet_bi", "la_bot"} <= set(sau.columns)
    assert str(sau["ma_trang_thai"].dtype) == "Int64"
    assert str(sau["thoi_gian"].dt.tz) == "Asia/Tehran"
    assert sau.notna().all().all()
    assert sau["la_bot"].any() and not sau["la_bot"].all()
    assert (sau["nhom_url"] == "/image/{id}/productModel/{size}").any()

