# Pha 2b — Danh sách chờ chủ dự án duyệt từng dòng

Không mục nào dưới đây được viết thành code trước khi chủ dự án duyệt. Trích dẫn lấy nguyên văn từ
`be/ingestion_output.json`. Đối chiếu đầy đủ: `docs/phase2_rule_audit.md`. Ví dụ số tính tay theo công thức
đề xuất; khi viết rule sẽ có test cho đúng các ví dụ này.
Trong Pha 2, mọi trường hợp dưới đây được tool **chặn** (trả "chưa hỗ trợ" kèm căn cứ), không tính.

## B1. Tăng ca ban đêm theo NĐ 145 Điều 57

**Trạng thái: CHƯA DUYỆT — cần người am hiểu luật xem xét. Không viết rule cho tới khi được duyệt.**

Trích (NĐ 145 Điều 57 K1): "Tiền lương làm thêm giờ vào ban đêm | = | Tiền lương giờ thực trả của công việc đang làm
vào ngày làm việc bình thường | x | Mức ít nhất 150% hoặc 200% hoặc 300% | + | Tiền lương giờ thực trả của công việc
đang làm vào ngày làm việc bình thường | x | Mức ít nhất 30% | + | 20% | x | Tiền lương giờ vào ban ngày của ngày làm
việc bình thường hoặc của ngày nghỉ hằng tuần hoặc của ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương | x | Số giờ làm
thêm vào ban đêm"; điểm b1: "ít nhất bằng 100% … đối với trường hợp người lao động không làm thêm giờ vào ban ngày của
ngày đó (trước khi làm thêm giờ vào ban đêm); ít nhất bằng 150% … đối với trường hợp người lao động có làm thêm giờ vào
ban ngày của ngày đó"; b2: "ngày nghỉ hằng tuần, được tính ít nhất bằng 200%"; b3: "ngày nghỉ lễ, tết, ngày nghỉ có
hưởng lương, được tính ít nhất bằng 300%".

Đề xuất: hệ số = M + 0,3 + 0,2 × D; thêm dữ kiện bắt buộc `daytime_overtime_same_day` (chỉ hỏi khi ngày thường).
Căn cứ thêm: NĐ 145 Điều 57 K1. Chỉ hỗ trợ lương theo thời gian (K2 lương sản phẩm: chưa).

| Trường hợp (lương giờ 100.000 đ, 2 giờ đêm) | M | D | Hệ số đề xuất | Đề xuất | Code hiện tại |
|---|---|---|---|---|---|
| Ngày thường, không tăng ca ban ngày | 1,5 | 1,0 | 2,0 | 400.000 | 400.000 |
| Ngày thường, có tăng ca ban ngày | 1,5 | 1,5 | 2,1 | 420.000 | 400.000 |
| Ngày nghỉ hằng tuần | 2,0 | 2,0 | 2,7 | 540.000 | 500.000 |
| Ngày lễ, tết, nghỉ có hưởng lương | 3,0 | 3,0 | 3,9 | 780.000 | 700.000 |

Ghi chú ngày lễ (BLLĐ Điều 98 K1 điểm c): "Vào ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương, ít nhất bằng 300% chưa kể
tiền lương ngày lễ, tết, ngày nghỉ có hưởng lương đối với người lao động hưởng lương ngày." Hệ số chỉ là phần tiền làm
thêm giờ; kết quả của tool phải nói rõ điều này (tool ban ngày hiện đã thêm câu "Khoản này chưa kể tiền lương ngày lễ…").

## B2. Phép năm khi làm chưa đủ 12 tháng theo NĐ 145 Điều 66 K1

**Trạng thái: CHƯA DUYỆT — cần người am hiểu luật xem xét. Không viết rule cho tới khi được duyệt.**

Trích: "Số ngày nghỉ hằng năm của người lao động làm việc chưa đủ 12 tháng theo quy định tại khoản 2 Điều 113 của Bộ
luật Lao động được tính như sau: lấy số ngày nghỉ hằng năm cộng với số ngày được nghỉ tăng thêm theo thâm niên (nếu
có), chia cho 12 tháng, nhân với số tháng làm việc thực tế trong năm để tính thành số ngày được nghỉ hằng năm."

