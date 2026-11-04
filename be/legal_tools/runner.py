"""Turn facts extracted from the user's words into a rule call, a follow-up question, or a reasoned refusal.

The steps are LegalTool.run (legal_tools/base.py); parsing lives in legal_tools/parsing.py.
"""

from __future__ import annotations

from legal_tools.specs import active_tools


def run_tool(tool: str, raw_facts: dict, user_texts: list[str]) -> dict:
    """Outcome: tool_result (with tool_call), need_more_info (missing/invalid facts) or tool_declined."""
    return active_tools()[tool].run(raw_facts, user_texts)
