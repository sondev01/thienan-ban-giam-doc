"""Sổ điều hành và bản tin của Giám đốc."""
import datetime as dt
import sys
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "shared"))

import ban_tin  # noqa: E402


class BanTin(unittest.TestCase):
    """Sổ điều hành của Giám đốc: số sai, số cũ, thiếu tiêu chí không được cho kết luận đẹp."""

    def setUp(self):
        self.m, self.nay = ban_tin, dt.date(2027, 1, 11)
        self.so = self.m.doc_so(next(GOC.glob("skills/*/assets/mau_so_dieu_hanh.xlsx")))

    def ct(self, ten):
        return next(x for x in self.m.phan_tich(self.so, self.nay)[1] if ten in x["ten"])

    def test_mau(self):
        x = self.ct("Chung cư B")
        self.assertEqual((x["mau"], x["lai"], x["cham"]), ("ĐỎ", -7000, 12))
        self.assertEqual((self.ct("Nhà xưởng A")["mau"], self.ct("Đường C")["mau"], self.ct("Cụm")["diem"]), ("XANH", "SỐ CŨ", None))

    def test_thieu_tieu_chi_khong_cham(self):
        self.so["cong_trinh"][0]["phap_ly"] = None
        x = self.ct("Nhà xưởng A")
        self.assertEqual((x["mau"], x["diem"]), ("CHƯA ĐỦ SỐ", None))

    def test_nguy_hiem_du_so_cu(self):
        self.so["cong_trinh"][2]["an_toan_chat_luong"] = "Nghiêm trọng"
        self.assertEqual(self.ct("Đường C")["mau"], "ĐỎ")
        self.assertTrue(self.m.phan_tich(self.so, self.nay)[3][0].startswith("NGUY HIỂM"))
        self.so["cong_trinh"][2]["mo_ta_an_toan"] = "giàn giáo tầng 8 võng"
        self.assertIn("tầng 8", self.m.phan_tich(self.so, self.nay)[3][0])

    def test_quy_tac_mau(self):
        a = self.so["cong_trinh"][0]
        for sua, mau in (({"uoc_chi_con_lai": 23400}, "ĐỎ"), ({"uoc_chi_con_lai": 21500}, "VÀNG"), ({"ke_hoach": 9, "thuc_te": 1}, "ĐỎ"),
                         ({"ke_hoach": 0, "thuc_te": 0, "phap_ly": "Thiếu", "uoc_chi_con_lai": None}, "CHƯA KHỞI CÔNG"),
                         ({"ngay_chot": dt.date(2026, 12, 1), "phap_ly": "Thiếu"}, "ĐỎ"), ({"ngay_chot": dt.date(2027, 3, 1)}, "SỐ CŨ")):
            goc = dict(a)
            a.update(sua)
            self.assertEqual(self.ct("Nhà xưởng A")["mau"], mau, sua)
            a.clear()
            a.update(goc)

    def test_so_am_va_qua_100(self):
        self.so["thu_chi"][1]["so_tien"] = -5500
        self.so["cong_trinh"][0]["thuc_te"] = 140
        self.assertEqual(sum("không hợp lệ" in x for x in self.m.phan_tich(self.so, self.nay)[4]), 2)

    def test_so_sai_bi_bao(self):
        self.so["cong_trinh"][0]["thuc_te"] = 0.58
        loi = self.m.phan_tich(self.so, self.nay)[4]
        self.assertTrue(any("gõ 60 cho 60%" in x for x in loi))

    def test_tin_khong_co_so_tien(self):
        tin = self.m.phan_tich(self.so, self.nay)[5]
        self.assertLess(len(tin), 2000)
        self.assertNotRegex(tin, r"\d,\d{3}|triệu|7000|12000")


if __name__ == "__main__":
    unittest.main()
