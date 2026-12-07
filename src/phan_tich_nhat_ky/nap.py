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


