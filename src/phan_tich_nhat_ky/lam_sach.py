"""Cac lop lam sach nhat ky truy cap: thieu/trung/sai kieu, URL, bot, danh gia, ghep GeoIP."""
from __future__ import annotations

import logging
import re
from urllib.parse import unquote

import numpy as np
import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import DinhDangDuLieuError, LoiDuAnNhatKy, ThieuCotError
from .nap import NapGeoIpCsv

_LOG = logging.getLogger(__name__)
_COT_KHOP = "khop_khoang"
_KIEM_KIEU = {"int": pd.api.types.is_integer_dtype, "datetime": pd.api.types.is_datetime64_any_dtype,}

def _ghi_log(buoc: str, vao: int, ra: int, ly_do: str) -> None:
    _LOG.info("[lam_sach] %s: vao %d dong, ra %d dong, loai %d (%s)", buoc, vao, ra, vao-ra, ly_do)

def _la_thieu(cot: pd.Series, dau_thieu: list[str]) -> pd.Series:
    thieu = cot.isna()
    if cot.dtype == object or pd.api.types.is_string_dtype(cot.dtype):
        thieu = thieu | cot.isin(dau_thieu)
    return thieu

def _chua_tu_khoa(chuoi: pd.Series, tu_khoa: list[str]) -> pd.Series:
    if not tu_khoa:
        return pd.Series(False, index=chuoi.index)
    mau = "|".join(re.escape(t) for t in tu_khoa)
    return chuoi.str.contains(mau, case=False, regex=True, na=False)

def _can_cot(bang: pd.DataFrame, cot: list[str]) -> None:
    thieu = [c for c in cot if c not in bang.columns]
    if thieu:
        raise ThieuCotError(thieu)

