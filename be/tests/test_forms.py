"""Offline checks for Part I (blank forms): parsing rules (FORM-MAP, approved 2026-10-21)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from forms.parse import parse

FORM = "\n".join([
    "Mẫu số 09/PLIII",
    "TÊN DOANH NGHIỆP (1)",
    "BÁO CÁO TÌNH HÌNH HOẠT ĐỘNG CHO THUÊ LẠI LAO ĐỘNG",
    "1. Địa chỉ trụ sở (2):",
    "2. Loại hình (3): Doanh nghiệp nhà nước (1)",  # (1) twice in the body: not paired
    "(1) | (2) | (3) | (4)",                        # column numbers, not boxes
    "3. Số điện thoại (5):",
    "ĐẠI DIỆN DOANH NGHIỆP (Chữ ký, dấu)",
    "- Như trên;",                                  # after the signature but not a numbered note: dropped
    "(1) Tên doanh nghiệp thực hiện báo cáo.",
    "(2) Ghi đầy đủ địa chỉ nơi đặt trụ sở",
    "chính của doanh nghiệp.",                      # wraps onto the next line
    "(3) Đánh dấu X vào ô tương ứng.",
    "(5), (6) Ghi rõ số nhà, đường phố.",            # one note for two marks: general, so (5) is ambiguous
])


class FormParseTests(unittest.TestCase):
    def test_strict_pairing_column_rows_and_signature_block(self):
        p = parse({"content": FORM, "is_fragment": False})
        self.assertEqual(p["form_no"], "09/PLIII")
        self.assertEqual(p["title"], "BÁO CÁO TÌNH HÌNH HOẠT ĐỘNG CHO THUÊ LẠI LAO ĐỘNG")
        self.assertEqual([(g["mark"], g["note"]) for g in p["guided"]],
                         [("2", "Ghi đầy đủ địa chỉ nơi đặt trụ sở chính của doanh nghiệp."), ("3", "Đánh dấu X vào ô tương ứng.")])
        self.assertEqual(p["ambiguous"], ["1", "5"])       # a note exists but the mark repeats / the note is shared
        self.assertEqual(p["unguided"], [])
        self.assertEqual(p["general_notes"], ["(1) Tên doanh nghiệp thực hiện báo cáo.", "(5), (6) Ghi rõ số nhà, đường phố."])
        self.assertEqual(p["sections"][:2], ["1. Địa chỉ trụ sở (2):", "2. Loại hình (3): Doanh nghiệp nhà nước (1)"])

    def test_number_in_a_table_cell_mid_form_notes_and_grouped_notes(self):
        text = "\n".join(["Tỉnh/thành phố: ....", "Xã/phường: | Mẫu số 03", "PHIẾU THÔNG TIN VỀ NGƯỜI LAO ĐỘNG",
                          "4. Số CCCD(1) 5. Nơi ở(2):", "Ghi chú:", "- (1), (2) Ghi rõ theo giấy tờ tùy thân.",
                          "BẢNG KÊ CHI TIẾT KHÁC", "6. Nghề nghiệp(3):"])
        p = parse({"content": text, "is_fragment": True})
        self.assertEqual(p["form_no"], "03")              # flattened header table, Thông tư 11/2022
        self.assertEqual(p["ambiguous"], ["1", "2"])      # one note for two marks: not paired, not "no guidance"
        self.assertEqual([u["mark"] for u in p["unguided"]], ["3"])  # the note block ended at the upper-case line
        self.assertTrue(p["fragment"])



class FormKeyTests(unittest.TestCase):
    def test_key_collision_allows_parts_and_identical_copies_only(self):
        from forms.index import key_collisions
        row = lambda prov, text, h: {"doc_number": "145/2020/NĐ-CP", "provision_id": prov, "content_hash": h,
                                     "content": f"Mẫu số 09/PLIII\n{text}", "is_fragment": False}
        parts = [row("p1", "phần 1", "h1"), row("p1", "phần 2", "h2")]          # one provision split in two
        copy = [row("p2", "phần 1", "h1"), row("p2", "phần 2", "h2")]           # the same parts from another source
        self.assertEqual(key_collisions(parts + copy), {})
        toc = [row("p3", "Thông báo về việc …", "h9")]                        # a list-of-forms line under the same key
        self.assertEqual(list(key_collisions(parts + toc)), ["145/2020/NĐ-CP#09/PLIII"])


class ExclusionTests(unittest.TestCase):
    """Decision A + B2 (owner, 2026-10-21) against the real data file (offline, no index)."""

    def test_exactly_the_14_list_fragments_are_excluded_and_no_real_form(self):
        from forms.index import EXCLUDED, SPLIT_BY_SOURCE, form_key, indexable, key_collisions, load_rows, to_points
        rows = load_rows()
        ids = {r["chunk_id"] for r in rows}
        self.assertEqual(len(EXCLUDED), 14)
        self.assertTrue(EXCLUDED <= ids)                                  # every excluded id exists
        keys = lambda rs: {form_key(r["doc_number"], parse(r)["form_no"]) for r in rs}
        kept = indexable(rows)
        self.assertEqual(len(kept), 198)
        self.assertEqual(keys(kept), keys(rows))                          # no form disappears: each key keeps its real form
        for r in rows:
            if r["chunk_id"] in EXCLUDED:
                self.assertLess(len(r["content"]), 800)                   # short list fragments only
        self.assertEqual(key_collisions(kept), {})
        split = [p for p in to_points(kept) if p["form_key"].split("@")[0] in SPLIT_BY_SOURCE]
        self.assertEqual(len({p["form_key"] for p in split}), 2)          # B2: two sources, two keys
        self.assertTrue(all(p["is_fragment"] for p in split))             # both warn as fragments


if __name__ == "__main__":
    unittest.main()
