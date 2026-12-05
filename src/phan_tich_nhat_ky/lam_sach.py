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
_KIEM_KIEU = {"int": pd.api.types.is_interger_dtype, "datetime": pd.api.types.is_datetime64_any_dtype,}

def _ghi_log(buoc: str, vao: int, ra: int, ly_do: str) -> None:
    _LOG.info("[lam_sach] %s: vao %d dong, ra %d dong, loai %d (%s)", buoc, vao, ra, vao-ra, ly_do)

def _la_thieu(cot: pd.Series, dau_thieu: list[str]) -> pd.Series:
    thieu = cot.isna()
    if cot.dtype == object or pd.api.types.is_string_dtype(cot.dtype):
        thieu - thieu | cot.isin(dau_thieu)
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

