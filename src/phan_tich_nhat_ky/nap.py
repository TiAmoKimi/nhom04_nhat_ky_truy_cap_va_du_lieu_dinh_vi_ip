"""Cac lop nap du lieu: moi loai nguon la mot lop con cua NapNguon."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .lop_co_so import LoiNapDuLieu, NapNguon


class NapGeoCsv(NapNguon):
    """Nap bang dinh vi IP GeoLite2 (CSV khong co dong tieu de) thanh DataFrame.

    Moi dong la mot khoang IP ung voi quoc gia, bang, thanh pho, toa do va mui gio.
    Mot gia tri duoc doc thanh chuoi, giu nguyen o trang thai tho (o rong thanh NaN)
    de khau lam_sach tu doi kieu va dem duoc so o sai kieu.
    """

    TEN_NGUON = "geolite2 ipv4"

    def nap(self) -> pd.DataFrame:
        """Doc tep GeoLite2 va dat ten cot theo cau_hinh.yaml (muc cot.geolite).

        Tra ve:
            Bang tho, moi cot kieu chuoi, ten cot lay tu cau hinh.

        Ngoai le:
            LoiNapDuLieu: khi tep khong ton tai, rong, loi cu phap/ma hoa,
                hoac so cot khong khop so ten cot trong cau hinh.
        """
        tep = self.duong_dan
        ten_cot: list[str] = self.cau_hinh.lay("cot", "geolite")
        ma_hoa: str = self.cau_hinh.lay("nap", "ma_hoa")
        try:
            bang = pd.read_csv(tep, header=None, dtype=str, encoding=ma_hoa)
        except FileNotFoundError as loi:
            raise LoiNapDuLieu(f"Khong tim thay tep GeoLite2: {tep.name}") from loi
        except pd.errors.EmptyDataError as loi:
            raise LoiNapDuLieu(f"Tep GeoLite2 rong: {tep.name}") from loi
        except (pd.errors.ParserError, UnicodeDecodeError) as loi:
            raise LoiNapDuLieu(f"Tep {tep.name} sai dinh dang CSV hoac ma hoa: {loi}") from loi
        self.kiem_tra_so_cot(bang, ten_cot, tep.name)
        bang.columns = ten_cot
        return bang

    @staticmethod
    def kiem_tra_so_cot(bang: pd.DataFrame, ten_cot: list[str], ten_tep: str) -> None:
        """Kiem tra bang vua doc co dung so cot da khai bao.

        Tham so:
            bang: bang vua doc, chua dat ten cot.
            ten_cot: danh sach ten cot mong doi tu cau hinh.
            ten_tep: ten tep, dung de bao loi.

        Ngoai le:
            LoiNapDuLieu: khi so cot khac so ten cot.
        """
        if bang.shape[1] != len(ten_cot):
            raise LoiNapDuLieu(
                f"Tep {ten_tep} co {bang.shape[1]} cot, "
                f"nhung cau_hinh.yaml khai bao {len(ten_cot)} cot cho geolite"
            )


class NapNhatKyLog(NapNguon):
    """Nap tep nhat ky truy cap may chu web (access.log) theo tung khoi.
    Doc theo khoi nho de tranh tran bo nho va kiem tra tinh hop le cua 
    cac cot bat buoc"""

    def __init__()


    @classmethod
    def tu_cau_hinh()

    def nap(self)
        """Nap toan bo du lieu tu access.log thanh bang pandas DataFrame
        chua cac truong bat buoc.
        Khi LoiNapDuLieu bao tep khong ton tai, rong hoac thieu cot bat buoc -> xu li"""


    def doc_theo_khoi()
        """Doc access.log thanh nhieu khoi nho va gop thanh bang chua dong chua hop le hoan toan.
        Khi LoiNapDuLieu bao tep rong hoac khong co dong nao hop le -> xu li"""
        

    def xu_ly_mot_khoi()
        """Phan giai mot khoi dong tho va cap nhat bo dem tien do."""
