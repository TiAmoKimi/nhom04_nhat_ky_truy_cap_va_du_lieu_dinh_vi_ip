"""Lop phan tich nhat ky: ty le loi 5xx theo URL, khung gio, quoc gia va thanh pho."""

from __future__ import annotations

import logging

import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import DinhDangDuLieuError, LoiDuAnNhatKy, ThieuCotError

_LOG = logging.getLogger(__name__)


def _ghi_log(buoc: str, vao: int, ra: int, ly_do: str) -> None:
    _LOG.info("[phan_tich] %s: vao %d, ra %d, loai %d (%s)", buoc, vao, ra, vao - ra, ly_do)


class BoPhanTichNhatKy:
    """Tra loi ba tang cua cau hoi: URL loi 5xx, khung gio loi, quoc gia/thanh pho gui loi.

    Moi phuong thuc nhan bang nhat ky DA LAM SACH (BoLamSachDuLieu, BoChuanHoaUrl) va DA
    GHEP GeoIP (BoGhepGeoIp); ten cot lay tu phan_tich.cot trong cau_hinh.yaml. Phuong thuc
    khong sua bang dau vao va tra ve bang moi.
    """

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Nhan cau hinh (quan he chua) va doc cac nguong phan tich."""
        self.cau_hinh = cau_hinh
        self._ma_loi: list[int] = cau_hinh.lay("phan_tich", "ma_loi_5xx")

        self._nguong: int = cau_hinh.lay("phan_tich", "nguong_toi_thieu_request")
        self._top_n: int = cau_hinh.lay("phan_tich", "top_n")
        self._nhan_khong_ro: str = cau_hinh.lay("lam_sach", "geo", "nhan_khong_ro")

        self._cot_ma: str = cau_hinh.lay("phan_tich", "cot", "ma_trang_thai")
        self._cot_thoi_gian: str = cau_hinh.lay("phan_tich", "cot", "thoi_gian")
        self._cot_url: str = cau_hinh.lay("phan_tich", "cot", "url")
        self._cot_quoc_gia: str = cau_hinh.lay("phan_tich", "cot", "quoc_gia")
        self._cot_thanh_pho: str = cau_hinh.lay("phan_tich", "cot", "thanh_pho")

    def _kiem_tra_dau_vao(self, df: pd.DataFrame, cot_can: list[str]) -> None:
        """Bao loi neu bang rong, thieu cot can, hoac mot cot can toan gia tri thieu."""
        if len(df) == 0:
            raise DinhDangDuLieuError(0, "bang rong, khong co dong nao de phan tich")

        thieu = [cot for cot in cot_can if cot not in df.columns]
        if thieu:
            raise ThieuCotError(thieu)

        for cot in cot_can:
            if df[cot].isna().all():
                raise DinhDangDuLieuError(0, f"cot '{cot}' toan gia tri thieu")

    def _danh_dau_loi(self, df: pd.DataFrame) -> pd.Series:
        """Tra ve cot bool: True neu ma_trang_thai nam trong ma_loi_5xx."""
        ma = pd.to_numeric(df[self._cot_ma], errors="coerce")
        return ma.isin(self._ma_loi)

    def tinh_ty_le_loi(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Dem so_request, so_loi, ty_le_loi [0, 1] va ty_le_trong_loi theo cac cot `theo`."""
        theo = list(theo)
        if not theo:
            raise LoiDuAnNhatKy("danh sach cot nhom 'theo' khong duoc rong")
        self._kiem_tra_dau_vao(df, [self._cot_ma, *theo])

        bang = df[theo].copy()
        bang["la_loi"] = self._danh_dau_loi(df)

        nhom = bang.groupby(theo, dropna=False)["la_loi"]
        gop = pd.DataFrame({
            "so_request": nhom.size(),
            "so_loi": nhom.sum(),
        }).reset_index()

        gop["ty_le_loi"] = gop["so_loi"] / gop["so_request"]
        tong_loi = gop["so_loi"].sum()
        gop["ty_le_trong_loi"] = gop["so_loi"] / tong_loi if tong_loi > 0 else 0.0

        giu = gop[gop["so_request"] >= self._nguong]
        _ghi_log(
            "tinh_ty_le_loi",
            len(gop),
            len(giu),
            f"nhom theo {theo} co duoi {self._nguong} request, tinh tu {len(df)} dong log",
        )

        thu_tu = ["ty_le_loi", "so_loi", *theo]
        chieu = [False, False] + [True] * len(theo)
        return giu.sort_values(thu_tu, ascending=chieu).reset_index(drop=True)

    def top_url_loi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Top_n nhom URL co ty le loi 5xx cao nhat."""
        return self.tinh_ty_le_loi(df, [self._cot_url]).head(self._top_n)

    def loi_theo_gio(
        self,
        df: pd.DataFrame,
        theo_them: list[str] | None = None,
    ) -> pd.DataFrame:
        """Ty le loi 5xx theo gio trong ngay (0-23), co the chia them cot khac."""
        theo_them = [] if theo_them is None else list(theo_them)
        self._kiem_tra_dau_vao(df, [self._cot_ma, self._cot_thoi_gian, *theo_them])

        if not pd.api.types.is_datetime64_any_dtype(df[self._cot_thoi_gian]):
            raise DinhDangDuLieuError(0, "cot thoi_gian chua phai kieu datetime, hay lam sach truoc")

        bang = df[[self._cot_ma, *theo_them]].copy()
        bang["gio"] = df[self._cot_thoi_gian].dt.hour

        ket_qua = self.tinh_ty_le_loi(bang, ["gio", *theo_them])
        return ket_qua.sort_values(["gio", *theo_them]).reset_index(drop=True)

    def loi_theo_dia_ly(self, df: pd.DataFrame, muc: str = "quoc_gia") -> pd.DataFrame:
        """Ty le loi 5xx theo quoc gia hoac theo (quoc gia, thanh pho)."""
        if muc == "quoc_gia":
            theo = [self._cot_quoc_gia]
        elif muc == "thanh_pho":
            theo = [self._cot_quoc_gia, self._cot_thanh_pho]
        else:
            raise LoiDuAnNhatKy(f"muc dia ly phai la quoc_gia hoac thanh_pho: {muc!r}")

        self._kiem_tra_dau_vao(df, theo)

        hop_le = pd.Series(True, index=df.index)
        for cot in theo:
            hop_le = hop_le & df[cot].notna() & (df[cot] != self._nhan_khong_ro)

        _ghi_log("loi_theo_dia_ly", len(df), int(hop_le.sum()), "dong khong ro vi tri")
        if not hop_le.any():
            raise DinhDangDuLieuError(0, "khong dong nao co vi tri dia ly")

        # Tinh ty_le_trong_loi tren TOAN BO bang (ke ca nhom khong ro), roi moi bo nhan_khong_ro
        bang = self.tinh_ty_le_loi(df, theo)
        giu = pd.Series(True, index=bang.index)
        for cot in theo:
            giu = giu & bang[cot].notna() & (bang[cot] != self._nhan_khong_ro)

        return bang[giu].reset_index(drop=True)

    @staticmethod
    def _tom_tat_muc(ten: str, bang: pd.DataFrame, cot_nhan: list[str]) -> dict[str, object]:
        """Lay nhom co ty le loi cao nhat va nhom nhieu loi nhat cua mot bang ket qua."""
        if bang.empty or bang["so_loi"].max() == 0:
            return {
                f"{ten}_ty_le_cao_nhat": None,
                f"{ten}_ty_le_cao_nhat_gia_tri": None,
                f"{ten}_nhieu_loi_nhat": None,
                f"{ten}_nhieu_loi_nhat_gia_tri": None,
            }

        dong_ty_le = bang.sort_values(["ty_le_loi", "so_loi"], ascending=False)
        dong_so_loi = bang.sort_values(["so_loi", "ty_le_loi"], ascending=False)

        return {
            f"{ten}_ty_le_cao_nhat": ", ".join(str(dong_ty_le[c].iloc[0]) for c in cot_nhan),
            f"{ten}_ty_le_cao_nhat_gia_tri": round(float(dong_ty_le["ty_le_loi"].iloc[0]), 4),
            f"{ten}_nhieu_loi_nhat": ", ".join(str(dong_so_loi[c].iloc[0]) for c in cot_nhan),
            f"{ten}_nhieu_loi_nhat_gia_tri": int(dong_so_loi["so_loi"].iloc[0]),
        }

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tra loi ba tang cau hoi dang tu dien phang (ghi thang vao tom_tat.json)."""
        self._kiem_tra_dau_vao(
            df,
            [
                self._cot_ma,
                self._cot_url,
                self._cot_thoi_gian,
                self._cot_quoc_gia,
                self._cot_thanh_pho,
            ],
        )

        theo_url = self.tinh_ty_le_loi(df, [self._cot_url])
        theo_gio = self.loi_theo_gio(df)

        bang_rong = pd.DataFrame(columns=["so_request", "so_loi", "ty_le_loi", "ty_le_trong_loi"])
        try:
            theo_nuoc = self.loi_theo_dia_ly(df, "quoc_gia")
        except DinhDangDuLieuError:
            theo_nuoc = bang_rong

        try:
            theo_tp = self.loi_theo_dia_ly(df, "thanh_pho")
        except DinhDangDuLieuError:
            theo_tp = bang_rong

        so_loi = int(self._danh_dau_loi(df).sum())
        ket_qua: dict[str, object] = {
            "tong_request": len(df),
            "tong_loi_5xx": so_loi,
            "ty_le_loi_chung": round(so_loi / len(df), 4),
            "nguong_toi_thieu_request": self._nguong,
            "top_url_loi": "; ".join(theo_url.head(self._top_n)[self._cot_url].astype(str)),
        }

        ket_qua.update(self._tom_tat_muc("url", theo_url, [self._cot_url]))
        ket_qua.update(self._tom_tat_muc("gio", theo_gio, ["gio"]))
        ket_qua.update(self._tom_tat_muc("quoc_gia", theo_nuoc, [self._cot_quoc_gia]))
        ket_qua.update(
            self._tom_tat_muc("thanh_pho", theo_tp, [self._cot_quoc_gia, self._cot_thanh_pho])
        )
        return ket_qua


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.
    Tham so:
        df: bang nhat ky da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem so_request, so_loi, ty_le_loi, ty_le_trong_loi.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
        DinhDangDuLieuError: khi df rong hoac mot cot toan gia tri thieu."""
    return BoPhanTichNhatKy(CauHinhDuAn.tai_cau_hinh()).tinh_ty_le_loi(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich: URL, khung gio va quoc gia/thanh pho gay loi 5xx.
    Tham so:
        df: bang nhat ky da lam sach va da ghep GeoIP.

    Tra ve:
        Tu dien phang cac so lieu tra loi cau hoi.

    Ngoai le:
        ThieuCotError: khi df thieu cot can thiet.
        DinhDangDuLieuError: khi df rong hoac mot cot toan gia tri thieu."""
    return BoPhanTichNhatKy(CauHinhDuAn.tai_cau_hinh()).tra_loi(df)