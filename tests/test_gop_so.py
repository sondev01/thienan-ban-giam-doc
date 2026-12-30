"""Ghép tệp các phòng vào sổ: không chọn hộ, không ghi số nghi ngờ."""
import datetime as dt
import sys
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "shared"))

import gop_so  # noqa: E402


class GopSo(unittest.TestCase):
    def setUp(self):
        self.nay = dt.date(2027, 1, 11)
        self.so = gop_so.So(next(GOC.glob("skills/*/assets/mau_so_dieu_hanh.xlsx")))

    def d(self, trang="Công trình", phong="Phòng Kế toán", chot="2027-01-08", don_vi="triệu đồng", ok=False, **dl):
        dl = {k.replace("_", " "): v for k, v in dl.items()}
        return {"trang": trang, "phong": phong, "nguon": "t.xlsx, dòng 1", "ngay_chot": chot, "don_vi": don_vi, "xac_nhan": ok, "du_lieu": dl}

    def gop(self, *ds):
        return gop_so.gop(self.so, {"dong": list(ds)}, self.nay)

    def o(self, cot, ten="ct_a", t="cong_trinh"):
        return self.so.lay(t, self.so.tim(t, (ten,)), cot)

    def test_doi_don_vi_va_bo_mau(self):
        self.gop(self.d(Công_trình="CT A", Đã_thu=25000000000, don_vi="đồng"), self.d(Công_trình="CT A", Giá_hợp_đồng=50, don_vi="tỷ đồng"))
        self.assertEqual((self.o("da_thu"), self.o("gia_hop_dong"), len(self.so.dong("cong_trinh"))), (25000, 50000, 1))
        self.assertIsNone(self.o("gia_tri", "so_du_tien", "cai_dat"))

    def test_khong_ro_don_vi_thi_cho(self):
        _, cho, _ = self.gop(self.d(Công_trình="CT A", Đã_thu=25, don_vi=None))
        self.assertIsNone(self.o("da_thu"))
        self.assertIn("đơn vị", cho[0][2])

    def test_hai_phong_lech_khong_chon_ho(self):
        for chieu in (1, -1):
            self.setUp()
            _, cho, _ = self.gop(*[self.d(Công_trình="CT A", Đã_nghiệm_thu=27000, phong="QS"), self.d(Công_trình="CT A", Đã_nghiệm_thu=24000)][::chieu])
            self.assertIsNone(self.o("da_nghiem_thu"))
            self.assertEqual(len(cho), 1)

    def test_xac_nhan_thang_du_truoc_hay_sau(self):
        for chieu in (1, -1):
            self.setUp()
            self.gop(*[self.d(Công_trình="CT A", Đã_nghiệm_thu=27000, ok=True), self.d(Công_trình="CT A", Đã_nghiệm_thu=24000)][::chieu])
            self.assertEqual(self.o("da_nghiem_thu"), 27000)

    def test_so_cu_hon_va_sai_don_vi(self):
        self.gop(self.d(Công_trình="CT A", Đã_thu=25000))
        _, cho, _ = self.gop(self.d(Công_trình="CT A", Đã_thu=20000, chot="2026-12-20"), self.d(Công_trình="CT A", Đã_thu=26, chot="2027-01-10"))
        self.assertEqual((self.o("da_thu"), len(cho)), (25000, 2))

    def test_ngay_chot_lay_so_cu_nhat(self):
        self.gop(self.d(Công_trình="CT A", Đã_thu=25000, chot="2027-01-10"), self.d(Công_trình="CT A", Chi_phí_đã_chi=20000, chot="2026-12-20"))
        self.assertEqual(self.o("ngay_chot"), dt.date(2026, 12, 20))

    def test_ten_gan_giong(self):
        _, cho, _ = self.gop(self.d(Công_trình="Chung cư Bình Minh", Đã_thu=1000), self.d(Công_trình="CC Bình Minh", Đã_thu=2000), self.d(Công_trình="Chung cư Bình Minh 2", Đã_thu=3000))
        self.assertEqual((len(self.so.dong("cong_trinh")), len(cho)), (1, 2))

    def test_ten_viet_tat_va_ten_khac(self):
        self.gop(self.d(Công_trình="NX Hòa Phú", Đã_thu=1000), self.d(Công_trình="Nhà xưởng Hòa Phú", Chi_phí_đã_chi=900))
        self.assertEqual(len(self.so.dong("cong_trinh")), 1)
        gop_so.gop(self.so, {"ten_khac": {"Xưởng HP": "Nhà xưởng Hòa Phú"}, "dong": [self.d(Công_trình="Xưởng HP", Đã_nghiệm_thu=1500)]}, self.nay)
        self.assertEqual(self.o("da_nghiem_thu", "nha_xuong_hoa_phu"), 1500)

    def test_dong_cho_ma_nguy_hiem_len_dau(self):
        _, cho, _ = self.gop(self.d(Công_trình="Cầu Bình Lợi", Đã_thu=1000), self.d(Công_trình="CT A", Đã_thu=5, don_vi=None),
                             self.d(Công_trình="Cầu Bình Lợi nhánh 1", An_toàn_chất_lượng="Nghiêm trọng"))
        self.assertIn("NGUY HIỂM", cho[0][2])

    def test_giam_doc_dat_muc_toi_thieu(self):
        self.gop(self.d("Cài đặt", Mục="Mức tiền tối thiểu", Giá_trị=5, don_vi="tỷ đồng", ok=True))
        self.assertEqual(self.o("gia_tri", "muc_tien_toi_thieu", "cai_dat"), 5000)
        d = self.d("Cài đặt", Mục="Số dư tiền", Giá_trị=19000000000, don_vi="đồng")
        self.gop({**d, "tru": 8000000000})
        self.assertEqual(self.o("gia_tri", "so_du_tien", "cai_dat"), 11000)

    def test_muc_cho_ky_truoc_khong_mat(self):
        self.so.cho_cu = [("Công trình", "CT A", "Đã nghiệm thu lệch: 1 với 2", "x"), ("Công trình", "CT A", "Đã thu: chưa rõ đơn vị tiền", "y"), ("Hạn", "BL 1", "thiếu ngày", "z")]
        cho = gop_so.gop(self.so, {"da_giai_quyet": ["thiếu ngày"], "dong": [self.d(Công_trình="CT A", Đã_thu=1000)]}, self.nay)[1]
        self.assertEqual([x[2] for x in cho], ["Kỳ trước: Đã nghiệm thu lệch: 1 với 2"])

    def test_khoan_thu_ghi_ten_khac_khong_tinh_hai_lan(self):
        dl = dict(phong="KT", trang="Thu chi")
        self.gop(self.d(**dl, Ngày="2027-01-18", **{"Thu/Chi": "Thu"}, Nội_dung="Thu đợt 7", Công_trình="CT A", Số_tiền=7000))
        self.so.dong_cu = {("thu_chi", h) for h in self.so.dong("thu_chi")}
        _, cho, _ = self.gop(self.d(**dl, Ngày="2027-01-22", **{"Thu/Chi": "Thu"}, Nội_dung="Chủ đầu tư cam kết trả", Công_trình="CT A", Số_tiền=7000))
        self.assertEqual((len(self.so.dong("thu_chi")), len(cho)), (1, 1))

    def test_diem_ky_truoc(self):
        import os
        import tempfile
        d = self.d(Công_trình="CT A", Loại="Nhận thầu", Giá_hợp_đồng=50000, Giá_vốn_kế_hoạch=45000, Chi_phí_đã_chi=26500, Ước_chi_còn_lại=18000, Đã_nghiệm_thu=27000, Đã_thu=25000,
                   Pháp_lý="Đủ", Nguồn_lực="Đủ", An_toàn_chất_lượng="Tốt")
        d["du_lieu"].update({"% kế hoạch": 60, "% thực tế": 58})
        self.gop(d)
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "s.xlsx")
            self.so.wb.save(f)
            self.so = gop_so.So(f)
        self.assertEqual(self.o("diem_ky_truoc"), 97)

    def test_mo_ta_an_toan_theo_muc(self):
        at = "An_toàn_chất_lượng"
        self.gop(self.d(Công_trình="CT A", **{at: "Nghiêm trọng"}, Mô_tả_an_toàn="Giàn giáo tầng 8 võng"))
        self.assertEqual(self.o("mo_ta_an_toan"), "Giàn giáo tầng 8 võng")
        self.gop(self.d(Công_trình="CT A", **{at: "Tốt"}, chot="2027-01-10"))
        self.assertIsNone(self.o("mo_ta_an_toan"))

    def test_phong_khong_tu_quyet(self):
        _, cho, _ = self.gop(self.d("Quyết định", Cần_quyết="Chọn thầu cọc", Trạng_thái="Đã quyết"))
        self.assertEqual(self.o("trang_thai", "chon_thau_coc", "quyet_dinh"), "Chờ quyết")
        self.assertEqual(len(cho), 1)
        self.assertIn("Giám đốc", self.gop(self.d("Cài đặt", Mục="Mức tiền tối thiểu", Giá_trị=1))[1][0][2])

    def test_so_du_kem_ngay(self):
        self.gop(self.d("Cài đặt", Mục="Số dư tiền", Giá_trị=9000000000, don_vi="đồng"))
        self.assertEqual((self.o("gia_tri", "so_du_tien", "cai_dat"), self.o("gia_tri", "ngay_chot_so_du", "cai_dat")), (9000, dt.date(2027, 1, 8)))

    def test_cong_thuc_trong_chu(self):
        self.gop(self.d("Việc giao", Nội_dung="=1+1", Người_làm="A", Hạn="2027-01-20"))
        self.assertEqual(self.so.ws["viec_giao"].cell(2, self.so.cot["viec_giao"]["noi_dung"]).data_type, "s")


if __name__ == "__main__":
    unittest.main()
