"""Cac bo nap du lieu: moi loai nguon la mot lop con cua BoNapDuLieu."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .lop_co_so import BoNapDuLieu, DinhDangDuLieuError, LoiDuAnNhatKy, ThieuCotError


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
        hop_le = ip.str.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", na=False)
        bat = ip.where(hop_le, "0.0.0.0").str.split(".", expand=True).astype("int64")
        hop_le &= (bat <= 255).all(axis=1)
        so = bat[0] * 2**24 + bat[1] * 2**16 + bat[2] * 2**8 + bat[3]
        return so.astype("Int64").where(hop_le)


class NapHostnameCsv(BoNapDuLieu):
    """Nap client_hostname.csv va doi alias_list, address_list sang list."""

    TEN_NGUON = "hostname"

    def nap(self) -> pd.DataFrame:
        """Doc CSV, kiem tra cot, tach hai cot danh sach."""
        tep = self.duong_dan
        ten_cot: list[str] = self.cau_hinh.lay("cot", "hostname")
        ma_hoa: str = self.cau_hinh.lay("nap", "ma_hoa")
        try:
            bang = pd.read_csv(tep, dtype=str, encoding=ma_hoa)
        except FileNotFoundError as loi:
            raise LoiDuAnNhatKy(f"Khong tim thay tep hostname: {tep.name}") from loi
        except pd.errors.EmptyDataError as loi:
            raise ThieuCotError(ten_cot) from loi
        except (pd.errors.ParserError, UnicodeDecodeError) as loi:
            khop = re.search(r"line (\d+)", str(loi))
            raise DinhDangDuLieuError(
                int(khop.group(1)) if khop else 0,
                f"{tep.name} sai CSV hoac ma hoa",
            ) from loi

        self.kiem_tra_cot(bang, ten_cot)
        for cot in ("alias_list", "address_list"):
            bang[cot] = bang[cot].map(self.parse_danh_sach)
        self.ghi_log_tien_do(len(bang), tep.name)
        return bang

    @staticmethod
    def parse_danh_sach(gia_tri: Any) -> list[str]:
        """Doi chuoi dang \"['a']\" thanh ['a']; o thieu hoac loi tra ve []."""
        if not isinstance(gia_tri, str) or not gia_tri.startswith(("['", "[]")):
            return []
        try:
            ket_qua = ast.literal_eval(gia_tri)
            return [str(x).strip() for x in ket_qua] if isinstance(ket_qua, list) else []
        except (ValueError, SyntaxError) as loi:
            raise DinhDangDuLieuError(0, f"Danh sach sai dinh dang: {gia_tri}") from loi

class NapHostnameCsv(BoNapDuLieu):
    """Nap client_hostname.csv va doi alias_list, address_list sang list."""


    TEN_NGUON = "hostname"


    def nap(self) -> pd.DataFrame:
        """Doc CSV, kiem tra cot, tach hai cot danh sach."""
        tep = self.duong_dan
        ten_cot: list[str] = self.cau_hinh.lay("cot", "hostname")
        ma_hoa: str = self.cau_hinh.lay("nap", "ma_hoa")
        try:
            bang = pd.read_csv(tep, dtype=str, encoding=ma_hoa)
        except FileNotFoundError as loi:
            raise LoiDuAnNhatKy(f"Khong tim thay tep hostname: {tep.name}") from loi
        except pd.errors.EmptyDataError as loi:
            raise ThieuCotError(ten_cot) from loi
        except (pd.errors.ParserError, UnicodeDecodeError) as loi:
            khop = re.search(r"line (\d+)", str(loi))
            raise DinhDangDuLieuError(
                int(khop.group(1)) if khop else 0,
                f"{tep.name} sai CSV hoac ma hoa",
            ) from loi


        self.kiem_tra_cot(bang, ten_cot)
        for cot in ("alias_list", "address_list"):
            bang[cot] = bang[cot].map(self.parse_danh_sach)
        self.ghi_log_tien_do(len(bang), tep.name)
        return bang


    @staticmethod
    def parse_danh_sach(gia_tri: Any) -> list[str]:
        """Doi chuoi dang \"['a']\" thanh ['a']; o thieu hoac loi tra ve []."""
        if not isinstance(gia_tri, str) or not gia_tri.startswith(("['", "[]")):
            return []
        try:
            ket_qua = ast.literal_eval(gia_tri)
            return [str(x).strip() for x in ket_qua] if isinstance(ket_qua, list) else []
        except (ValueError, SyntaxError) as loi:
            raise DinhDangDuLieuError(0, f"Danh sach sai dinh dang: {gia_tri}") from loi


