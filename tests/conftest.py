from __future__ import annotations

from pathlib import Path

import pandas as pd
import sys
from pathlib import Path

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
def bo_phan_giai() -> BoPhanGiaiLog:
    """Tạo đối tượng BoPhanGiaiLog mặc định để test."""
    return BoPhanGiaiLog()


@pytest.fixture
def dong_log_hop_le() -> str:
    """Một dòng log mẫu đúng khuôn 10 trường theo cấu hình."""
    return (
        '192.168.1.10 - - [22/Jan/2019:03:56:14 +0330] '
        '"GET /index.html HTTP/1.1" 200 1024 "-" "Mozilla/5.0" "-"'
    )


@pytest.fixture
def danh_sach_dong_log(dong_log_hop_le: str) -> list[str]:
    """Danh sách gồm dòng hợp lệ, dòng byte là '-' và một dòng sai định dạng."""
    dong_byte_gach = (
        '192.168.1.11 - - [22/Jan/2019:03:56:15 +0330] '
        '"HEAD /robots.txt HTTP/1.1" 204 - "https://example.com" "curl/7.68" "-"'
    )
    dong_hong = "day khong phai la mot dong log hop le"
    return [dong_log_hop_le, dong_byte_gach, dong_hong]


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


@pytest.fixture
def thu_muc_tam(tmp_path: Path) -> Path:
    """Trả về thư mục tạm riêng biệt cho từng bài test."""
    return tmp_path
