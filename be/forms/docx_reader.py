"""Read immutable DOCX bytes as ordered paragraphs/tables; never rewrite source files."""
from __future__ import annotations

import hashlib
import re
from io import BytesIO
from zipfile import ZipFile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _text(element: ET.Element) -> str:
    values = {W + "tab": "\t", W + "br": "\n", W + "cr": "\n"}
    return "".join(n.text or "" if n.tag == W + "t" else values.get(n.tag, "") for n in element.iter())


def _paragraph(node: ET.Element) -> dict:
    align = node.find(f"{W}pPr/{W}jc")
    text = _text(node)
    return {"type": "paragraph", "text": text,
            "align": align.get(W + "val", "left") if align is not None else "left",
            "heading": bool(re.match(r"^(Điều\s+\d+\.|[IVX]+\.\s)", text.strip()))}


def _table(node: ET.Element, warnings: set[str]) -> dict:
    rows, active = [], {}
    for row in node.findall(W + "tr"):
        cells, column = [], 0
        before = row.find(f"{W}trPr/{W}gridBefore")
        if before is not None:
            column = int(before.get(W + "val", "0"))
            if column:
                cells.append({"colspan": column, "rowspan": 1, "blocks": [], "text": ""})
        continuing = {}
        for cell in row.findall(W + "tc"):
            span = cell.find(f"{W}tcPr/{W}gridSpan")
            width = int(span.get(W + "val", "1")) if span is not None else 1
            merge = cell.find(f"{W}tcPr/{W}vMerge")
            if merge is not None and merge.get(W + "val") != "restart" and column in active:
                target = active[column]
                target["rowspan"] += 1
                continuing[column] = target
                extra = _blocks(cell, warnings)
                if plain_text(extra).strip():
                    warnings.add("Ô gộp dọc có nội dung riêng; xem DOCX để đối chiếu bố cục.")
                    target["blocks"] += extra
                    target["text"] = plain_text(target["blocks"])
            else:
                blocks = _blocks(cell, warnings)
                result = {"colspan": width, "rowspan": 1, "blocks": blocks, "text": plain_text(blocks)}
                cells.append(result)
                if merge is not None:
                    continuing[column] = result
            column += width
        rows.append(cells)
        active = continuing
    return {"type": "table", "rows": rows}


def _blocks(parent: ET.Element, warnings: set[str]) -> list[dict]:
    blocks = []
    for child in parent:
        if child.tag == W + "p":
            blocks.append(_paragraph(child))
        elif child.tag == W + "tbl":
            blocks.append(_table(child, warnings))
        elif child.tag == W + "sdt":
            content = child.find(W + "sdtContent")
            if content is not None:
                blocks += _blocks(content, warnings)
        elif child.tag not in {W + "sectPr", W + "tcPr"}:
            if any(n.tag == W + "t" for n in child.iter()):
                warnings.add("Có thành phần đặc biệt; mở DOCX gốc để kiểm tra trình bày.")
                blocks += _blocks(child, warnings)
    return blocks


def plain_text(blocks: list[dict]) -> str:
    lines = []
    for block in blocks:
        if block["type"] == "paragraph":
            lines.append(block["text"])
        else:
            lines.extend("\t".join(cell["text"] for cell in row) for row in block["rows"])
    return "\n".join(lines)


def read_docx(data: bytes) -> dict:
    warnings: set[str] = set()
    with ZipFile(BytesIO(data)) as archive:
        tree = ET.fromstring(archive.read("word/document.xml"))
        body = tree.find(W + "body")
        if body is None:
            raise ValueError("DOCX không có phần nội dung.")
        blocks = _blocks(body, warnings)
        for name in sorted(archive.namelist()):
            if re.fullmatch(r"word/(header|footer)\d+\.xml", name):
                part = _blocks(ET.fromstring(archive.read(name)), warnings)
                if plain_text(part).strip():
                    warnings.add("Đầu/chân trang được đặt sau nội dung; phân trang xem trong DOCX.")
                    blocks += part
        for tag in ("drawing", "pict", "object", "txbxContent", "footnoteReference", "endnoteReference"):
            if any(n.tag.rsplit("}", 1)[-1] == tag for n in tree.iter()):
                warnings.add("Có hình, hộp chữ hoặc chú thích đặc biệt; xem DOCX để có bản trình bày gốc.")
        if tree.find(f".//{W}numPr") is not None:
            warnings.add("Danh sách đánh số tự động có thể khác Word; đối chiếu DOCX gốc.")
        if tree.find(f".//{W}del") is not None or tree.find(f".//{W}ins") is not None:
            warnings.add("Có theo dõi chỉnh sửa; cần kiểm tra bản Word gốc.")
    text = plain_text(blocks)
    if not text.strip():
        raise ValueError("DOCX không có nội dung văn bản đọc được.")
    return {"blocks": blocks, "plain_text": text, "warnings": sorted(warnings),
            "fidelity": "limited" if warnings else "structured_text",
            "sha256": hashlib.sha256(data).hexdigest()}
