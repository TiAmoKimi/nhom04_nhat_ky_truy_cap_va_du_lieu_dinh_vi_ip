"""Cac lop nap du lieu: moi loai nguon la mot lop con cua NapNguon."""

from __future__ import annotations

from itertools import islice
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from .lop_co_so import LoiNapDuLieu, NapNguon
from .phan_giai import BoPhanGiaiLog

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

COT_MAC_DINH_LOG = ["ip", "thoi_gian", "phuong_thuc", "url", "ma_trang_thai"]

class NapNhatKyLog(NapNguon):
    """Nap tep nhat ky truy cap may chu web (access.log) theo tung khoi.
    Doc theo khoi nho de tranh tran bo nho va kiem tra tinh hop le cua 
    cac cot bat buoc"""

    def __init__(
        self,
        duong_dan: str | Path,
        cot_bat_buoc: list[str] | None = None,
        kich_thuoc_khoi: int = 200_000,
        bo_phan_giai: BoPhanGiaiLog | None = None
    ) -> None:
        
        super().__init__(duong_dan) #lop cha NapNguon thuc hien cac thuoc tinh chung
        if kich_thuoc_khoi <= 0:
            raise LoiNapDuLieu("kich thuoc khoi phai la so nguyen duong")

        self.duong_dan = Path(duong_dan)
        self.cot_bat_buoc = list(cot_bat_buoc) if cot_bat_buoc else list(COT_MAC_DINH_LOG)
        self.kich_thuoc_khoi = kich_thuoc_khoi
        self.bo_phan_giai = bo_phan_giai or BoPhanGiaiLog()
        self.so_dong_doc = 0
        self.so_dong_loi = 0
        self._logger = logging.getLogger(self.__class__.__name__) #tao bo ghi nhat ky co ten cua lop hien tai


    def __len__(self) -> int:
        """Tra ve tong so dong tho da doc trong lan nap gan nhat"""
        return self.so_dong_doc

    
    @classmethod
    def tu_cau_hinh(cls, cau_hinh: dict[str, Any]) -> NapNhatKyLog:
        pass


    def nap(self) -> pd.DataFrame:
        """Nap toan bo du lieu tu access.log thanh bang pandas DataFrame
        chua cac truong bat buoc."""
        
        if not self.duong_dan.exists():
            raise LoiNapDuLieu(f"Khong tim thay tep nhat ky tai: {self.duong_dan.as_posix()}") #doi \ thanh /

        self._logger.info(
            "Bat dau nap '%s' (kich thuoc khoi = %d dong).",
            self.duong_dan.name, 
            self.kich_thuoc_khoi
        )
        df_ket_qua = self.doc_theo_khoi()
        self._kiem_tra_cot_bat_buoc(df_ket_qua)

        self._logger.info(
            "Hoan tat nap '%s': doc %d dong, hop le %d dong, loi khuon dang %d dong.",
            self.duong_dan.name, 
            self.so_dong_doc,
            len(df_ket_qua),
            self.so_dong_loi
        )
        return df_ket_qua


    def doc_theo_khoi(self) -> pd.DataFrame:
        """Doc access.log thanh nhieu khoi nho va gop thanh bang chua dong chua hop le hoan toan."""
        self.so_dong_doc = 0
        self.so_dong_loi = 0
        danh_sach_bang: list[pd.DataFrame] = []
        chi_so_khoi = 0

        with self.duong_dan.open("r", encoding="utf-8", errors="replace") as tep:
            while True:
                khoi_dong = list(islice(tep, self.kich_thuoc_khoi))
                if not khoi_dong:
                    break

                chi_so_khoi += 1
                self.so_dong_doc += len(khoi_dong)

                df_khoi, so_loi = self.bo_phan_giai.phan_giai_khoi(khoi_dong) #chua chac phan_giai_khoi se tra ve so_loi
                self.so_dong_loi += so_loi

                if not df_khoi.empty:
                    df_khoi = self.bo_phan_giai.chuyen_thoi_gian(df_khoi)
                    danh_sach_bang.append(df_khoi)

        if self.so_dong_doc == 0:
            raise LoiNapDuLieu(f"Tep '{self.duong_dan.name}' rong, khong co du lieu")

        if not danh_sach_bang:
            raise LoiNapDuLieu(f"Tep '{self.duong_dan.name}' khong co dong khop regex")

        return pd.concat(danh_sach_bang, ignore_index = True) #ghep nhieu bang nho, ignore_index = True dung danh thu tu lai


    def xu_ly_mot_khoi():
        """Phan giai mot khoi dong tho va cap nhat bo dem tien do."""
        pass