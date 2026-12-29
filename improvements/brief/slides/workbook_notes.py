"""Add source labels and column widths to existing embedded chart workbooks."""

from io import BytesIO
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ET.register_namespace("x", NS[1:-1])


def insert(sheet_row, address, text, first=False):
    cell = ET.Element(NS + "c", r=address, t="inlineStr")
    ET.SubElement(ET.SubElement(cell, NS + "is"), NS + "t").text = text
    sheet_row.insert(0 if first else len(sheet_row), cell)


def enrich(data, title, note, font):
    result = BytesIO()
    with ZipFile(BytesIO(data)) as source, ZipFile(result, "w", ZIP_DEFLATED) as target:
        for item in source.infolist():
            raw = source.read(item)
            if item.filename == "xl/worksheets/sheet1.xml":
                sheet = ET.fromstring(raw)
                body = sheet.find(NS + "sheetData")
                cols = ET.Element(NS + "cols")
                ET.SubElement(cols, NS + "col", min="1", max="4", width="27", customWidth="1")
                sheet.insert(list(sheet).index(body), cols)
                insert(body[0], "A1", title, first=True)
                if body[0].find(f"{NS}c[@r='D1']") is not None:
                    insert(body[0], "C1", title)
                    body[0][:] = sorted(body[0], key=lambda cell: cell.get("r"))
                line = int(body[-1].get("r")) + 2
                for caption in ["Source: " + note, "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"]:
                    row = ET.SubElement(body, NS + "row", r=str(line))
                    insert(row, "A" + str(line), caption)
                    line += 1
                raw = ET.tostring(sheet, encoding="utf-8", xml_declaration=True)
            if item.filename == "xl/styles.xml":
                style = ET.fromstring(raw)
                for face in style.iter(NS + "font"):
                    if face.find(NS + "name") is None:
                        ET.SubElement(face, NS + "name", val=font)
                        ET.SubElement(face, NS + "sz", val="11")
                raw = ET.tostring(style, encoding="utf-8", xml_declaration=True)
            target.writestr(item, raw)
    return result.getvalue()


def main():
    old, new, config = map(Path, sys.argv[1:])
    fields = json.loads(config.read_text(encoding="utf-8"))
    labels = ["Trạng thái so với R30", "Kịch bản (kỳ đạt / 32)"]
    with ZipFile(old) as source, ZipFile(new, "x", ZIP_DEFLATED) as target:
        chart_index = 0
        for item in source.infolist():
            data = source.read(item)
            if item.filename.endswith(".xlsx"):
                data = enrich(data, labels[chart_index], fields["source"][chart_index], fields["font"])
                chart_index += 1
            target.writestr(item, data)
        if chart_index != len(labels):
            raise ValueError("Unexpected number of embedded workbooks.")


if __name__ == "__main__":
    main()
