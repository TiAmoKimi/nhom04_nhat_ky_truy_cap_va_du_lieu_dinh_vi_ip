"""Cac bo nap du lieu: moi loai nguon la mot lop con cua BoNapDuLieu."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .lop_co_so import LoiNapDuLieu, NapNguon


class NapGeoIpCsv(BoNapDuLieu):
    """Nap bang GeoIP (CSV khong co dong tieu de), dat ten cot va doi IP sang so.

    Moi gia tri duoc doc thanh chuoi, giu o trang thai tho (ma buu chinh khong
    mat so 0 dau) de khau lam sach tu doi kieu va dem duoc so o sai kieu.
    """

    TEN_NGUON = "geolite2 ipv4"

    def nap(self) -> pd.DataFrame:
        """Doc tep GeoIP, dat ten cot, them cot IP dang so cho viec tra khoang IP.

        Tra ve:
            Bang tho co ten cot theo cau_hinh.yaml, cong them mot cot '<ten>_so'
            (so nguyen Int64) cho moi cot trong cot.geolite_ip.

        Ngoai le:
            LoiDuAnNhatKy: khi khong tim thay tep.
            ThieuCotError: khi tep rong hoac it cot hon khai bao.
            DinhDangDuLieuError: khi tep nhieu cot hon khai bao hoac sai cu phap CSV.
        """
        tep = self.duong_dan
        bang = self.dat_ten_cot(self._doc_csv(tep))
        for cot in self.cau_hinh.lay("cot", "geolite_ip"):
            bang[f"{cot}_so"] = self.doi_ip_sang_so(bang[cot])
        self.ghi_log_tien_do(len(bang), tep.name)
        return bang

    def _doc_csv(self, tep: Path) -> pd.DataFrame:
        ma_hoa = self.cau_hinh.lay("nap", "ma_hoa")
        try:
            return pd.read_csv(tep, header=None, dtype=str, encoding=ma_hoa)
        except FileNotFoundError as loi:
            raise LoiDuAnNhatKy(f"Khong tim thay tep GeoIP: {tep.name}") from loi
        except pd.errors.EmptyDataError as loi:
            raise ThieuCotError(self.cau_hinh.lay("cot", "geolite")) from loi
        except (pd.errors.ParserError, UnicodeDecodeError) as loi:
            khop = re.search(r"line (\d+)", str(loi))
            raise DinhDangDuLieuError(int(khop.group(1)) if khop else 0,
                                      f"{tep.name} sai CSV hoac ma hoa") from loi

    def dat_ten_cot(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Dat ten cot theo cau_hinh.yaml (muc cot.geolite) cho bang chua co tieu de.

        Tham so:
            bang: bang vua doc, cot danh so 0, 1, 2...

        Tra ve:
            Chinh bang do, da co ten cot.

        Ngoai le:
            ThieuCotError: khi bang it cot hon so ten cot khai bao.
            DinhDangDuLieuError: khi bang nhieu cot hon so ten cot khai bao.
        """
        ten_cot = self.cau_hinh.lay("cot", "geolite")
        so_cot = bang.shape[1]
        if so_cot > len(ten_cot):
            raise DinhDangDuLieuError(1, f"tep co {so_cot} cot, cau hinh khai bao {len(ten_cot)}")
        bang.columns = ten_cot[:so_cot]
        self.kiem_tra_cot(bang, ten_cot)
        return bang

    @staticmethod
    def doi_ip_sang_so(ip: pd.Series) -> pd.Series:
        """Doi dia chi IPv4 dang chuoi 'a.b.c.d' thanh so nguyen 32 bit.

        Tham so:
            ip: cot dia chi IPv4 dang chuoi.

        Tra ve:
            Cot Int64 cung chi so; dia chi sai dinh dang (hoac thieu) thanh <NA>.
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
