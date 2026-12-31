"""Năm trang theo dõi thêm, trang Kết luận, và sổ bản cũ."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "shared"))
os.environ["KHONG_TINH_LAI"] = "1"

import ban_tin  # noqa: E402
import gop_so  # noqa: E402
import theo_doi_them as th  # noqa: E402

MAU = next(GOC.glob("skills/*/assets/mau_so_dieu_hanh.xlsx"))
NAY = dt.date(2027, 1, 11)
K = dict(ban_tin.MAC_DINH)


def d(**k):
    return {"_hang": 2, **k}


class TheoDoiThem(unittest.TestCase):
    def setUp(self):
        self.r = ban_tin.Doc()

    def chu(self, o, can=None):
        return "\n".join(x for c, x in o if can is None or c == can)

    def test_tuoi_no(self):
        o = th.cong_no([d(khach_no="A", con_no=100, ngay_den_han=NAY - dt.timedelta(days=95)), d(khach_no="a", con_no=50, ngay_den_han=NAY),
                        d(khach_no="B", con_no=10), d(khach_no="C", con_no=999, da_xong="Có")], K, NAY, self.r)
        self.assertIn("Tổng còn phải thu 160: chưa đến hạn 50; quá trên 90 ngày 100; chưa ghi ngày đến hạn 10", self.chu(o))
        self.assertIn("A: quá hạn 100, lâu nhất 95 ngày", self.chu(o, True))
        self.assertIn("chiếm 94%", self.chu(o, True))

    def test_lo_hen(self):
        o = th.cong_no([d(khach_no="A", con_no=5, ngay_den_han=NAY + dt.timedelta(days=5), ngay_hen_tra=NAY - dt.timedelta(days=2))], K, NAY, self.r)
        self.assertIn("đã lỡ hẹn trả 2 ngày", self.chu(o, True))

    def test_phat_sinh(self):
        o = th.phat_sinh([d(cong_trinh="CT A", noi_dung="x", gia_de_nghi=90, chi_phi_da_lam=70, da_lam="Có", trang_thai="Chưa gửi"),
                          d(cong_trinh="CT A", noi_dung="y", gia_de_nghi=30, da_lam="Có", trang_thai="Đã duyệt"),
                          d(cong_trinh="CT A", noi_dung="z", trang_thai="Đã gửi", ngay_gui=NAY - dt.timedelta(days=13))], K, NAY, self.r, {"ct_a": 700})
        c = self.chu(o)
        self.assertIn("đã bỏ ra 70 cho phát sinh chưa được duyệt, bằng 10% lãi dự báo", c)
        self.assertNotIn(", y", c)
        self.assertNotIn("Chờ trả lời", c)

    def test_viec_chac_chan_tach_rieng(self):
        ct = [d(cong_trinh="A", loai="Nhận thầu", gia_hop_dong=100, thuc_te=40), d(cong_trinh="B", loai="Đầu tư", gia_hop_dong=900, thuc_te=0)]
        o = th.viec_sap_toi([d(goi_viec="G", gia_tri=200, kha_nang=50, trang_thai="Đã nộp"), d(goi_viec="H", gia_tri=20, trang_thai="Trúng")], ct, {**K, "san_luong_can_moi_thang": 20}, NAY, self.r)
        self.assertIn("Việc chắc chắn còn 80, trong đó mới trúng 20; đủ khoảng 4.0 tháng", self.chu(o, True))
        self.assertIn("nhân khả năng trúng còn 100", self.chu(o, False))

    def test_vat_tu_nhan_su(self):
        o = th.vat_tu([d(noi_dung="Thép", dinh_muc=100, thuc_dung=105, gia_mua=10, gia_so_sanh=10, so_bao_gia=3)], K, NAY, self.r)
        self.assertEqual(o, [])
        o = th.vat_tu([d(noi_dung="Thép", dinh_muc=100, thuc_dung=108, gia_mua=11, gia_so_sanh=10, so_bao_gia=1)], K, NAY, self.r)
        self.assertIn("vượt 8.0%; mua 11, cao hơn giá so sánh 10.0%; chỉ có 1 báo giá", self.chu(o, True))
        o = th.nhan_su([d(vi_tri="CHT", tinh_trang="Ổn", nguoi_thay="Có"), d(vi_tri="KTT", tinh_trang="Đang trống")], K, NAY, self.r)
        self.assertEqual(len(o), 1)

    def test_chi_tieu(self):
        n = {"ngay_chot": NAY, "nguoi_phu_trach": "X"}
        o = th.chi_tieu([d(phong="KT", chi_tieu="LN", ke_hoach=100, thuc_hien=-5, chieu_tot="Cao", **n), d(phong="TC", chi_tieu="Vay", ke_hoach=60, thuc_hien=61, chieu_tot="Thấp", **n),
                         d(phong="BDS", chi_tieu="Bán", ke_hoach=10, thuc_hien=9, chieu_tot="Cao", **n), d(phong="TK", chi_tieu="BV", ke_hoach=5, thuc_hien=5, chieu_tot="Cao", can_giam_doc="chốt móng", **n)], K, NAY, self.r)
        c = self.chu(o, True)
        for x in ("KT, LN: -5 so kế hoạch 100, thấp hơn", "TC, Vay: 61 so kế hoạch 60, vượt mức", "XIN GIÁM ĐỐC: chốt móng"):
            self.assertIn(x, c)
        self.assertEqual(self.chu(o, False), "Không có vấn đề: BDS")

    def test_so_cu_van_chay(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "cu.xlsx")
            w = load_workbook(MAU)
            for ten, _ in th.TRANG_THEM.values():
                del w[ten]
            w.save(f)
            so_ = ban_tin.doc_so(f)
            k, ct, *_ = ban_tin.phan_tich(so_, NAY)
            kq = dict(th.tat_ca(so_, k, NAY, ban_tin.Doc(), ct))
            self.assertIn("chưa có số liệu", kq["CÔNG NỢ PHẢI THU"][0][1])
            self.assertEqual(len(gop_so.So(f).trang_moi), 6)

    def test_ket_luan(self):
        with tempfile.TemporaryDirectory() as t:
            f, j = os.path.join(t, "s.xlsx"), os.path.join(t, "k.json")
            w = load_workbook(MAU)
            ds = [{"nhom": "Tiền", "ket_luan": "=1+1", "de_xuat": "b", "can_cu": "c", "han": "2027-01-10"}]
            Path(j).write_text(json.dumps(ds), encoding="utf-8")
            th.ghi_ket_luan(w, j, NAY)
            w.save(f)
            o = th.doc_ket_luan(ban_tin.doc_so(f), NAY + dt.timedelta(days=3))
            self.assertIn("cách đây 3 ngày", o[0])
            self.assertIn("ĐÃ QUA", o[1])
            s = gop_so.So(f)
            self.assertTrue(s.ket_luan_cu)
            self.assertNotIn(th.KET_LUAN, s.wb.sheetnames)
            Path(j).write_text(json.dumps([{"nhom": "Tiền", "ket_luan": "a"}]), encoding="utf-8")
            with self.assertRaises(ban_tin.LoiDuLieu):
                th.ghi_ket_luan(w, j, NAY)


if __name__ == "__main__":
    unittest.main()
