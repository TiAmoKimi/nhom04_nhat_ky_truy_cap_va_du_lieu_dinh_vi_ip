from __future__ import annotations

from pathlib import Path

import pandas as pd
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pytest

from phan_tich_nhat_ky.nap import BoPhanGiaiLog
from phan_tich_nhat_ky.cau_hinh import CauHinhDuAn

@pytest.fixture(scope="session")
def cau_hinh() -> CauHinhDuAn:
    """Cau hinh that cua du an, doc tu cau_hinh.yaml o thu muc goc."""
    goc = Path(__file__).resolve().parents[1]
    return CauHinhDuAn.tai_cau_hinh("cau_hinh.yaml", goc)


@pytest.fixture
def bang_hostname_mau() -> pd.DataFrame:
    """Bảng hostname mẫu có cả danh sách hợp lệ, rỗng và chuỗi lỗi."""
    return pd.DataFrame(
        {
            "client": ["192.168.1.10", "192.168.1.11", "192.168.1.12"],
            "hostname": ["host1.example.com", "host2.example.com", "host3.example.com"],
            "alias_list": ["['alias1', 'alias2']", "[]", None],
            "address_list": ["['192.168.1.10']", "[]", "sai_dinh_dang_list"],
        }
    )

