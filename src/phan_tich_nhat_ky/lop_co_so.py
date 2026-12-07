"""Cac lop ngoai le va lop co so truu tuong cho du an phan tich nhat ky."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

import pandas as pd

if TYPE_CHECKING:    #chi de chu thich kieu, tranh nhap vong voi cau_hinh.py
    from .cau_hinh import CauHinhDuAn

_LOG = logging.getLogger(__name__)

class LoiDuAnNhatKy(Exception):
    """Ngoai le goc cua du an phan tich nhat ky truy cap."""

    def __init__(self, thong_diep: str = "") -> None:
        """Luu thong diep loi."""
        super().__init__(thong_diep)
        self.thong_diep = thong_diep

    def __str__(self) -> str:
        """Tra ve thong diep loi."""
        return self.thong_diep



class ThieuCotError(LoiDuAnNhatKy):
    """Ngoai le bao loi khi bang du lieu thieu cot bat buoc."""


    def __init__(self, cot_thieu: list[str]) -> None:
        """Luu danh sach cot thieu."""
        super().__init__()
        self.cot_thieu = list(cot_thieu)

    def __str__(self) -> str:
        """Liet ke cac cot con thieu."""
        return f"Thieu cot bat buoc: {', '.join(self.cot_thieu)}"


class DinhDangDuLieuError(LoiDuAnNhatKy):
    """Ngoai le bao loi khi dong du lieu sai dinh dang IP, thoi gian hoac status."""

    def __init__(self, dong: int, ly_do: str) -> None:
        """Luu so dong (1 la dong dau tep, 0 la khong xac dinh) va ly do."""
        super().__init__()
        self.dong = dong
        self.ly_do = ly_do

    def __str__(self) -> str:
        """Cho biet dong nao sai va vi sao."""
        return f"Sai dinh dang o dong {self.dong}: {self.ly_do}"


class BoNapDuLieu(ABC):
    """Lop co so truu tuong cho moi bo nap: thong nhat giao dien nap(), kiem tra cot, ghi log.

    Thuoc tinh:
        TEN_NGUON: ten nguon trong muc 'nguon' cua cau_hinh.yaml.
        cau_hinh: doi tuong CauHinhDuAn duoc trao khi khoi tao.
    """

    TEN_NGUON: ClassVar[str]

    def __init__(self, cau_hinh: CauHinhDuAn, duong_dan: str | Path | None = None) -> None:
        """Gan cau hinh va (tuy chon) duong dan tep thay cho duong dan trong cau hinh.

        Tham so:
            cau_hinh: doi tuong cau hinh cua du an.
            duong_dan: neu co thi doc tep nay thay vi tep ghi trong cau_hinh.yaml.
        """
        self.cau_hinh = cau_hinh
        self._duong_dan = Path(duong_dan) if duong_dan is not None else None

    @property
    def duong_dan(self) -> Path:
        """Duong dan tep se doc: duong dan truyen vao, hoac duong dan trong cau hinh."""
        if self._duong_dan is not None:
            return self._duong_dan
        for nguon in self.cau_hinh.lay("nguon"):
            if nguon["ten"] == self.TEN_NGUON:
                return self.cau_hinh.thu_muc_goc / nguon["duong_dan"]
        raise LoiDuAnNhatKy(f"Khong co nguon ten '{self.TEN_NGUON}' trong cau_hinh.yaml")

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Doc nguon du lieu va tra ve bang, khong ghi tep.

        Tra ve:
            Bang du lieu cua nguon.

        Ngoai le:
            LoiDuAnNhatKy: khi khong doc duoc nguon (hoac lop con cu the cua no).
        """

    def kiem_tra_cot(self, bang: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
        """Kiem tra bang co du cac cot bat buoc.

        Tham so:
            bang: bang can kiem tra.
            cot_bat_buoc: danh sach ten cot phai co.

        Ngoai le:
            ThieuCotError: khi thieu mot hay nhieu cot.
        """
        thieu = [c for c in cot_bat_buoc if c not in bang.columns]
        if thieu:
            raise ThieuCotError(thieu)

    def ghi_log_tien_do(self, so_dong: int, ghi_chu: str = "") -> None:
        """Ghi vao nhat ky so dong da nap cua nguon nay.

        Tham so:
            so_dong: so dong vua nap.
            ghi_chu: thong tin them, vi du ten tep.
        """
        _LOG.info("[%s] nap %d dong %s", self.TEN_NGUON, so_dong, ghi_chu)



