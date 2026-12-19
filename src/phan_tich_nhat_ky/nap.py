"""Cac bo nap du lieu: moi loai nguon la mot lop con cua BoNapDuLieu."""

from __future__ import annotations

import ast
import re
import logging

from typing import Any
from pathlib import Path
from itertools import islice
from collections.abc import Iterator

import pandas as pd

from .lop_co_so import BoNapDuLieu, DinhDangDuLieuError, LoiDuAnNhatKy, ThieuCotError
from .cau_hinh import CauHinhDuAn

_LOG = logging.getLogger(__name__)

MAU_LOG_MAC_DINH = (
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<thoi_gian>[^\]]+)\] '
    r'"(?P<phuong_thuc>\S+) (?P<duong_dan>\S+) (?P<giao_thuc>[^"]*)" '
    r'(?P<ma_trang_thai>\d{3}) (?P<so_byte>\S+) '
    r'"(?P<referer>[^"]*)" "(?P<user_agent>[^"]*)" "(?P<x_forwarded>[^"]*)"\s*$'
)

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
    

class NapNhatKyLog(BoNapDuLieu):
    """Nap tep nhat ky truy cap may chu web (access.log) theo tung khoi.
    
    Doc theo khoi nho de tranh tran bo nho va kiem tra tinh hop le cua 
    cac cot bat buoc.
    Lop nay phu trach viec: chia khoi, dem dong, bao loi"""

    TEN_NGUON = "nhat ky truy cap"

    def __init__(
        self,
        cau_hinh: CauHinhDuAn,
        duong_dan: str | Path,
        bo_phan_giai: BoPhanGiaiLog | None = None
    ) -> None:
        """Nhan cau hinh, duong dan tep log va (tuy chon) bo phan giai. 

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn.
            duong_dan: duong dan toi tep nhat ky truy cap.
            bo_phan_giai: BoPhanGiaiLog dung de tach dong; None thi tu tao tu cau hinh.
        """

        super().__init__(cau_hinh, duong_dan) #lop cha BoNapDuLieu thuc hien cac thuoc tinh chung
        self.bo_phan_giai = bo_phan_giai if bo_phan_giai is not None else BoPhanGiaiLog(cau_hinh)
        self._so_dong_khong_khop = 0


    @property
    def so_dong_khong_khop(self) -> int:
        """So dong khong khop khuon ơ lan nap gan nhat (0 neu chua nap)"""
        return self._so_dong_khong_khop


    def nap(self) -> pd.DataFrame:
        """Doc access.log theo khoi, cat dong va gop thanh mot bang"""
        
        tep = self.duong_dan
        ten_cot = self.cau_hinh.lay("lam_sach", "cot_bat_buoc")
        self._so_dong_khong_khop = 0
        so_dong_doc = 0
        cac_bang = []

        for khoi in self.doc_theo_khoi(tep):
            so_dong_doc += len(khoi)
            bang_khoi = self.bo_phan_giai.phan_giai_khoi(khoi)
            self._so_dong_khong_khop += len(khoi) - len(bang_khoi)
            if not bang_khoi.empty:
                cac_bang.append(bang_khoi)

        if so_dong_doc == 0:
            raise ThieuCotError(ten_cot)
        if not cac_bang:
            raise DinhDangDuLieuError(1, f"{tep.name} khong co dong nao khop khuon")

        bang = pd.concat(cac_bang, ignore_index=True)
        self.kiem_tra_cot(bang, ten_cot)
        if self._so_dong_khong_khop:
            _LOG.warning("%s: bo %d/%d dong khong khop khuon", tep.name, self._so_dong_khong_khop, so_dong_doc)
        
        self.ghi_log_tien_do(len(bang), tep.name)
        return bang


    def doc_theo_khoi(self, tep: Path) -> Iterator[list[str]]:
        """Doc tep van ban, moi lan tra ve mot khoi dong de tranh tran bo nho"""
        
        ma_hoa = self.cau_hinh.lay("nap", "ma_hoa")
        kich_thuoc = int(self.cau_hinh.lay("nap", "kich_thuoc_khoi"))
        if kich_thuoc < 1:
            raise LoiDuAnNhatKy("nap.kich_thuoc_khoi phai >= 1")

        try:
            with tep.open("r", encoding=ma_hoa, errors="replace") as luong:
                while True:
                    khoi = list(islice(luong, kich_thuoc))
                    if not khoi:
                        return
                    yield [dong.rstrip("\r\n") for dong in khoi]
        except FileNotFoundError as loi:
            raise LoiDuAnNhatKy(f"khong tim thay tep: {tep.name}") from loi


class NapHostnameCsv(BoNapDuLieu):
    """Nap client_hostname.csv va doi alias_list, address_list sang list."""

    TEN_NGUON = "client hostname"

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
        if not isinstance(gia_tri, str) or not gia_tri.startswith(("['", "[]", '["')):
            return []
        try:
            ket_qua = ast.literal_eval(gia_tri)
            return [str(x).strip() for x in ket_qua] if isinstance(ket_qua, list) else []
        except (ValueError, SyntaxError) as loi:
            return []

