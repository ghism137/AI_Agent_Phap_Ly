"""Unlawful unilateral termination tool (BLLĐ Điều 40 worker, Điều 41 employer); TOOLS_V2=1.

Composes the notice rule (Điều 35 Khoản 1 / Điều 36 Khoản 2) with the wage option the user picks (_wage_options.py).
Questions come in rounds: who/contract/notice/pay option first, then that option's wage facts, then the periods.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.citations import labour
from legal_tools.formatting import money, number
from legal_tools.lao_dong._wage_options import NOTICE_PARAM, OFF_PARAM, OPTIONS, PERIOD_PARAMS, WAGE_PARAMS, shown
from rules.lao_dong.unlawful_termination import NOTICE_CLAUSE, calculate, notice_shortfall
from rules.lao_dong.wage_basis import Period

SIDES = {"worker": "người lao động đơn phương chấm dứt hợp đồng trái pháp luật (ví dụ nghỉ ngang, báo trước không đủ)",
         "employer": "người sử dụng lao động đơn phương chấm dứt hợp đồng trái pháp luật (ví dụ cho nghỉ việc trái luật)"}
CONTRACTS = {"indefinite": "hợp đồng lao động không xác định thời hạn",
             "fixed_12_36": "hợp đồng lao động xác định thời hạn từ 12 tháng đến 36 tháng",
             "fixed_under_12": "hợp đồng lao động xác định thời hạn dưới 12 tháng",
             "special": "ngành, nghề, công việc đặc thù có thời hạn báo trước riêng"}
UNIT_TEXT = {"calendar_days": "ngày", "workdays": "ngày làm việc"}
START = ("side", "contract_type", "notice_given_days", "pay_basis")


class UnlawfulTermination(LegalTool):
    name = "lao_dong.unlawful_termination"
    description = ("Khoản tiền phải trả khi đơn phương chấm dứt hợp đồng lao động trái pháp luật (BLLĐ Điều 40 và Điều 41), "
                   "theo cách tính lương người dùng chọn.")
    params = {
        "side": Param("choice", choices=SIDES, ask="Bên nào đơn phương chấm dứt hợp đồng trái pháp luật: người lao động "
                                                   "hay người sử dụng lao động?"),
        "contract_type": Param("choice", choices=CONTRACTS, ask="Hợp đồng lao động là loại nào: không xác định thời hạn; "
                               "xác định thời hạn từ 12 đến 36 tháng; dưới 12 tháng; hay ngành, nghề đặc thù?"),
        "notice_given_days": Param("count", min=0, unit="ngày",
                                   ask="Bên chấm dứt hợp đồng đã báo trước bao nhiêu ngày? (Không báo trước thì trả lời 0.)"),
        **WAGE_PARAMS, **PERIOD_PARAMS,
    }

    def _shortfall(self, facts: dict) -> tuple[Decimal, str, Decimal] | None:
        if facts.get("contract_type") in (None, "special") or not isinstance(facts.get("notice_given_days"), Decimal):
            return None
        return notice_shortfall(facts["contract_type"], facts["notice_given_days"])

    def asked_params(self, facts: dict) -> list[str]:
        """Round 1: START; then the chosen option's wage facts; then its period counts once the shortfall is known."""
        names = list(START)
        option = OPTIONS.get(facts.get("pay_basis"))
        if option is None:
            return names
        names += option.params
        shortfall = self._shortfall(facts)
        if shortfall is None:
            return names
        _, unit, missing = shortfall
        if missing:  # a count the code cannot know: workdays/shifts inside the missing calendar days
            names += [NOTICE_PARAM[u] for u in option.period_units if u in NOTICE_PARAM and u != unit]
        if facts.get("side") == "employer":
            names += [OFF_PARAM[u] for u in option.period_units]
        return names

    def cross_check(self, facts: dict) -> dict[str, str]:
        shortfall = self._shortfall(facts)
        workdays = facts.get("notice_workdays")
        if shortfall and shortfall[1] == "calendar_days" and isinstance(workdays, Decimal) and workdays > shortfall[2]:
            return {"notice_workdays": "out_of_range"}  # more workdays than missing calendar days
        return {}

    def context(self, facts: dict) -> tuple[list[str], dict[str, str]]:
        shortfall = self._shortfall(facts)
        if shortfall is None or facts.get("side") not in NOTICE_CLAUSE:
            return [], {}
        required, unit, missing = shortfall
        article, clause = NOTICE_CLAUSE[facts["side"]]
        d = {"required": number(str(required)), "given": number(str(facts["notice_given_days"])),
             "missing": number(str(missing)), "where": f"{clause} {article}"}
        return [f"Theo {d['where']} Bộ luật Lao động, thời hạn báo trước tối thiểu là {d['required']} {UNIT_TEXT[unit]}; "
                f"đã báo trước {d['given']} ngày nên còn thiếu {d['missing']} {UNIT_TEXT[unit]}."], d

    def decline(self, facts: dict) -> dict | None:
        side = facts.get("side")
        if facts.get("contract_type") == "special":
            article, clause = NOTICE_CLAUSE.get(side, NOTICE_CLAUSE["worker"])
            return self.declined("special_notice_period", "Thời hạn báo trước của ngành, nghề, công việc đặc thù do Chính "
                                 "phủ quy định riêng; hệ thống chưa hỗ trợ tính trường hợp này.", [labour(article, clause)], facts)
        shortfall = self._shortfall(facts)
        if side == "worker" and shortfall and not shortfall[2]:
            return self.declined("notice_sufficient", "Người lao động đã báo trước đủ thời hạn theo Khoản 1 Điều 35 Bộ luật "
                                 "Lao động nên không phải bồi thường theo Điều 40 vì lý do báo trước.",
                                 [labour("Điều 35", "Khoản 1"), labour("Điều 40", "Khoản 2")], facts)
        return None

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        option = OPTIONS[inputs["pay_basis"]]
        required, unit, missing = notice_shortfall(inputs["contract_type"], inputs["notice_given_days"])
        given = {u: inputs.get(NOTICE_PARAM.get(u, "")) for u in ("workdays", "shifts")}
        notice = Period(calendar_days=missing, **{u: (missing if u == unit else (Decimal(v) if v else None))
                                                 for u, v in given.items()})
        off = None
        if inputs["side"] == "employer":
            off = Period(**{u: Decimal(inputs[p]) for u, p in OFF_PARAM.items() if inputs.get(p) is not None})
        return calculate(inputs["side"], inputs["contract_type"], inputs["notice_given_days"],
                         option.make(inputs), notice, off)

    def annotate(self, facts: dict, output: dict) -> tuple[list[dict], list[str]]:
        notes = ["Luật không quy định cách quy đổi tiền lương theo ngày hoặc theo ca; kết quả tính theo cách bạn chọn: "
                 + OPTIONS[facts["pay_basis"]].label + ".",
                 "Hệ thống không xác định việc chấm dứt có trái pháp luật hay không (Điều 39 Bộ luật Lao động)."]
        if facts["side"] == "worker":
            notes.append("Người lao động còn không được trợ cấp thôi việc (Khoản 1 Điều 40) và phải hoàn trả chi phí đào "
                         "tạo nếu có (Khoản 3 Điều 40); nếu thuộc trường hợp không cần báo trước tại Khoản 2 Điều 35 thì "
                         "không phải bồi thường.")
            return [labour("Điều 39"), labour("Điều 40", "Khoản 1"), labour("Điều 40", "Khoản 3"),
                    labour("Điều 35", "Khoản 2")], notes
        notes += ["Chưa gồm tiền đóng bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp cho những ngày không được làm "
                  "việc (Khoản 1 Điều 41).",
                  "Nếu bạn không muốn tiếp tục làm việc: thêm trợ cấp thôi việc theo Điều 46 (Khoản 2 Điều 41). Nếu người "
                  "sử dụng lao động không muốn nhận lại và bạn đồng ý: thêm khoản bồi thường thỏa thuận ít nhất bằng 02 "
                  f"tháng tiền lương, tức ít nhất {money(output['result']['two_months'])} đồng (Khoản 3 Điều 41)."]
        return [labour("Điều 39"), labour("Điều 41", "Khoản 2"), labour("Điều 41", "Khoản 3"), labour("Điều 46")], notes

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        option, unit = OPTIONS[inputs["pay_basis"]], result["notice_unit"]
        d = {**shown(inputs), "total": money(result["total"]), "month": money(result["month_wage"]),
             "notice_pay": money(result["notice_pay"]), "required": number(result["notice_required"]),
             "given": number(inputs["notice_given_days"]), "missing": number(result["notice_missing"]), "months": "02"}
        missing = Decimal(result["notice_missing"])
        counts = {"calendar_days": d["missing"],
                  "workdays": d["missing"] if unit == "workdays" else number(inputs.get("notice_workdays") or "0"),
                  "shifts": number(inputs.get("notice_shifts") or "0")}
        notice_line = (f"- Tiền lương những ngày không báo trước: {d['notice_pay']} đồng ({option.explain(d, counts)})."
                       if missing else "- Tiền lương những ngày không báo trước: 0 đồng (đã báo trước đủ).")
        timing = (f"Thời hạn báo trước tối thiểu {d['required']} {UNIT_TEXT[unit]}; đã báo trước {d['given']} ngày; "
                  f"còn thiếu {d['missing']} {UNIT_TEXT[unit]}.")
        if inputs["side"] == "worker":
            d["half"] = money(result["half_month"])
            return [f"Khoản tối thiểu người lao động phải bồi thường cho người sử dụng lao động (Khoản 2 Điều 40 Bộ luật "
                    f"Lao động): {d['total']} đồng, gồm:",
                    f"- Nửa tháng tiền lương theo hợp đồng: {d['half']} đồng ({d['month']} đồng ÷ 2);", notice_line, timing], d
        d.update({"off_pay": money(result["off_pay"]), "two": money(result["two_months"])})
        off_counts = {u: number(inputs.get(p) or "0") for u, p in OFF_PARAM.items()}
        return [f"Khoản tối thiểu người sử dụng lao động phải trả cho người lao động (Khoản 1 Điều 41 Bộ luật Lao động): "
                f"{d['total']} đồng, gồm:",
                f"- Tiền lương những ngày không được làm việc: {d['off_pay']} đồng ({option.explain(d, off_counts)});",
                f"- Ít nhất {d['months']} tháng tiền lương theo hợp đồng: {d['two']} đồng ({d['month']} đồng × 2);",
                notice_line, timing], d
