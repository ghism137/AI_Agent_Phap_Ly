"""Legal bases a tool adds to its answer (beyond the rule's own), in the shape rules/ return."""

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