class BoPhanGiaiLog:
    """Tach dong log thanh cac truong theo mau cau hinh va chuan hoa thoi gian."""

    COT = (
        "ip",
        "thoi_gian",
        "phuong_thuc",
        "duong_dan",
        "giao_thuc",
        "ma_trang_thai",
        "so_byte",
        "referer",
        "user_agent",
        "x_forwarded",
    )

    def __init__(
        self,
        cau_hinh: CauHinhDuAn | None = None,
        mau_dong_log: str | None = None,
        dinh_dang_thoi_gian: str = "%d/%b/%Y:%H:%M:%S %z",
        mui_gio_server: str = "Asia/Tehran",
    ) -> None:
        """Nhan cau hinh (tuy chon) va cac tham so tach dong log.

     Tham so:
         cau_hinh: doi tuong CauHinhDuAn; None thi dung gia tri mac dinh.
         mau_dong_log: regex tach dong log; None thi lay tu cau hinh.
         dinh_dang_thoi_gian: dinh dang thoi gian khi khong co cau hinh.
         mui_gio_server: mui gio khi khong co cau hinh.

     Ngoai le:
         LoiDuAnNhatKy: khi mau_dong_log khong phai regex hop le.
     """
        self.cau_hinh = cau_hinh

        mau = mau_dong_log
        if mau is None and cau_hinh is not None:
            try:
                mau = cau_hinh.lay("nap", "mau_dong_log")
            except LoiDuAnNhatKy:
                mau = None

        self.dinh_dang_thoi_gian = (
            cau_hinh.lay("nap", "dinh_dang_thoi_gian")
            if cau_hinh is not None and self._co_khoa("nap", "dinh_dang_thoi_gian")
            else dinh_dang_thoi_gian
        )
        self.mui_gio_server = (
            cau_hinh.lay("nap", "mui_gio_server")
            if cau_hinh is not None and self._co_khoa("nap", "mui_gio_server")
            else mui_gio_server
        )

        mau_su_dung = mau or MAU_LOG_MAC_DINH
        try:
            self._mau = re.compile(mau_su_dung)
        except re.error as loi:
            raise LoiDuAnNhatKy(f"mau_dong_log khong hop le: {loi}") from loi

        self._so_dong_loi = 0

    def _co_khoa(self, *khoa: str) -> bool:
        if self.cau_hinh is None:
            return False
        try:
            self.cau_hinh.lay(*khoa)
            return True
        except LoiDuAnNhatKy:
            return False

    @property
    def so_dong_loi(self) -> int:
        """Tong so dong bi bo tu khi tao doi tuong."""
        return self._so_dong_loi

    def phan_giai_dong(self, dong: str, so_dong: int = 0) -> dict[str, Any]:
        """Tach mot dong log thanh dict cac truong."""
        khop = self._mau.match(dong.rstrip("\r\n"))
        if khop is None:
            raise DinhDangDuLieuError(so_dong, f"khong khop mau log: {dong[:80]}")

        du_lieu: dict[str, Any] = khop.groupdict()
        for cot in self.COT:
            du_lieu.setdefault(cot, None)
        return du_lieu

    def phan_giai_khoi(self, cac_dong: list[str]) -> pd.DataFrame:
        """Tach mot khoi dong log thanh DataFrame va cap nhat so dong loi."""
        ban_ghi: list[dict[str, Any]] = []
        so_loi_mau = 0

        for chi_so, dong in enumerate(cac_dong, start=1):
            try:
                ban_ghi.append(self.phan_giai_dong(dong, so_dong=chi_so))
            except DinhDangDuLieuError:
                so_loi_mau += 1

        if not ban_ghi:
            self._so_dong_loi += len(cac_dong)
            return pd.DataFrame(columns=list(self.COT))

        bang = pd.DataFrame(ban_ghi)
        for cot in self.COT:
            if cot not in bang.columns:
                bang[cot] = None
        bang = bang[list(self.COT)]

        bang["thoi_gian"] = self.chuyen_thoi_gian(bang["thoi_gian"])

        ma_so = pd.to_numeric(bang["ma_trang_thai"], errors="coerce")
        bang["ma_trang_thai"] = ma_so.astype("Int16")

        byte_thay_the = bang["so_byte"].replace("-", "0")
        byte_so = pd.to_numeric(byte_thay_the, errors="coerce")
        bang["so_byte"] = byte_so.astype("Int64")

        hop_le = bang["thoi_gian"].notna()
        so_loi_gio = int((~hop_le).sum())
        bang = bang.loc[hop_le].reset_index(drop=True)

        tong_loi = so_loi_mau + so_loi_gio
        self._so_dong_loi += tong_loi
        if tong_loi > 0:
            _LOG.warning(
                "Bo %d/%d dong loi trong khoi log (sai mau: %d, sai thoi gian: %d)",
                tong_loi,
                len(cac_dong),
                so_loi_mau,
                so_loi_gio,
            )
        return bang

    def chuyen_thoi_gian(self, cot: pd.Series) -> pd.Series:
        """Chuyen cot thoi gian ve datetime co mui gio cau hinh."""
        gio = pd.to_datetime(
            cot,
            format=self.dinh_dang_thoi_gian,
            errors="coerce",
            utc=True,
        )
        if gio.empty:
            return gio
        return gio.dt.tz_convert(self.mui_gio_server)

def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap mot tep nhat ky truy cap thanhbang (lop vo cua NapNhatKyLog).
    Tham so: duong_dan: duong dan toi tep nhat ky truy cap.
    Tra ve: Bang moi dong la moi request da tach ot
    Ngoai le: LoiDuAnNhatKy: khi khong tim thay tep hoac cau hinh khong hop le
              ThieuCotError: khi tep rong 
              DinhDangDuLieuError: khi khong dong nao khop khuon log."""
    return NapNhatKyLog(CauHinhDuAn.tai_cau_hinh(), duong_dan).nap()
