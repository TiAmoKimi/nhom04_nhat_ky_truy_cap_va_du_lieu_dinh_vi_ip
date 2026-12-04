"""Cac lop ngoai le va lop co so truu tuong cho du an phan tich nhat ky."""

from abc import ABC, abstractmethod
from pathlib import Path


class LoiDuAnNhatKy(Exception):
    """Ngoai le goc cua du an phan tich nhat ky truy cap."""

    def __init__(self, thong_bao="Da xay ra loi trong du an nhat ky."):
        """Khoi tao ngoai le goc voi thong bao mo ta loi."""
        self.thong_bao = thong_bao
        super().__init__(thong_bao)

    def __str__(self):
        """Tra ve chuoi mo ta loi."""
        return str(self.thong_bao)


class ThieuCotError(LoiDuAnNhatKy):
    """Ngoai le bao loi khi bang du lieu thieu cot bat buoc."""

    def __init__(self, cot_thieu):
        """Khoi tao loi thieu cot voi danh sach hoac ten cot bi thieu."""
        if isinstance(cot_thieu, (list, tuple, set)):
            self.cot_thieu = list(cot_thieu)
        else:
            self.cot_thieu = [cot_thieu]
        thong_bao = f"Bang du lieu thieu cac cot bat buoc: {', '.join(self.cot_thieu)}"
        super().__init__(thong_bao)

    def __str__(self):
        """Tra ve thong bao chi tiet cac cot bi thieu."""
        return self.thong_bao


class DinhDangDuLieuError(LoiDuAnNhatKy):
    """Ngoai le bao loi khi dong du lieu sai dinh dang IP, thoi gian hoac status."""

    def __init__(self, dong, ly_do):
        """Khoi tao loi dinh dang voi noi dung dong loi va ly do."""
        self.dong = dong
        self.ly_do = ly_do
        thong_bao = f"Du lieu sai dinh dang ({ly_do}) tai dong: {dong}"
        super().__init__(thong_bao)

    def __str__(self):
        """Tra ve thong bao chi tiet loi dinh dang du lieu."""
        return self.thong_bao

class BoNapDuLieu(ABC):
    """Lop co so truu tuong thong nhat giao dien cho moi bo nap du lieu."""


    def __init__(self, duong_dan, cot_bat_buoc=None):
        """Khoi tao bo nap voi duong dan tep va danh sach cot bat buoc."""
        self.duong_dan = Path(duong_dan)
        self.cot_bat_buoc = list(cot_bat_buoc) if cot_bat_buoc is not None else []
        if not self.duong_dan.exists():
            raise FileNotFoundError(f"Khong tim thay tep du lieu: {self.duong_dan}")


    @abstractmethod
    def nap(self):
        """Nap du lieu tu tep nguon va tra ve du lieu da doc."""


    def kiem_tra_cot(self, cac_cot_hien_co):
        """Kiem tra du lieu co du cac cot bat buoc hay khong."""
        thieu = [cot for cot in self.cot_bat_buoc if cot not in cac_cot_hien_co]
        if thieu:
            raise ThieuCotError(thieu)
        return True


    def ghi_log_tien_do(self, so_dong, tong_dong=None):
        """In thong bao tien do nap du lieu theo so dong da xu ly."""
        if tong_dong:
            ty_le = so_dong / tong_dong * 100
            print(
                f"[{self.duong_dan.name}] Da nap {so_dong:,}/{tong_dong:,} dong ({ty_le:.1f}%)"
            )
        else:
            print(f"[{self.duong_dan.name}] Da nap {so_dong:,} dong...")