Đề xuất: ngày = (ngày cơ bản + thâm niên // 5) × số tháng / 12. Thêm căn cứ NĐ 145 Điều 66 K1.

| Ví dụ (điều kiện bình thường) | Đề xuất | Code hiện tại |
|---|---|---|
| 6 tháng, thâm niên 5 năm | (12 + 1) / 12 × 6 = **6,5** | 12 × 6 / 12 + 1 = **7** |
| 6 tháng, thâm niên 10 năm | (12 + 2) / 12 × 6 = **7** | 6 + 2 = **8** (test hiện tại `test_annual_leave_is_prorated_and_includes_seniority` đang khóa giá trị 8) |
| 12 tháng, thâm niên 6 năm | 13 | 13 (không đổi) |

Cần quyết thêm: làm tròn số ngày lẻ (6,5) hay để nguyên? Luật không nói trong đoạn đã trích; NĐ 145 Điều 66 K2
chỉ nói cách tính tháng chưa đủ.

Quy tắc tháng chưa đủ (NĐ 145 Điều 66 K2): "Trường hợp người lao động làm việc chưa đủ tháng, nếu tổng số ngày làm việc
và ngày nghỉ có hưởng lương của người lao động (nghỉ lễ, tết, nghỉ hằng năm, nghỉ việc riêng có hưởng lương theo Điều
112, Điều 113, Điều 114 và Điều 115 của Bộ luật Lao động) chiếm tỷ lệ từ 50% số ngày làm việc bình thường trong tháng
theo thỏa thuận thì tháng đó được tính là 01 tháng làm việc để tính ngày nghỉ hằng năm."
Nghỉ không hưởng lương (NĐ 145 Điều 65 K4, được coi là thời gian làm việc): "Thời gian nghỉ việc không hưởng lương nếu
được người sử dụng lao động đồng ý nhưng cộng dồn không quá 01 tháng trong một năm." (con số "01 tháng" đã đối chiếu dữ liệu).
**Chưa chắc** công thức Điều 66 K1 áp dụng cho người có thâm niên dài mà năm nay làm ít tháng vì nghỉ không lương
(Điều 66 K1 viết cho người "làm việc chưa đủ 12 tháng"): cần chuyên gia xác nhận.

## B3. Lãi khi chậm trả khoản vay có lãi (BLDS Điều 466 K5)

**Trạng thái: CHƯA DUYỆT — cần người am hiểu luật xem xét. Không viết rule cho tới khi được duyệt.**

Trích: "5. Trường hợp vay có lãi mà khi đến hạn bên vay không trả hoặc trả không đầy đủ thì bên vay phải trả lãi như
sau: a) Lãi trên nợ gốc theo lãi suất thỏa thuận trong hợp đồng tương ứng với thời hạn vay mà đến hạn chưa trả;
trường hợp chậm trả thì còn phải trả lãi theo mức lãi suất quy định tại khoản 2 Điều 468 của Bộ luật này; b) Lãi trên
nợ gốc quá hạn chưa trả bằng 150% lãi suất vay theo hợp đồng tương ứng với thời gian chậm trả, trừ trường hợp có
thỏa thuận khác."

Đề xuất rule mới gồm hai phần, mỗi phần cần dữ kiện riêng:
- (a) lãi trong hạn chưa trả (số tiền lãi đến hạn chưa trả, số ngày chậm trả khoản lãi đó) × 10%/năm (Điều 468 K2);
- (b) nợ gốc quá hạn × 150% × lãi suất hợp đồng × số ngày chậm / 365 (quy ước 365 ngày).

Ví dụ phần (b): vay 100.000.000 đ, lãi hợp đồng 12%/năm, nợ gốc quá hạn 30 ngày →
100.000.000 × 18% × 30 / 365 = **1.479.452,05 đ**. Phần (a) cần thêm dữ kiện, chưa có ví dụ.
Cần quyết: "trừ trường hợp có thỏa thuận khác" → hỏi người dùng như với đặt cọc?

Phạm vi: vay dân sự giữa cá nhân, pháp nhân không phải tổ chức tín dụng. Căn cứ trong dữ liệu (Nghị quyết
`01_2019_NQ-HDTP` Điều 1): "hợp đồng vay tài sản là tiền giữa cá nhân, pháp nhân không phải là tổ chức tín dụng với nhau
(sau đây gọi là hợp đồng vay tài sản không phải là hợp đồng tín dụng)"; Điều 2 K2: "Hợp đồng vay tài sản không phải là
hợp đồng tín dụng được xác lập kể từ ngày 01-01-2017 thì áp dụng quy định về lãi, lãi suất của Bộ luật Dân sự năm 2015".
Hợp đồng tín dụng (vay của tổ chức tín dụng): không thuộc phạm vi rule này.
Phần (a) (lãi chậm trả trên khoản lãi trong hạn chưa trả) là **diễn giải dễ tranh luận**; không làm.