class BoLamSachDuLieu:
    """Lam sach bang nhat ky: ep kieu, xu ly gia tri thieu, bo ban ghi trung, chuan hoa danh muc.
    
    Moi buoc tra ve bang moi, khong sua bang dau vao va giu nguyen chi so dong de BoDanhGiaChatLuong doi chieu truoc/sau.
    """

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Nhan cau hinh (quan he chua) de doc moi quy tac lam sach.
        Tham so:
            cau_hinh: doi tuong CauHinhDuAn, doc muc lam_sach va nap"""

        self.cau_hinh = cau_hinh
        self._dau_thieu: list[str] = [*cau_hinh.lay("lam_sach", "gia_tri_thieu_log"), ""]

    def ep_kieu(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ep cac cot khai bao trong lam_sac.kieu_cot ve so nguyen hoac thoi gian.
        
        Tham so:
            df: bang nhat ky, cac cot con la chuoi.
            
        Ngoai le:
            LoiDuAnNhatKy: khi kieu_cot khai bao kieu khong ho tro."""
        moi: dict[str, pd.Series] = {}
        for cot, loai in self.cau_hinh.lay("lam_sach", "kieu_cot").items():
            if loai not in _KIEM_KIEU:
                raise LoiDuAnNhatKy(f"lam_sach.kieu_cot.{cot}: kieu'{loai}' khong ho tro")
            if cot not in df.columns or _KIEM_KIEU[loai](df[cot]):
                continue
            if loai == "int":
                so = pd.to_numeric(df[cot], errors="coerce")
                moi[cot] = so.where(so % 1 == 0).astype("Int64")
            else:
                gio = pd.to_datetime(df[cot], errors="coerce", utc=True, format=self.cau_hinh.lay("nap", "dinh_dang_thoi_gian"))
                moi[cot] = gio.dt.tz_convert(self.cau_hinh.lay("nap", "mui_gio_server"))
        return df.assign(**moi)

    def xu_ly_gia_tri_thieu(self, df: pd.DataFrame) -> pd.DataFrame:
        """Doi dau thieu ('-', rong) thanh <NA>, loai dong thieu cot bat buoc, dien cot con lai.
        
        Tham so:
            df: bang nhat ky.
        Tra ve:
            Bang moi khon con gia tri thieu o cac cot trong cot_bat_buoc va dien_thieu."""
        moi = {}
        for cot in df.columns:
            thieu = _la_thieu(df[cot], self._dau_thieu)
            if thieu.any():
                moi[cot] = df[cot].mask(thieu)
        bang = df.assign(**moi)
        bat_buoc = self.cau_hinh.lay("lam_sach", "cot_bat_buoc")
        giu = bang.dropna(subset=bat_buoc)
        _ghi_log("xu_ly_gia_tri_thieu", len(df), len(giu), "thieu " + ", ".join(bat_buoc))
        dien = self.cau_hinh.lay("lam_sach", "dien_thieu")
        return giu.fillna({c: v for c, v in dien.items() if c in giu.columns})

    def loai_ban_ghi_trung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Bo cac dong trung, giu dong dau tien.
        Tham so: df: bang nhat ky.
        Tra ve: Bang moi; trung xets theo cot_xac_dinh_trung (rong la moi cot)."""
        cot = self.cau_hinh.lay("lam_sach", "cot_xac_dinh_trung") or None
        giu = df.drop_duplicates(subset=cot, keep="first")
        _ghi_log("loai_ban_ghi_trung", len(df), len(giu), "dong trung nhau")
        return giu

    def chuan_hoa_danh_muc(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa phuong_thuc (hoa, ngoai danh sach thanh KHAC) va them cot loa_thiet_bi.
        Tham so:
            df: bang nhat ky
        Tra ve:
            Bang moi co phuong_thuc da chuan hoa va cot loai_thiet_bi tu user_qgent"""
        moi = {}
        if "phuong_thuc" in df.columns:
            pt = df["phuong_thuc"].str.strip().str.upper()
            hop_le = self.cau_hinh.lay("lam_sach", "phuong_thuc_hop_le")
            moi["phuong_thuc"] = pt.where(pt.isin(hop_le), "KHAC")
        if "user_agent" in df.columns:
            quy_tac = self.cau_hinh.lay("lam_sach", "chuan_hoa_danh_muc", "loai_thiet_bi")

            def phan_loai(chuoi: str) -> str:
                thap = str(chuoi).lower()
                return next((n for n, tk in quy_tac.items() if any(t in thap for t in tk)), "khac")

            duy_nhat = df["user_agent"].drop_duplicates()
            nhan = dict(zip(duy_nhat, duy_nhat.map(phan_loai)))
            moi["loai_thiet_bi"] = df["user_agent"].map(nhan)
        return df.assign(**moi)

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        if len(df) == 0:
            raise DinhDangDuLieuError(0, "bang rong, khong co dong nao de lam sach")
        bat_buoc = self.cau_hinh.lay("lam_sach", "cot_bat_buoc")
        _can_cot(df, bat_buoc)
        for cot in bat_buoc:
            if _la_thieu(df[cot], self._dau_thieu).all():
                raise DinhDangDuLieuError(0, f"cot '{cot}' toan gia tri thieu")

    def chay_tat_ca(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chay lan luot; kiem tra dau vao, ep kieu, xu ly thieu, bo trung, chuan hoa danh muc
        Tham so:
            df: bang nhat ky tho (khong bi sua).
        Tra ve:
            Bang da lam sach.
        Ngoai le:
            DinhDangDuLieuError: khi bang rong hoac mot cot bat buoc toan gia tri thieu.
            ThieuCotError: khi thieu cot bat buoc"""
        self._kiem_tra_dau_vao(df)
        bang = self.ep_kieu(df)
        bang = self.xu_ly_gia_tri_thieu(bang)
        return self.chuan_hoa_danh_muc(bang)

class BoChuanHoaUrl: 
    """Chuan hoa duong dan URL: giai ma phan tram, bo query, thay ID/kich thuoc bang mau."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Nhan cau hinh de doc danh sach quy tac mau_url.
        Tham so: cau hinh CauHinhDuAn, doc lam_sach.mau_url."""
        self.cau_hinh = cau_hinh

    @staticmethod
    def giai_ma_url(urls: pd.Series) -> pd.Series:
        """Bo query/fragment roi giai ma phan tram (%D8%B3 thanh ky tu thuong).
        Tham so: urls: cot duong dan dang chuoi.
        Tra ve: Cot duong dan da giai ma, khong con phan sau dau ? hoac #"""
        goc = urls.str.split(r"[?#]", n=1, regex=True).str[0]
        return goc.map(unquote, na_action="ignore")

    def tao_mau_duong_dan(self, urls: pd.Series) -> pd.Series:
        """Thay ID, kich thuoc, bo loc... bang mau theo lam_sach.mau_url
        Tham so: urls: cot duong dan da giai ma.
        Tra ve: Cot mau duong dan, vi du /image/{id}/productNode/{size}"""
        mau = urls
        for quy_tac in self.cau_hinh.lay("lam_sach", "mau_url"):
            mau = mau.str.replace(quy_tac["mau"], quy_tac["thay"], regex=True)
        return mau

    def phan_nhom_url(self, df: pd.DataFrame) -> pd.DataFrame:
        """Them cot duong_dan_chuan va nhom_url, tinh tren URL duy nhat roi gan lai
        Tham so: df: bang nhat ky co cot duong_dan
        Tra ve: Bang moi them hai cot duong_dan_chuan va nhom_url
        Ngoai le: ThieuCotError: khi bang khong co cot duong dan"""
        _can_cot(df, ["duong_dan"])
        duy_nhat = df["duong_dan"].drop_duplicates()
        chuan = self.giai_ma_url(duy_nhat)
        nhom = self.tao_mau_duong_dan(chuan)
        return df.assign(
            duong_dan_chuan=df["duong_dan"].map(dict(zip(duy_nhat, chuan))),
            nhom_url=df["duong_dan"].map(dict(zip(duy_nhat, nhom))),
        )

class BoLocBot:
    """Nhan dien bot tu hostname (googlebot.com, search.msn.com) va user-agent."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Nhan cua hinh de doc tu khoa bo va che do dah dau/ loai.
        Tham so: cau_hinh: doi tuong CauHinhDuAn, doc lam_sach.bot"""
        self.cau_hinh = cau_hinh

    def nhan_dien_tu_hostname(self, hostname: pd.Series) -> pd.Series:
        """Danh dau hostname chua tu khoa bot trong lam_sach.bot.hostname_chua.
        Tham so: hostname: cot hostname dang chuoi
        Tra ve: cot bool cung chi so, True khi hostname thuoc bot"""
        return _chua_tu_khoa(hostname, self.cau_hinh.lay("lam_sach", "bot", "hostname_chua"))

    def nhan_dien_tu_user_agent(self, user_agent: pd.Series) -> pd.Series:
        """Danh user-agent chua tu khoa bot, tinh tren gia tri duy nhat cho nhanh
        Tham so: user_agent: cot user-agent dang chuoi
        Tra ve: Cot bool cung chi so, True khi user-agent thuoc bot"""
        duy_nhat = user_agent.drop_duplicates()
        tu_khoa = self.cau_hinh.lay("lam_sach", "bot", "user_agent_chua")
        la_bot = _chua_tu_khoa(duy_nhat, tu_khoa)
        return user_agent.map(dict(zip(duy_nhat, la_bot))).fillna(False).astype(bool)

    def loc_bot(self, df: pd.DataFrame, hostname: pd.DataFrame | None = None) -> pd.DataFrame:
        """Them cot la_bot (hoac loai dong bot) theo user-agent va bang hostname cua IP
        Tham so: df: bang nhat ky cot ip va user_agent
        Tra ve: Bnag moi co cot la_bot; che do 'loai' thi bo luong cac dong la bot
        Ngoai le: 
            ThieuCotError: khi thieu cot ip/user_agent hoac cot cua bang host name
            LoiDuAnNhatKy: khi lam_sach.bot.che_do khong phai danh dau hoac loai"""
        bot = self.cau_hinh.lay("lam_sach", "bot")
        if bot["che_do"] not in ("danh_dau", "loai"):
            raise LoiDuAnNhatKy(f"lam_sach.bot.che_do phai la danh_dau/loai: {bot['che_do']!r}")
        _can_cot(df, ["ip", "user_agent"])
        la_bot = self.nhan_dien_tu_user_agent(df["user_agent"])
        if hostname is not None:
            _can_cot(hostname, [bot["cot_khoa"], bot["cot_hostname"]])
            theo_ten = self.nhan_dien_tu_hostname(hostname[bot["cot_hostname"]])
            la_bot = la_bot | df["ip"].isin(hostname.loc[theo_ten, bot["cot_khoa"]])
        ket_qua = df.assign(la_bot=la_bot)
        if bot["che_do"] == "loai":
            ket_qua = ket_qua.loc[~la_bot] #~la_bot tuc la dao nguoc gia tri bool cua la_bot
        ly_do = f"{int(la_bot.sum())} dong la bot, che do {bot['che_do']}"
        _ghi_log("loc_bot", len(df), len(ket_qua), ly_do)
        return ket_qua
    

class BoDanhGiaChatLuong:
    """Dem bon khuyet tat cua du lieu truoc va sau khi lam sach"""
    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Gan cau hinh du an de doc quy tac thieu, trung, kieu cot va danh muc"""
        self.cau_hinh = cau_hinh
        self._dau_thieu: list[str] = [*cau_hinh.lay("lam_sach", "gia_tri_thieu_log"), ""]

    def dem_gia_tri_thieu(self, bang:pd.DataFrame, cot: list[str] | None = None) -> int:
        """Dem tong so o thieu: NA, chuoi rong, ky hieu thieu trong log o cac cot chon"""
        cot_xet = list(bang.columns) if cot is None else cot
        return sum(int(_la_thieu(bang[ten], self._dau_thieu).sum()) for ten in cot_xet)

    def dem_ban_ghi_trung(self, bang: pd.DataFrame, cot: list[str] | None = None) -> int:
        """Dem so dong trung lap (tu ban sao thu 2) theo danh sach cot"""
        cot_xet = self.cau_hinh.lay("lam_sach", "cot_xac_dinh_trung") if cot is None else cot
        if not cot_xet:
            return 0
        return int(bang.duplicated(subset=cot_xet).sum())

    def kiem_tra_kieu(self, bang: pd.DataFrame, cot: list[str] | None = None) -> int:
        """Dem tong so o co gia tri nhung khong chuyen duoc sang kieu khai bao trong kieu_cot"""
        cot_xet = list(bang.columns) if cot is None else cot
        dinh_dang = self.cau_hinh.lay("nap", "dinh_dang_thoi_gian")
        tong = 0

        for ten, kieu in self.cau_hinh.lay("lam_sach", "kieu_cot").items():
            if kieu not in _KIEM_KIEU:
                raise LoiDuAnNhatKy(f"kieu_cot '{ten}': kieu '{kieu}' chua ho tro")
            if ten not in cot_xet or ten not in bang.columns or _KIEM_KIEU[kieu](bang[ten]):
                continue

            gia_tri = bang[ten][~_la_thieu(bang[ten], self._dau_thieu)]
            if kieu == "int":
                so = pd.to_numeric(gia_tri, errors="coerce")
                sai = so.isna() | (so % 1 != 0)
            else:
                sai = pd.to_datetime(gia_tri, format=dinh_dang, errors="coerce", utc=True).isna()
            tong += int(sai.sum())
        return tong

    def dem_danh_muc(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> int:
        """Dem so nhan danh muc da duoc gop: so gia tri khac nhau cua cot goc tru cot chuan hoa"""
        tong = 0
        for goc, chuan in self.cau_hinh.lay("lam_sach", "cot_danh_muc").items():
            if goc in truoc.columns and chuan in sau.columns:
                so_truoc = int(truoc[goc].mask(_la_thieu(truoc[goc], self._dau_thieu)).nunique())
                so_sau = int(sau[chuan].mask(_la_thieu(sau[chuan], self._dau_thieu)).nunique())
                tong += max(0, so_truoc - so_sau)
        return tong

    def xuat_bao_cao(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Tong hop bon so lieu lam sach theo khuon thong_ke_lam_sach cua tom_tat.json"""
        cot_bat_buoc = self.cau_hinh.lay("lam_sach", "cot_bat_buoc")
        cot_kieu = list(self.cau_hinh.lay("lam_sach", "kieu_cot"))
        cot_trung = self.cau_hinh.lay("lam_sach", "cot_xac_dinh_trung")
        cot_danh_muc = self.cau_hinh.lay("lam_sach", "cot_danh_muc")

        _can_cot(truoc, list(dict.fromkeys([*cot_bat_buoc, *cot_kieu, *cot_trung, *cot_danh_muc])))
        _can_cot(sau, list(dict.fromkeys([*cot_bat_buoc, *cot_kieu, *cot_trung, *cot_danh_muc.values()])))

        cot_chung = [c for c in truoc.columns if c in sau.columns]
        return {
            "gia_tri_thieu": max(0, self.dem_gia_tri_thieu(truoc, cot_chung) - self.dem_gia_tri_thieu(sau, cot_chung)),
            "ban_ghi_trung": max(0, self.dem_ban_ghi_trung(truoc, cot_trung) - self.dem_ban_ghi_trung(sau, cot_trung)),
            "kieu_sai": max(0, self.kiem_tra_kieu(truoc, cot_chung) - self.kiem_tra_kieu(sau, cot_chung)),
            "danh_muc_chuan_hoa": self.dem_danh_muc(truoc, sau),
        }

class BoGhepGeoIp:
    """Ghep thong tin dia ly (quoc gia, thanh pho...) vao bang nhat ky theo khoang IP GeoIP.

    Tra cuu tren IP duy nhat roi ghep lai, vi bang nhat ky co hang trieu dong nhung 
    chi vai tram nghin IP khac nhau. Khoa ghep la cot 'ip'; moi IP chi nam trong mot
    khoang nen phep ghep la nhieu-mot, khong lam doi so dong."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Nhan cau hinh de doc ten cot GeoIP va cot dia ly can lay.
        Tham so:
            cau_hinh: doi tuong CauHinhDuAn, doc cot.geolite_ip, lam_sach.geo.cot_giu va lam_sach.geo.nhan_khong_ro.
        """
        self.cau_hinh = cau_hinh

    def _ten_cot_so(self) -> tuple[str, str]:
        """Ten hai cot so nguyen (dau, cuoi khoang) do NapGeoIpCsv them vao."""
        cot_ip = self.cau_hinh.lay("cot", "geolite_ip")
        if len(cot_ip) < 2:
            raise LoiDuAnNhatKy("cot.geolite_ip phai co hai cot: dau va cuoi khoang IP")
        return f"{cot_ip[0]}_so", f"{cot_ip[1]}_so"

    def chuan_bi_bang_khoang(self, geo: pd.DataFrame) -> pd.DataFrame:
        """Loc khoang hop le, sap theo dau khoang va kiem tra cac khoang khong chong len nhau.

        Tham so:
            geo: bang do NapGeoIpCsv.nap() tra ve (co cot '<ten>_so').

        Tra ve:
            Bang moi gom cot dau/cuoi khoang (Int64) va cac cot dia ly, sap tang theo dau khoang.

        Ngoai le:
            ThieuCotError: khi geo thieu cot khoang hoac cot dia ly.
            DinhDangDuLieuError: khi khong con khoang hop le, hoac cac khoang chong len nhau.
        """
        dau, cuoi = self._ten_cot_so()
        cot_giu = self.cau_hinh.lay("lam_sach", "geo", "cot_giu")
        _can_cot(geo, [dau, cuoi, *cot_giu])
        khoang = geo[[dau, cuoi, *cot_giu]].dropna(subset=[dau, cuoi])
        khoang = khoang[khoang[dau] <= khoang[cuoi]].sort_values(dau, ignore_index=True)
        _ghi_log("chuan_bi_bang_khoang", len(geo), len(khoang), "khoang IP sai hoac thieu")
        if khoang.empty:
            raise DinhDangDuLieuError(0, "bang GeoIP khong co khoang IP hop le")
        if (khoang[dau].to_numpy("int64")[1:] <= khoang[cuoi].to_numpy("int64")[:-1]).any():
            raise DinhDangDuLieuError(0, "cac khoang IP trong GeoIP chong len nhau")
        return khoang

    def tra_cuu_ip(self, ip: pd.Series, khoang: pd.DataFrame) -> pd.DataFrame:
        """Tim khoang chua tung IP bang tim kiem nhi phan tren dau khoang.

        Tham so:
            ip: cot IP dang chuoi (nen la IP duy nhat).
            khoang: bang do chuan_bi_bang_khoang tra ve.

        Tra ve:
            Bang cung so dong voi ip, gom cot 'ip', cot khop_khoang (bool) va cac cot dia ly;
            IP sai dinh dang, IPv6 hoac nam ngoai moi khoang co khop_khoang False, cot dia ly thieu.
        """
        dau, cuoi = self._ten_cot_so()
        cot_giu = self.cau_hinh.lay("lam_sach", "geo", "cot_giu")
        if ip.empty:
            return pd.DataFrame(columns=["ip", _COT_KHOP, *cot_giu])
        so = NapGeoIpCsv.doi_ip_sang_so(ip)
        co_so = so.notna().to_numpy()
        gia_tri = so.fillna(-1).to_numpy("int64")
        vi_tri = np.searchsorted(khoang[dau].to_numpy("int64"), gia_tri, side="right") - 1
        khop = co_so & (vi_tri >= 0)
        khop[khop] = gia_tri[khop] <= khoang[cuoi].to_numpy("int64")[vi_tri[khop]]
        dia_ly = khoang[cot_giu].iloc[np.clip(vi_tri, 0, None)].reset_index(drop=True)
        dia_ly = dia_ly.where(pd.Series(khop, index=dia_ly.index), axis=0)
        return pd.concat([pd.DataFrame({"ip": ip.to_numpy(), _COT_KHOP: khop}), dia_ly], axis=1)

    def ghep(self, df: pd.DataFrame, geo: pd.DataFrame) -> pd.DataFrame:
        """Ghep cot dia ly vao bang nhat ky; giu nguyen so dong, thu tu va chi so.

        Tham so:
            df: bang nhat ky co cot 'ip'.
            geo: bang GeoIP do NapGeoIpCsv.nap() tra ve.

        Tra ve:
            Bang moi them cot khop_khoang va cac cot trong lam_sach.geo.cot_giu.
            Dong co IP khong tim thay khoang van duoc giu (khop_khoang False); moi o dia ly
            thieu duoc dien lam_sach.geo.nhan_khong_ro.

        Ngoai le:
            ThieuCotError: khi thieu cot 'ip' (hoac cot cua geo).
            LoiDuAnNhatKy: khi df da co san cot trung ten cot se them.
            DinhDangDuLieuError: khi bang GeoIP khong dung (xem chuan_bi_bang_khoang).
        """
        _can_cot(df, ["ip"])
        cot_giu = self.cau_hinh.lay("lam_sach", "geo", "cot_giu")
        trung = [c for c in [_COT_KHOP, *cot_giu] if c in df.columns]
        if trung:
            raise LoiDuAnNhatKy(f"bang nhat ky da co cot: {', '.join(trung)}")
        khoang = self.chuan_bi_bang_khoang(geo)
        duy_nhat = df["ip"].drop_duplicates().dropna()
        tra = self.tra_cuu_ip(duy_nhat, khoang)
        ket_qua = df.merge(tra, on="ip", how="left", validate="many_to_one")
        ket_qua.index = df.index
        ket_qua[_COT_KHOP] = ket_qua[_COT_KHOP].fillna(False).astype(bool)
        nhan = self.cau_hinh.lay("lam_sach", "geo", "nhan_khong_ro")
        ket_qua = ket_qua.fillna({c: nhan for c in cot_giu})
        _ghi_log("ghep_geoip", len(df), len(ket_qua),
                 f"{int((~tra[_COT_KHOP]).sum())}/{len(tra)} IP duy nhat khong co trong GeoIP, "
                 "van giu dong")
        return ket_qua

def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang nhat ky: thieu, trung, sai kieu, danh muc, nhom URL, danh dau bot.
    Tham so: df: bang nhat ky tho (khong bi sua)
    Tra ve: bang moi da lma sach; goi hai lan tren cung df cho 2 ket qua bang nhau.
    Ngoai le: ThieuCotError: khi thieu cot bat buoc
                DinhDangDuLieuError: khi bang rong hoac mot cot jbat buoc toan gia tri thieu."""
    cau_hinh = CauHinhDuAn.tai_cau_hinh()
    bang = BoLamSachDuLieu(cau_hinh).chay_tat_ca(df)
    bang = BoChuanHoaUrl(cau_hinh).phan_nhom_url(bang)
    return BoLocBot(cau_hinh).loc_bot(bang)

def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Thong ke so 0/dong da xu ly giua bang truoc va sau lam sach.
    Tham so: truoc: bang truoc lam sach
             sau: bang sau lam sach
    Tra ve: Tu dien bon khoa gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa."""
    return BoDanhGiaChatLuong(CauHinhDuAn.tai_cau_hinh()).xuat_bao_cao(truoc, sau)

