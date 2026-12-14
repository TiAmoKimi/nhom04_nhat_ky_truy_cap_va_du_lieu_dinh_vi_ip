"""Diem vao chuong trinh: LuongXuLy dieu phoi nap -> lam sach -> phan tich -> ve bieu do."""

from __future__ import annotations

import argparse
import importlib
import json
import logging
import platform
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
import pandas as pd

if TYPE_CHECKING:    # chi de chu thich kieu; goi duoc nap luc chay trong main()
    from phan_tich_nhat_ky import CauHinhDuAn

_LOG = logging.getLogger(__name__)


class LuongXuLy:
    """Dieu phoi pipeline nap -> lam sach -> phan tich -> ve bieu do theo dung thu tu.

    Thuoc tinh:
        cau_hinh: doi tuong CauHinhDuAn (quan he chua).
        goi: goi phan_tich_nhat_ky, cung cap cac lop nap/lam sach/phan tich/ve (quan he chua).
    """

    GIAI_DOAN: ClassVar[tuple[str, ...]] = ("nap", "lam-sach", "phan-tich", "bieu-do")
    MAC_DINH: ClassVar[dict[str, str]] = {   # dung khi cau_hinh.yaml chua khai muc duong_dan
        "interim": "data/interim", "processed": "data/processed", "ket_qua": "ket_qua",
        "hinh": "ket_qua/hinh", "bang": "ket_qua/bang",
    }
    CAU_HOI = "Muoi nhom URL nao sinh nhieu loi 5xx nhat, loi tap trung o gio, quoc gia nao?"

    def __init__(self, cau_hinh: CauHinhDuAn, goi: ModuleType) -> None:
        """Nhan cau hinh va goi ma nguon; dat seed cho moi yeu to ngau nhien."""
        self.cau_hinh = cau_hinh
        self.goi = goi
        random.seed(cau_hinh.lay("seed"))
        np.random.seed(cau_hinh.lay("seed"))

    def chay(self, giai_doan: str = "tat-ca") -> dict[str, Any]:
        """Chay mot giai doan hoac ca pipeline theo thu tu nap, lam-sach, phan-tich, bieu-do.

        Tra ve:
            Tu dien so lieu cac giai doan da chay; chi "tat-ca" moi ghi tom_tat.json.
        """
        if giai_doan != "tat-ca" and giai_doan not in self.GIAI_DOAN:
            raise self.goi.LoiDuAnNhatKy(f"giai doan khong hop le: {giai_doan!r}")
        cac_buoc = self.GIAI_DOAN if giai_doan == "tat-ca" else (giai_doan,)
        logging.basicConfig(filename=self._tep("ket_qua", "nhat_ky.log"), filemode="w",
                            encoding="utf-8", level=logging.INFO, force=True,
                            format="%(asctime)s %(levelname)s %(name)s: %(message)s")
        bat_dau, kq = time.perf_counter(), {}
        for ten in cac_buoc:
            _LOG.info("[%s] bat dau luc %s", ten, datetime.now().isoformat(timespec="seconds"))
            kq.update(getattr(self, "buoc_" + ten.replace("-", "_"))())
            print(f"[xong] {ten}")
        if giai_doan == "tat-ca":
            self._ghi_tom_tat(kq, time.perf_counter() - bat_dau)
        return kq

    def buoc_nap(self) -> dict[str, Any]:
        """Nap nhat ky, GeoIP, hostname va luu ban tho vao interim; tra ve so_dong_tho."""
        g, ch, so_dong = self.goi, self.cau_hinh, 0
        for ten, lop in (("nhat_ky", g.NapNhatKyLog), ("geoip", g.NapGeoIpCsv),
                         ("hostname", g.NapHostnameCsv)):
            bang = lop(ch, ch.duong_dan_nguon(lop.TEN_NGUON)).nap()
            if ten == "nhat_ky":
                so_dong = len(bang)
            bang.to_pickle(self._tep("interim", f"{ten}_tho.pkl"))
        return {"so_dong_tho": so_dong}

    def buoc_lam_sach(self) -> dict[str, Any]:
        """Lam sach, loc bot, ghep GeoIP, luu vao processed; tra ve so_dong_sach va thong ke."""
        g, ch = self.goi, self.cau_hinh
        tho = pd.read_pickle(self._tep("interim", "nhat_ky_tho.pkl"))
        bang = g.BoChuanHoaUrl(ch).phan_nhom_url(g.BoLamSachDuLieu(ch).chay_tat_ca(tho))
        host = pd.read_pickle(self._tep("interim", "hostname_tho.pkl"))
        bang = g.BoLocBot(ch).loc_bot(bang, host)
        geo = pd.read_pickle(self._tep("interim", "geoip_tho.pkl"))
        sach = g.BoGhepGeoIp(ch).ghep(bang, geo)
        sach.to_pickle(self._tep("processed", "nhat_ky_sach.pkl"))
        return {"so_dong_sach": len(sach),
                "thong_ke_lam_sach": g.BoDanhGiaChatLuong(ch).xuat_bao_cao(tho, sach)}

    def buoc_phan_tich(self) -> dict[str, Any]:
        """Tinh ty le loi 5xx, ghi cac bang csv; tra ve ket_qua va danh sach bang."""
        pt = self.goi.BoPhanTichNhatKy(self.cau_hinh)
        df = pd.read_pickle(self._tep("processed", "nhat_ky_sach.pkl"))
        cac_bang = {"b1_top_url_loi": pt.top_url_loi, "b2_loi_theo_gio": pt.loi_theo_gio,
                    "b3_loi_theo_quoc_gia": lambda d: pt.loi_theo_dia_ly(d, "quoc_gia"),
                    "b4_loi_theo_thanh_pho": lambda d: pt.loi_theo_dia_ly(d, "thanh_pho")}
        da_ghi = []
        for ten, ham in cac_bang.items():
            tep = self._tep("bang", f"{ten}.csv")
            ham(df).to_csv(tep, index=False, encoding="utf-8")
            da_ghi.append(tep.relative_to(self.cau_hinh.thu_muc_goc).as_posix())
        return {"ket_qua": pt.tra_loi(df), "bang": da_ghi}

    def buoc_bieu_do(self) -> dict[str, Any]:
        """Ve bieu do tu bang sach, luu .png vao ket_qua/hinh; tra ve danh sach hinh."""
        df = pd.read_pickle(self._tep("processed", "nhat_ky_sach.pkl"))
        tep = self.goi.BoVeBieuDo(self.cau_hinh).ve_tat_ca(df, self._tep("hinh", ""))
        goc = self.cau_hinh.thu_muc_goc
        return {"hinh": [p.relative_to(goc).as_posix() for p in tep]}

    def _lay(self, mac_dinh: Any, *khoa: str) -> Any:
        """Lay gia tri cau hinh; thieu khoa thi tra ve mac_dinh."""
        try:
            return self.cau_hinh.lay(*khoa)
        except self.goi.LoiDuAnNhatKy:
            return mac_dinh

    def _tep(self, thu_muc: str, ten: str) -> Path:
        """Duong dan tep trong thu muc cua cau hinh (tao thu muc cha neu chua co)."""
        goc = self.cau_hinh.thu_muc_goc
        tep = goc / self._lay(self.MAC_DINH[thu_muc], "duong_dan", thu_muc) / ten
        tep.parent.mkdir(parents=True, exist_ok=True)
        return tep

    def _ghi_tom_tat(self, kq: dict[str, Any], giay: float) -> None:
        """Ghi ket_qua/tom_tat.json (UTF-8) tu so lieu cac giai doan."""
        nguon = [{"ten": n["ten"], "loai": n.get("loai", Path(n["duong_dan"]).suffix[1:]),
                  "duong_dan": n["duong_dan"]} for n in self.cau_hinh.lay("nguon")]
        meta = self._lay({}, "du_an")
        tom_tat = {"nhom": meta.get("nhom", "04"), "thanh_vien": meta.get("thanh_vien", []),
                   "cau_hoi": meta.get("cau_hoi", self.CAU_HOI), "nguon_du_lieu": nguon,
                   **kq, "seed": self.cau_hinh.lay("seed"),
                   "phien_ban_python": platform.python_version(),
                   "thoi_gian_chay_giay": round(giay, 1)}
        self._tep("ket_qua", "tom_tat.json").write_text(
            json.dumps(tom_tat, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Doc tham so dong lenh, chay LuongXuLy; tra ve ma thoat (0 la thanh cong).

    Tham so:
        argv: danh sach tham so; None thi lay tu sys.argv.

    Tra ve:
        0 khi thanh cong, 1 khi co loi (in thong bao ngan, khong in truy vet).
    """
    bo_doc = argparse.ArgumentParser(description="Phan tich ty le loi 5xx tu nhat ky truy cap")
    bo_doc.add_argument("--giai-doan", default="tat-ca", choices=(*LuongXuLy.GIAI_DOAN, "tat-ca"))
    bo_doc.add_argument("--cau-hinh", default="cau_hinh.yaml", help="tep cau hinh YAML")
    tham_so = bo_doc.parse_args(argv)
    goc = Path(__file__).resolve().parent
    if str(goc / "src") not in sys.path:
        sys.path.insert(0, str(goc / "src"))
    goi = importlib.import_module("phan_tich_nhat_ky")
    try:
        cau_hinh = goi.CauHinhDuAn.tai_cau_hinh(tham_so.cau_hinh, goc)
        LuongXuLy(cau_hinh, goi).chay(tham_so.giai_doan)
    except Exception as loi:    # bien gioi CLI: khong de truy vet tran ra man hinh
        print(f"[loi] {type(loi).__name__}: {loi}", file=sys.stderr)
        if logging.root.handlers:
            logging.error("that bai: %s", loi)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