## B4. Bảng tỷ lệ đóng bảo hiểm

**Trạng thái: CHƯA DUYỆT — cần người am hiểu luật xem xét. Không viết rule cho tới khi được duyệt.**

Dữ liệu hiện có **không có** văn bản quy định tỷ lệ đóng. BLLĐ Điều 168 K1 chỉ quy định nghĩa vụ tham gia:
"Người sử dụng lao động, người lao động phải tham gia bảo hiểm xã hội bắt buộc, bảo hiểm y tế, bảo hiểm thất nghiệp".

Cần bổ sung vào `DATA/` (chủ dự án chọn đúng văn bản và bản còn hiệu lực; tôi không điền số hiệu hay tỷ lệ từ trí nhớ):
- Luật Bảo hiểm xã hội (tỷ lệ đóng BHXH bắt buộc của người lao động và người sử dụng lao động);
- Luật Bảo hiểm y tế và văn bản hướng dẫn (tỷ lệ đóng BHYT);
- Luật Việc làm hoặc văn bản thay thế (tỷ lệ đóng BHTN);
- văn bản về quỹ bảo hiểm tai nạn lao động, bệnh nghề nghiệp nếu muốn tính phần người sử dụng lao động.

Sau khi index: bảng cấu hình `rules/lao_dong/insurance_rates` gồm loại quỹ, bên đóng, tỷ lệ, văn bản/Điều/Khoản,
ngày hiệu lực; tool chọn dòng theo ngày tính. Ví dụ số chỉ lập được khi có văn bản.

## B5. Rule xác định điều kiện hưởng trợ cấp thôi việc, mất việc làm

**Trạng thái: CHƯA DUYỆT — cần người am hiểu luật xem xét. Không viết rule cho tới khi được duyệt.**

Trích BLLĐ Điều 46 K1: "Khi hợp đồng lao động chấm dứt theo quy định tại các khoản 1, 2, 3, 4, 6, 7, 9 và 10 Điều 34
của Bộ luật này thì người sử dụng lao động có trách nhiệm trả trợ cấp thôi việc cho người lao động đã làm việc thường
xuyên cho mình từ đủ 12 tháng trở lên, … trừ trường hợp đủ điều kiện hưởng lương hưu theo quy định của pháp luật về
bảo hiểm xã hội và trường hợp quy định tại điểm e khoản 1 Điều 36 của Bộ luật này."
Trích BLLĐ Điều 47 K1: "… đã làm việc thường xuyên cho mình từ đủ 12 tháng trở lên mà bị mất việc làm theo quy định
tại khoản 11 Điều 34 của Bộ luật này".
Trích NĐ 145 Điều 8 K1 điểm b: "Người lao động tự ý bỏ việc mà không có lý do chính đáng từ 05 ngày làm việc liên tục
trở lên quy định tại điểm e khoản 1 Điều 36 của Bộ luật Lao động."

Đề xuất ánh xạ (lý do chấm dứt là dữ kiện người dùng chọn từ 13 khoản Điều 34, tool đã hỏi từ Pha 2):

| Lý do (Điều 34) | Trợ cấp | Điều kiện thêm |
|---|---|---|
| K1, K2, K3, K4, K6, K7, K9, K10 | thôi việc (Điều 46) | ≥ 12 tháng; không đủ điều kiện lương hưu; K10 không phải do điểm e K1 Điều 36 |
| K11 | mất việc làm (Điều 47) | ≥ 12 tháng |
| K5, K8, K12, K13 | không thuộc Điều 46, 47 | — |

Ví dụ: làm 72 tháng, BHTN 24 tháng, lương bình quân 15.000.000 đ, lý do K1 (hết hạn hợp đồng), chưa đủ điều kiện
lương hưu → đủ điều kiện, 4 năm × 0,5 × 15.000.000 = **30.000.000 đ** (thay cho kết quả "nếu đủ điều kiện" hiện nay).
Lý do K8 (sa thải) → không thuộc Điều 46: **0 đ**, kèm căn cứ.
Cần quyết: dữ kiện "đủ điều kiện hưởng lương hưu" là kết luận pháp lý (theo luật BHXH, chưa có trong dữ liệu) —
hỏi người dùng hay để "chưa xác định"?

Ngoại lệ cần thêm vào bảng ánh xạ:
- **K9** (người lao động đơn phương chấm dứt): chỉ thuộc Điều 46 khi chấm dứt **đúng** luật (Điều 35). Chấm dứt trái
  luật: BLLĐ Điều 40 K1 "Không được trợ cấp thôi việc."
