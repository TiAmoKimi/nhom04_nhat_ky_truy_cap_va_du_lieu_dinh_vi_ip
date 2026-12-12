"""Doc cau_hinh.yaml va kiem tra gia tri cau hinh cua du an."""

from __future__ import annotations

import copy
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any
from zoneinfo import ZoneInfo

import yaml

from .lop_co_so import LoiDuAnNhatKy

MUC_BAT_BUOC = ("seed", "duong_dan", "nguon", "nap", "cot", "lam_sach", "phan_tich", "bieu_do")

def _la_so_nguyen(gia_tri: object) -> bool:
    return isinstance(gia_tri, int) and not isinstance(gia_tri, bool)

class CauHinhDuAn:
    """Doc, kiem tra va cung cap truy cap chi doc toi cau_hinh.yaml."""

    def __init__(self, du_lieu: dict[str, Any], thu_muc_goc: Path) -> None:
        """Kiem tra du_lieu roi luu lai.

        Tham so:
            du_lieu: noi dung cau hinh da doc tu YAML.
            thu_muc_goc: thu muc goc kho ma.

        Ngoai le:
            LoiDuAnNhatKy: khi thieu muc/khoa hoac gia tri sai.
        """
        self._du = copy.deepcopy(du_lieu)
        self._goc = Path(thu_muc_goc)
        try:
            self.kiem_tra_hop_le()
        except (KeyError, TypeError) as loi:
            raise LoiDuAnNhatKy(f"cau_hinh.yaml thieu khoa hoac sai kieu: {loi}") from loi

    @property
    def thu_muc_goc(self) -> Path:
        """Tra ve duong dan thu muc goc cua du an"""
        return self._goc

    @classmethod
    def tai_cau_hinh(cls, duong_dan: str | Path = "cau_hinh.yaml",
               thu_muc_goc: Path | None = None) -> CauHinhDuAn:
        """Tao cau hinh tu mot tep YAML (duong dan tinh tu thu muc goc kho ma).

        Tham so:
            duong_dan: tep YAML.
            thu_muc_goc: thu muc goc; mac dinh la cha cua src/.

        Tra ve:
            Doi tuong CauHinhDuAn da kiem tra.

        Ngoai le:
            LoiDuAnNhatKy: khi khong doc duoc tep hoac noi dung khong phai tu dien.
        """
        goc = thu_muc_goc or Path(__file__).resolve().parents[2]
        try:
            du = yaml.safe_load((goc / duong_dan).read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as loi:
            raise LoiDuAnNhatKy(f"Khong doc duoc {duong_dan}: {loi}") from loi
        if not isinstance(du, dict):
            raise LoiDuAnNhatKy(f"{duong_dan} phai la mot tu dien o cap ngoai cung")
        return cls(du, goc)

    def kiem_tra_hop_le(self) -> None:
        """Kiem tra du muc, khoa va gia tri hop le (duong dan, regex, ma loi, mui gio, dpi).

        Ngoai le:
            LoiDuAnNhatKy: khi thieu muc/khoa, sai kieu hoac gia tri nam ngoai mien cho phep.
        """
        d = self._du
        thieu = [m for m in MUC_BAT_BUOC if m not in d]
        if thieu:
            raise LoiDuAnNhatKy(f"cau_hinh.yaml thieu muc: {', '.join(thieu)}")
        if not _la_so_nguyen(d["seed"]):
            raise LoiDuAnNhatKy("'seed' phai la so nguyen")
        self._kiem_tra_duong_dan(d)
        self._kiem_tra_nap(d["nap"])
        self._kiem_tra_phan_tich(d["phan_tich"])
        if d["bieu_do"]["dpi"] < 150:
            raise LoiDuAnNhatKy("bieu_do.dpi phai tu 150 tro len")

    @staticmethod
    def _kiem_tra_duong_dan(d: dict[str, Any]) -> None:
        for p in [*d["duong_dan"].values(), *(n["duong_dan"] for n in d["nguon"])]:
            if (PurePosixPath(p).is_absolute() or PureWindowsPath(p).drive
                    or ".." in PurePosixPath(p).parts):
                raise LoiDuAnNhatKy(f"Duong dan phai tuong doi, khong chua '..': {p}")
   
    @staticmethod
    def _kiem_tra_nap(nap: dict[str, Any]) -> None:
        try:
            re.compile(nap["mau_dong_log"])
        except re.error as loi:
            raise LoiDuAnNhatKy(f"nap.mau_dong_log khong phai regex hop le: {loi}") from loi
        if not _la_so_nguyen(nap["kich_thuoc_khoi"]) or nap["kich_thuoc_khoi"] < 1:
            raise LoiDuAnNhatKy("nap.kich_thuoc_khoi phai la so nguyen duong")
        try:
            ZoneInfo(nap["mui_gio_server"])
        except (KeyError, ValueError) as loi:    # ZoneInfoNotFoundError la lop con cua KeyError
            raise LoiDuAnNhatKy(f"nap.mui_gio_server khong phai mui gio hop le: {loi}") from loi

    @staticmethod
    def _kiem_tra_phan_tich(pt: dict[str, Any]) -> None:
        ma_loi = pt["ma_loi_5xx"]
        if (not isinstance(ma_loi, list) or not ma_loi
                or not all(_la_so_nguyen(m) and 500 <= m <= 599 for m in ma_loi)):
            raise LoiDuAnNhatKy("phan_tich.ma_loi_5xx phai la danh sach khong rong cac ma 500-599")
        for khoa in ("nguong_toi_thieu_request", "top_n"):
            if not _la_so_nguyen(pt[khoa]) or pt[khoa] < 1:
                raise LoiDuAnNhatKy(f"phan_tich.{khoa} phai la so nguyen duong")

    def lay(self, *khoa: str) -> Any:
        """Lay gia tri long nhau, vi du lay("phan_tich", "top_n").

        Tham so:
            khoa: chuoi khoa di tu cap ngoai vao trong.

        Tra ve:
            Ban sao cua gia tri.

        Ngoai le:
            LoiDuAnNhatKy: khi mot khoa khong ton tai.
        """
        gia_tri: Any = self._du
        for k in khoa:
            if not isinstance(gia_tri, dict) or k not in gia_tri:
                raise LoiDuAnNhatKy(f"Khong co khoa cau hinh: {'.'.join(khoa)}")
            gia_tri = gia_tri[k]
        return copy.deepcopy(gia_tri)

    def duong_dan(self, khoa: str) -> Path:
        """Duong dan day du cua mot muc trong 'duong_dan' (raw, processed, hinh...).

        Tham so:
            khoa: ten khoa trong muc 'duong_dan'.

        Tra ve:
            Duong dan noi voi thu muc goc.

        Ngoai le:
            LoiDuAnNhatKy: khi khoa khong ton tai.
        """
        return self._goc / self.lay("duong_dan", khoa)

    def duong_dan_nguon(self, ten: str) -> Path:
        """Duong dan day du cua mot nguon du lieu theo ten.

        Tham so:
            ten: truong 'ten' cua nguon trong cau_hinh.yaml.

        Tra ve:
            Duong dan noi voi thu muc goc.

        Ngoai le:
            LoiDuAnNhatKy: khi khong co nguon nao ten nhu vay.
        """
        for nguon in self._du["nguon"]:
            if nguon["ten"] == ten:
                return self._goc / nguon["duong_dan"]
        raise LoiDuAnNhatKy(f"Khong co nguon ten '{ten}' trong cau_hinh.yaml")