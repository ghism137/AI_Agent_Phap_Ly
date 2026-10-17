"""Input schema of the 7 legal tools: parameter kind, unit, range and the question asked when it is missing.

Kinds: money (VND > 0), count (number with min/max), rate (annual interest, normalised by code), choice (closed
list), flag (yes/no). Values are read from the user's own words; nothing here is a legal default.
"""

from __future__ import annotations

from rules.dan_su._common import LAW as CIVIL_CODE, LAW_SOURCE as CIVIL_SOURCE
from rules.lao_dong._common import LAW as LABOUR_CODE, LAW_SOURCE as LABOUR_SOURCE
from rules.lao_dong.severance import DECREE, DECREE_SOURCE


def civil(article: str, clause: str | None = None) -> dict:
    return {"document": CIVIL_CODE, "article": article, "clause": clause, "point": None, "source": CIVIL_SOURCE}


def labour(article: str, clause: str | None = None) -> dict:
    return {"document": LABOUR_CODE, "article": article, "clause": clause, "point": None, "source": LABOUR_SOURCE}


def decree(article: str, clause: str | None = None) -> dict:
    return {"document": DECREE, "article": article, "clause": clause, "point": None, "source": DECREE_SOURCE}


# Labels are the opening words of each clause of BLLĐ Điều 34 (verbatim in DATA/Lao_Dong/luat/VBPLHN2026.docx).
TERMINATION_REASONS = {
    "khoan_1": "Hết hạn hợp đồng lao động",
    "khoan_2": "Đã hoàn thành công việc theo hợp đồng lao động",
    "khoan_3": "Hai bên thỏa thuận chấm dứt hợp đồng lao động",
    "khoan_4": "Người lao động bị kết án phạt tù (không được hưởng án treo), tử hình hoặc bị cấm làm công việc ghi trong hợp đồng",
    "khoan_5": "Người lao động là người nước ngoài bị trục xuất",
    "khoan_6": "Người lao động chết; bị Tòa án tuyên bố mất năng lực hành vi dân sự, mất tích hoặc đã chết",
    "khoan_7": "Người sử dụng lao động là cá nhân chết/mất tích/mất năng lực hành vi; hoặc không phải cá nhân mà chấm dứt hoạt động",
    "khoan_8": "Người lao động bị xử lý kỷ luật sa thải",
    "khoan_9": "Người lao động đơn phương chấm dứt hợp đồng lao động theo Điều 35",
    "khoan_10": "Người sử dụng lao động đơn phương chấm dứt hợp đồng lao động theo Điều 36",
    "khoan_11": "Người sử dụng lao động cho người lao động thôi việc theo Điều 42 và Điều 43",
    "khoan_12": "Giấy phép lao động của người nước ngoài hết hiệu lực",
    "khoan_13": "Thử việc không đạt yêu cầu hoặc một bên hủy bỏ thỏa thuận thử việc",
}

# Choice -> (regex the user's words must match, substring that must be absent). "no" needs a negation word.
NEGATION_EVIDENCE = {"yes": (r"thỏa thuận", r"không|chưa"), "no": (r"\b(không|chưa)\b", None)}

AVERAGE_SALARY = ("Tiền lương bình quân của 06 tháng liền kề theo hợp đồng lao động trước khi bạn thôi việc/mất việc "
                  "là bao nhiêu (VND)?")
BENEFIT_PARAMS = {
    "actual_worked_months": {"kind": "count", "min": 0, "unit": "tháng",
                             "ask": "Tổng thời gian bạn đã làm việc thực tế cho người sử dụng lao động là bao nhiêu tháng?"},
    "unemployment_insurance_months": {"kind": "count", "min": 0, "unit": "tháng",
                                      "ask": "Trong thời gian đó, bạn đã tham gia bảo hiểm thất nghiệp bao nhiêu tháng?"},
    "previously_compensated_months": {"kind": "count", "min": 0, "unit": "tháng",
                                      "ask": "Có bao nhiêu tháng làm việc đã được người sử dụng lao động chi trả trợ cấp "
                                             "thôi việc, trợ cấp mất việc làm trước đây? (Chưa từng nhận thì trả lời 0.)"},
    "average_salary": {"kind": "money", "unit": "VND", "ask": AVERAGE_SALARY,
                       "hint": "only the average of the 6 consecutive months before leaving; a plain 'salary' is not it"},
    "termination_reason": {"kind": "choice", "choices": TERMINATION_REASONS, "fact_only": True,
                           "ask": "Hợp đồng lao động của bạn chấm dứt vì lý do nào? Chọn một trường hợp: "
                                  + "; ".join(f"({k.split('_')[1]}) {v}" for k, v in TERMINATION_REASONS.items()) + "."},
}