- **K10** (người sử dụng lao động đơn phương chấm dứt): nếu chấm dứt trái luật, BLLĐ Điều 41 K2: "Trường hợp người lao
  động không muốn tiếp tục làm việc thì ngoài khoản tiền phải trả quy định tại khoản 1 Điều này người sử dụng lao động
  phải trả trợ cấp thôi việc theo quy định tại Điều 46 của Bộ luật này để chấm dứt hợp đồng lao động." (K1 gồm khoản
  "ít nhất bằng 02 tháng tiền lương theo hợp đồng lao động" và các khoản khác).
- **Thời gian đã được chi trả trước đó** (BLLĐ Điều 46 K2): "Thời gian làm việc để tính trợ cấp thôi việc là tổng thời
  gian người lao động đã làm việc thực tế cho người sử dụng lao động trừ đi thời gian người lao động đã tham gia bảo hiểm
  thất nghiệp theo quy định của pháp luật về bảo hiểm thất nghiệp và thời gian làm việc đã được người sử dụng lao động
  chi trả trợ cấp thôi việc, trợ cấp mất việc làm."
  Kiểm tra code (2026-10-19): `rules/lao_dong/_compensation.benefit_years` tính `actual - unemployment - paid`
  (lỗi nếu < 0); tool hỏi bắt buộc `previously_compensated_months`; "chưa từng nhận" được code chuyển thành 0. Khớp K2.

## B6. Trần lãi suất 20%/năm thành giá trị cấu hình

**Trạng thái: CHƯA DUYỆT — cần người am hiểu luật xem xét. Không viết rule cho tới khi được duyệt.**

Trích BLDS Điều 468 K1: "lãi suất theo thỏa thuận không được vượt quá 20%/năm của khoản tiền vay, trừ trường hợp luật
khác có liên quan quy định khác. Căn cứ tình hình thực tế và theo đề xuất của Chính phủ, Ủy ban thường vụ Quốc hội
quyết định điều chỉnh mức lãi suất nói trên".

Đề xuất: thay hằng số `MAX_ANNUAL_RATE` bằng bảng `{mức, văn bản, Điều/Khoản, ngày hiệu lực}`; dòng đầu là 20%/năm,
BLDS 2015 Điều 468 K1. Tool chọn dòng theo ngày trả nợ (Điều 468 K2: "tại thời điểm trả nợ").
Ví dụ: ngày trả nợ trong hiệu lực dòng 20% → mức không thỏa thuận = 10%/năm, như hiện nay.

## B7. Lương bình quân 6 tháng liền kề

**Trạng thái: CHƯA DUYỆT — cần người am hiểu luật xem xét. Không viết rule cho tới khi được duyệt.**

Trích BLLĐ Điều 46 K3: "Tiền lương để tính trợ cấp thôi việc là tiền lương bình quân của 06 tháng liền kề theo hợp
đồng lao động trước khi người lao động thôi việc." NĐ 145 Điều 8 K5 điểm a: "tiền lương bình quân của 06 tháng liền
kề theo hợp đồng lao động trước khi người lao động thôi việc, mất việc làm."

Pha 2 đã làm: tool hỏi đúng con số này với câu: "Tiền lương bình quân của 06 tháng liền kề theo hợp đồng lao động
trước khi bạn thôi việc/mất việc là bao nhiêu (VND)?"; một con số "lương" chung chung không được dùng thay.
Đề xuất Pha 2b (cần duyệt): cho phép người dùng nhập lương từng tháng của 6 tháng, code tính bình quân.
Ví dụ: 14, 14, 15, 15, 16, 16 triệu → bình quân **15.000.000 đ**. Trường hợp nhiều hợp đồng kế tiếp
(NĐ 145 Điều 8 K5 điểm b) và hợp đồng vô hiệu: chưa hỗ trợ.

Định nghĩa tiền lương (BLLĐ Điều 90 K1): "Tiền lương là số tiền mà người sử dụng lao động trả cho người lao động theo
thỏa thuận để thực hiện công việc, bao gồm mức lương theo công việc hoặc chức danh, phụ cấp lương và các khoản bổ sung
khác." → "tiền lương theo hợp đồng" gồm cả phụ cấp lương và khoản bổ sung đã thỏa thuận; câu hỏi của tool nên nhắc điều này.

## B8. Tên văn bản chính thức của 3 văn bản các rule đang dựa vào (đề xuất, chờ duyệt từng dòng — D8)

**Trạng thái: CHƯA DUYỆT — chủ dự án đối chiếu từng dòng. Bảng đã ghi sẵn ở `be/config/official_doc_names.json`, chưa nối vào prompt hay validator.**

