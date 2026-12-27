"""Lop ve bieu do ket qua phan tich nhat ky: top URL loi, heatmap theo gio, quoc gia/thanh pho."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from .cau_hinh import CauHinhDuAn
from .lop_co_so import DinhDangDuLieuError
from .phan_tich import BoPhanTichNhatKy

_MAU_COT, _SO_GIO = "#c0392b", 24


class BoVeBieuDo:
    """Dung bieu do tu bang ty le loi cua BoPhanTichNhatKy; chi luu_hinh moi ghi tep.

    Cac ham ve_* tra ve Figure tao truc tiep (khong qua pyplot, khong can plt.show()).

    Thuoc tinh:
        cau_hinh: doi tuong CauHinhDuAn, doc muc bieu_do, phan_tich va nap.
        phan_tich: BoPhanTichNhatKy cung cap cac bang ty le loi (quan he chua).
    """

    TEN_HINH = ("h1_top_url", "h2_heatmap_gio", "h3_theo_quoc_gia")

    def __init__(self, cau_hinh: CauHinhDuAn, phan_tich: BoPhanTichNhatKy | None = None) -> None:
        """Nhan cau hinh va (tuy chon) bo phan tich; None thi tu tao tu cau hinh.

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn.
            phan_tich: BoPhanTichNhatKy dung de tinh bang.
        """
        self.cau_hinh = cau_hinh
        self.phan_tich = phan_tich or BoPhanTichNhatKy(cau_hinh)
        self._dpi: int = cau_hinh.lay("bieu_do", "dpi")
        self._rong_cao: list[float] = cau_hinh.lay("bieu_do", "kich_thuoc")   # inch: rong, cao
        self._dinh_dang: str = cau_hinh.lay("bieu_do", "dinh_dang")
        self._top_n: int = cau_hinh.lay("phan_tich", "top_n")
        self._nguong: int = cau_hinh.lay("phan_tich", "nguong_toi_thieu_request")
        self._mui_gio: str = cau_hinh.lay("nap", "mui_gio_server")
        cot = cau_hinh.lay("phan_tich", "cot")
        self._cot_url, self._cot_nuoc, self._cot_tp = cot["url"], cot["quoc_gia"], cot["thanh_pho"]

    @staticmethod
    def _rut_gon(chuoi: str, toi_da: int = 42) -> str:
        """Cat chuoi dai thanh toi_da ky tu, them '...' o cuoi."""
        return chuoi if len(chuoi) <= toi_da else chuoi[: toi_da - 3] + "..."

    def _tao_hinh(self, so_khung: int = 1) -> tuple[Figure, list[Axes]]:
        """Tao Figure doc lap voi pyplot, gom so_khung khung ve xep ngang."""
        rong, cao = self._rong_cao
        hinh = Figure(figsize=(rong * (1 + 0.6 * (so_khung - 1)), cao), dpi=self._dpi,
                      layout="constrained")
        return hinh, list(hinh.subplots(1, so_khung, squeeze=False)[0])

    def _lay_bang(self, bang: pd.DataFrame, ten: str) -> pd.DataFrame:
        """Tra ve bang neu co dong; neu rong (khong nhom nao du nguong) thi bao loi."""
        if bang.empty:
            raise DinhDangDuLieuError(0, f"khong nhom nao du {self._nguong} request de ve {ten}")
        return bang

    def _ve_cot_ngang(self, ax: Axes, bang: pd.DataFrame, nhan: list[str],
                      ten_truc_y: str, tieu_de: str) -> None:
        """Ve cot ngang ty le loi (%) tung nhom, ghi ty le va so request len dau cot."""
        gia_tri = bang["ty_le_loi"].to_numpy(float) * 100
        vi_tri = np.arange(len(bang))
        ax.barh(vi_tri, gia_tri, color=_MAU_COT, label="Tỷ lệ lỗi 5xx (%)")
        ax.set_yticks(vi_tri, labels=nhan)
        ax.invert_yaxis()
        ax.set_xlim(0, max(float(gia_tri.max()) * 1.7, 1.0))   # truc bat dau tu 0
        for y, (v, loi, n) in enumerate(zip(gia_tri, bang["so_loi"], bang["so_request"])):
            ax.text(v, y, f" {v:.1f}% ({int(loi):,} / {int(n):,})", va="center", fontsize=8)
        ax.set(xlabel="Tỷ lệ lỗi 5xx (% số request của nhóm)", ylabel=ten_truc_y, title=tieu_de)
        ax.legend(loc="lower right")

    def ve_top_url(self, df: pd.DataFrame) -> Figure:
        """Ve cot ngang top_n nhom URL co ty le loi 5xx cao nhat.

        Tham so:
            df: bang nhat ky da lam sach, co cot nhom_url.

        Tra ve:
            Figure chua bieu do cot ngang.

        Ngoai le:
            ThieuCotError: khi df thieu cot can thiet.
            DinhDangDuLieuError: khi df rong hoac khong nhom nao du nguong request.
        """
        bang = self._lay_bang(self.phan_tich.top_url_loi(df), "top URL")
        hinh, (ax,) = self._tao_hinh(1)
        nhan = [self._rut_gon(str(u)) for u in bang[self._cot_url]]
        self._ve_cot_ngang(ax, bang, nhan, "Nhóm URL", f"Top {len(bang)} nhóm URL lỗi 5xx cao nhất")
        tong = int(df["ma_trang_thai"].isin(self.cau_hinh.lay("phan_tich", "ma_loi_5xx")).sum())
        hinh.supxlabel(f"Tổng lỗi 5xx toàn log: {tong:,}. Chỉ tính nhóm từ {self._nguong} "
                       "request; (số lỗi / số request).", fontsize=8)
        return hinh

    def ve_heatmap_gio(self, df: pd.DataFrame) -> Figure:
        """Ve heatmap ty le loi 5xx theo gio trong ngay (cot) cho top_n nhom URL (dong).

        Tham so:
            df: bang nhat ky da lam sach, cot thoi_gian kieu datetime, co cot nhom_url.

        Tra ve:
            Figure chua heatmap; o trong la o gio-URL co it request hon nguong.

        Ngoai le:
            ThieuCotError: khi df thieu cot can thiet.
            DinhDangDuLieuError: khi df rong, thoi_gian sai kieu hoac khong o nao du nguong.
        """
        urls = list(self._lay_bang(self.phan_tich.top_url_loi(df), "heatmap")[self._cot_url])
        theo_gio = self.phan_tich.loi_theo_gio(df, [self._cot_url])
        theo_gio = self._lay_bang(theo_gio[theo_gio[self._cot_url].isin(urls)], "heatmap")
        luoi = (theo_gio.pivot(index=self._cot_url, columns="gio", values="ty_le_loi")
                .reindex(index=urls, columns=range(_SO_GIO))) * 100
        hinh, (ax,) = self._tao_hinh(1)
        anh = ax.imshow(np.ma.masked_invalid(luoi.to_numpy(float)), aspect="auto",
                        cmap="Reds", vmin=0)
        hinh.colorbar(anh, ax=ax, label="Tỷ lệ lỗi 5xx (%)")
        ax.set_xticks(range(_SO_GIO))
        ax.set_yticks(range(len(urls)), labels=[self._rut_gon(str(u)) for u in urls])
        ax.set(xlabel=f"Giờ trong ngày (0–23, giờ máy chủ {self._mui_gio})", ylabel="Nhóm URL",
               title="Tỷ lệ lỗi 5xx theo giờ của các nhóm URL lỗi nhiều nhất")
        hinh.supxlabel(f"Ô trống: nhóm URL-giờ có dưới {self._nguong} request.", fontsize=8)
        return hinh

    def ve_theo_quoc_gia(self, df: pd.DataFrame) -> Figure:
        """Ve hai khung cot ngang: top_n quoc gia va top_n thanh pho co ty le loi 5xx cao nhat.

        Tham so:
            df: bang nhat ky da lam sach va da ghep GeoIP (cot quoc_gia, thanh_pho).

        Tra ve:
            Figure gom hai khung ve cung don vi (%), moi khung mot truc rieng.

        Ngoai le:
            ThieuCotError: khi df thieu cot dia ly hoac ma trang thai.
            DinhDangDuLieuError: khi df rong, khong co vi tri hoac khong nhom du nguong.
        """
        nuoc = self._lay_bang(self.phan_tich.loi_theo_dia_ly(df, "quoc_gia"), "quoc gia")
        tp = self._lay_bang(self.phan_tich.loi_theo_dia_ly(df, "thanh_pho"), "thanh pho")
        nuoc, tp = nuoc.head(self._top_n), tp.head(self._top_n)
        hinh, (ax_nuoc, ax_tp) = self._tao_hinh(2)
        self._ve_cot_ngang(ax_nuoc, nuoc, [str(q) for q in nuoc[self._cot_nuoc]], "Quốc gia",
                           f"Top {len(nuoc)} quốc gia")
        nhan_tp = [f"{t}, {q}" for q, t in zip(tp[self._cot_nuoc], tp[self._cot_tp])]
        self._ve_cot_ngang(ax_tp, tp, [self._rut_gon(n, 32) for n in nhan_tp],
                           "Thành phố, quốc gia", f"Top {len(tp)} thành phố")
        hinh.supxlabel(f"Nhóm từ {self._nguong} request, định vị được IP; (số lỗi / số request).",fontsize=8)
        return hinh

    def luu_hinh(self, hinh: Figure, thu_muc_ra: str | Path, ten_tep: str) -> Path:
        """Luu Figure thanh tep anh trong thu_muc_ra (tao thu muc neu chua co).

        Tham so:
            hinh: Figure can luu.
            thu_muc_ra: thu muc dich, vi du ket_qua/hinh.
            ten_tep: ten tep khong gom phan mo rong (lay tu bieu_do.dinh_dang).

        Tra ve:
            Duong dan tep da ghi, do phan giai bieu_do.dpi.
        """
        Path(thu_muc_ra).mkdir(parents=True, exist_ok=True)
        duong_dan = Path(thu_muc_ra) / f"{ten_tep}.{self._dinh_dang}"
        hinh.savefig(duong_dan, dpi=self._dpi, format=self._dinh_dang)
        return duong_dan

    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Ve ca ba bieu do roi moi luu, de loi khong de lai tep do dang.

        Tham so:
            df: bang nhat ky da lam sach va da ghep GeoIP.
            thu_muc_ra: thu muc ghi cac tep anh.

        Tra ve:
            Danh sach duong dan tep anh, theo thu tu TEN_HINH.
        """
        cac_hinh = [ham(df) for ham in (self.ve_top_url, self.ve_heatmap_gio,
                                        self.ve_theo_quoc_gia)]
        return [self.luu_hinh(h, thu_muc_ra, ten) for h, ten in zip(cac_hinh, self.TEN_HINH)]


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do ket qua va luu thanh tep .png trong thu_muc_ra.

    Tham so:
        df: bang nhat ky da lam sach va da ghep GeoIP.
        thu_muc_ra: thu muc ghi cac tep anh (vi du ket_qua/hinh).

    Tra ve:
        Danh sach duong dan cac tep anh da ghi.

    Ngoai le:
        ThieuCotError: khi df thieu cot can thiet.
        DinhDangDuLieuError: khi df rong hoac khong nhom nao du nguong request.
    """
    return BoVeBieuDo(CauHinhDuAn.tai_cau_hinh()).ve_tat_ca(df, thu_muc_ra)