TOOL_SPECS: dict[str, dict] = {
    "lao_dong.overtime": {
        "description": "Tiền lương làm thêm giờ tối thiểu (BLLĐ Điều 98), lương theo thời gian.",
        "params": {
            "hourly_wage": {"kind": "money", "unit": "VND/giờ",
                            "ask": "Tiền lương giờ thực trả của công việc đang làm vào ngày làm việc bình thường là bao nhiêu (VND/giờ)?"},
            "hours": {"kind": "count", "min": 0, "exclusive_min": True, "unit": "giờ",
                      "ask": "Bạn đã làm thêm bao nhiêu giờ?"},
            "day_type": {"kind": "choice", "choices": {"weekday": "ngày thường", "weekly_rest": "ngày nghỉ hằng tuần",
                                                       "public_holiday": "ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương"},
                         "ask": "Bạn làm thêm vào ngày thường, ngày nghỉ hằng tuần hay ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương?"},
            "night": {"kind": "flag", "ask": "Giờ làm thêm có vào ban đêm không?"},
        },
    },
    "lao_dong.leave": {
        "description": "Số ngày nghỉ hằng năm (BLLĐ Điều 113, 114).",
        "params": {
            "worked_months": {"kind": "count", "min": 0, "exclusive_min": True, "max": 12, "unit": "tháng",
                              "ask": "Trong năm, bạn đã làm việc bao nhiêu tháng cho người sử dụng lao động này (tối đa 12)?"},
            "category": {"kind": "choice", "choices": {
                "normal": "công việc trong điều kiện bình thường",
                "hazardous": "người lao động chưa thành niên, người khuyết tật, hoặc nghề, công việc nặng nhọc, độc hại, nguy hiểm",
                "especially_hazardous": "nghề, công việc đặc biệt nặng nhọc, độc hại, nguy hiểm"},
                "ask": "Bạn làm công việc trong điều kiện bình thường; là người chưa thành niên, người khuyết tật hoặc làm "
                       "nghề nặng nhọc, độc hại, nguy hiểm; hay làm nghề đặc biệt nặng nhọc, độc hại, nguy hiểm?"},
            "years_with_employer": {"kind": "count", "min": 0, "unit": "năm",
                                    "ask": "Bạn đã làm việc cho người sử dụng lao động này tổng cộng bao nhiêu năm?"},
        },
    },
    "lao_dong.insurance": {
        "description": "Tiền đóng bảo hiểm xã hội, y tế, thất nghiệp theo mức đóng.",
        "params": {
            "contribution_base": {"kind": "money", "unit": "VND", "ask": "Tiền lương làm căn cứ đóng bảo hiểm là bao nhiêu (VND)?"},
            # Rates come from an approved table (phase 2b), never from the user or the LLM.
            "employee_rate": {"kind": "config"}, "employer_rate": {"kind": "config"},
        },
    },
    "lao_dong.severance": {"description": "Trợ cấp thôi việc (BLLĐ Điều 46).", "params": BENEFIT_PARAMS},
    "lao_dong.job_loss": {"description": "Trợ cấp mất việc làm (BLLĐ Điều 47).", "params": BENEFIT_PARAMS},
    "dan_su.late_payment": {
        "description": "Tiền lãi do chậm trả tiền (BLDS Điều 357, 466, 468).",
        "params": {
            "principal": {"kind": "money", "unit": "VND", "ask": "Số tiền chậm trả là bao nhiêu (VND)?"},
            "overdue_days": {"kind": "count", "min": 0, "exclusive_min": True, "unit": "ngày",
                             "ask": "Bên có nghĩa vụ đã chậm trả bao nhiêu ngày?"},
            "debt_type": {"kind": "choice", "fact_only": True, "choices": {
                "interest_bearing_loan": "khoản vay có thỏa thuận lãi",
                "interest_free_loan": "khoản vay không có lãi",
                "not_a_loan": "nghĩa vụ trả tiền khác, không phải khoản vay"},
                # "cho vay" or "lãi chậm trả" alone says nothing about loan interest (seen on C02/M03)
                "evidence": {"interest_bearing_loan": (r"(?<!không )(có lãi|lấy lãi|tính lãi)|lãi suất (vay |cho vay )?\d"
                                                       r"|\d\s*%", "chậm trả"),
                             "interest_free_loan": (r"không (có |lấy |tính )?lãi\b(?! suất)", None)},
                "ask": "Đây có phải khoản vay không, và khoản vay có thỏa thuận lãi không?"},
            "rate_agreed": {"kind": "flag", "fact_only": True, "evidence": NEGATION_EVIDENCE,
                            "ask": "Hai bên có thỏa thuận lãi suất cho việc chậm trả không?"},
            "annual_rate": {"kind": "rate", "unit": "%/năm", "required_if": ("rate_agreed", True),
                            "ask": "Lãi suất chậm trả hai bên đã thỏa thuận là bao nhiêu %/năm?"},
        },
    },
    "dan_su.deposit": {
        "description": "Xử lý tiền đặt cọc bằng tiền (BLDS Điều 328).",
        "params": {
            "deposit_amount": {"kind": "money", "unit": "VND", "ask": "Số tiền đặt cọc là bao nhiêu (VND)?"},
            "outcome": {"kind": "choice", "choices": {
                "performed": "hợp đồng đã được giao kết, thực hiện",
                "depositor_breached": "bên đặt cọc từ chối giao kết, thực hiện hợp đồng",
                "recipient_breached": "bên nhận đặt cọc từ chối giao kết, thực hiện hợp đồng"},
                "ask": "Hợp đồng đã được giao kết, thực hiện; hay bên đặt cọc từ chối; hay bên nhận đặt cọc từ chối giao kết, thực hiện hợp đồng?"},
            "custom_agreement": {"kind": "flag", "fact_only": True, "evidence": NEGATION_EVIDENCE,
                                 "ask": "Hai bên có thỏa thuận riêng về xử lý tiền cọc không?"},
        },
    },
}


def asked_params(tool: str, facts: dict) -> list[str]:
    """Parameters the user must supply, in schema order; conditional ones only when their condition holds."""
    names = []
    for name, spec in TOOL_SPECS[tool]["params"].items():
        if spec["kind"] == "config":
            continue
        condition = spec.get("required_if")
        if condition and facts.get(condition[0]) != condition[1]:
            continue
        names.append(name)
    return names