Bằng chứng trích từ chính file `.docx` trong `DATA/` (đọc bằng python-docx ngày 2026-10-18). Khối số hiệu/ngày nằm trong
**bảng tiêu đề** (`table[0]`) của file; bước ingestion hiện chỉ đọc đoạn văn, nên khối này không có trong chunk và
`doc_name` đang là tên file. Không đổi schema, không index lại; chỉ là bảng ánh xạ (D8, làm ở đầu Pha 3).

Đã đối chiếu nguồn chính thức (công báo, cơ sở dữ liệu quốc gia về văn bản pháp luật): **chưa** cho cả 3 dòng.

| `doc_name` hiện tại | Tên chính thức đề xuất | Bằng chứng (nguyên văn) |
|---|---|---|
| `VBPLHN2026` | Văn bản hợp nhất số 18/VBHN-VPQH ngày 12/02/2026 của Văn phòng Quốc hội: Bộ luật Lao động số 45/2019/QH14 (sửa đổi, bổ sung bởi Luật số 71/2025/QH15, 113/2025/QH15, 124/2025/QH15) | `table[0]`: "VĂN PHÒNG QUỐC HỘI … Số: 18/VBHN-VPQH \| Hà Nội, ngày 12 tháng 02 năm 2026"; đoạn [0]–[1]: "BỘ LUẬT / LAO ĐỘNG"; đoạn [2]: "Bộ luật Lao động số 45/2019/QH14 ngày 20 tháng 11 năm 2019 của Quốc hội, có hiệu lực kể từ ngày 01 tháng 01 năm 2021, được sửa đổi, bổ sung bởi:"; đoạn [3]–[5]: "Luật Công nghiệp công nghệ số số 71/2025/QH15 …", "Luật Dân số số 113/2025/QH15 …", "Luật Giáo dục nghề nghiệp số 124/2025/QH15 …" (dữ liệu gốc ghi "số số") |
| `145_2020_ND-CP_459400` | Nghị định số 145/2020/NĐ-CP ngày 14/12/2020 của Chính phủ quy định chi tiết và hướng dẫn thi hành một số điều của Bộ luật Lao động về điều kiện lao động và quan hệ lao động | `table[0]`: "CHÍNH PHỦ … Số: 145/2020/NĐ-CP \| Hà Nội, ngày 14 tháng 12 năm 2020"; đoạn [0]–[1]: "NGHỊ ĐỊNH / QUY ĐỊNH CHI TIẾT VÀ HƯỚNG DẪN THI HÀNH MỘT SỐ ĐIỀU CỦA BỘ LUẬT LAO ĐỘNG VỀ ĐIỀU KIỆN LAO ĐỘNG VÀ QUAN HỆ LAO ĐỘNG" |
| `91_2015_QH13_296215` | Bộ luật Dân sự số 91/2015/QH13 ngày 24/11/2015 của Quốc hội | `table[0]`: "QUỐC HỘI … Luật số: 91/2015/QH13 \| Hà Nội, ngày 24 tháng 11 năm 2015"; đoạn [0]–[1]: "BỘ LUẬT / DÂN SỰ"; Điều 689: "Bộ luật này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2017." |

Ghi chú: hằng số hiển thị trong code hiện là "Bộ luật Lao động 2019 (VBHN 2026)", "Nghị định 145/2020/NĐ-CP",
"Bộ luật Dân sự 2015 (Luật số 91/2015/QH13)" — không mâu thuẫn với bằng chứng nhưng chưa đủ (thiếu số VBHN, ngày).
Hiệu lực theo thời điểm: chủ dự án tự xác nhận (Pha 2, mục 5).

## Gợi ý tool mới (mục 10, chỉ để bàn ở pha sau)

Mỗi tool theo quy trình: đề xuất công thức + căn cứ trích nguyên văn → chủ dự án duyệt → mới viết rule.
- Tiền lương ngày nghỉ hằng năm chưa nghỉ khi thôi việc (BLLĐ Điều 113 K3, NĐ 145 Điều 67 K3).
- Tiền lương làm việc ban đêm không phải tăng ca (BLLĐ Điều 98 K2).
- Thời hạn báo trước khi đơn phương chấm dứt hợp đồng (BLLĐ Điều 35, 36): tra số ngày, không tính tiền.

## Ghi chú đối chiếu

Đã đối chiếu sơ bộ với nguồn thứ cấp ngày 2026-10-19 (do một trợ lý AI thực hiện, không phải luật sư), chưa có chuyên gia
pháp lý xác nhận.
