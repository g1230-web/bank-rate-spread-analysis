"""선택적 원자료 대조: original_xlsx/와 data/ 금리값 비교."""
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
from decimal import Decimal
import pandas as pd
records = []
for f in sorted(Path("original_xlsx").glob("*.xlsx")):
    raw = pd.read_csv(Path("data") / f.name.replace("(1).xlsx", ".csv"))
    n = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(f) as z:
        t = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        ss = ET.fromstring(z.read("xl/sharedStrings.xml"))
        strings = ["".join(x.itertext()) for x in ss.findall("x:si", n)]
        rows = t.findall(".//x:row", n)
        months = [strings[int(c.findtext("x:v", namespaces=n))] for c in rows[0][5:]]
        assert months == list(raw.columns[5:])
        for i, row in enumerate(rows[1:]):
            values = [Decimal(c.findtext("x:v", namespaces=n)) for c in row[5:]]
            csvvals = [Decimal(str(x)) for x in raw.iloc[i, 5:]]
            matches = sum(a == b for a, b in zip(values, csvvals))
            assert len(values) == len(csvvals) == 132 and matches == 132
            records.append([f.name, raw.iloc[i]["계정항목"].strip(), 132, matches])
out = pd.DataFrame(records, columns=["원본 XLSX", "계정항목", "관측값", "CSV 일치"])
Path("results").mkdir(exist_ok=True)
out.to_csv("results/source_check.csv", index=False, encoding="utf-8-sig")
print(out.to_string(index=False))
print("전체 일치:", out["CSV 일치"].sum())
