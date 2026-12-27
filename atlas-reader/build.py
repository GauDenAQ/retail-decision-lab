"""Build a self-contained Vietnamese decision research directory."""
import argparse
import base64
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'atlas'))
import team

ORIGIN = "https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas"


def page():
    source = (ROOT / "reader.html.in").read_text("utf8")
    code = (ROOT / "reader.js").read_text("utf8").rstrip().replace("@BASE@", ORIGIN)
    digest = base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
    records = []
    tasks = team.catalog()
    team.check_c24(tasks)
    for entry in tasks.values():
        card = team.card(entry)
        card = card.replace("](invoices/README.md)", "](" + ORIGIN + "/invoices/README.md)")
        card += "\n[Đọc hồ sơ trong kho](" + ORIGIN + "/" + entry['source'].replace('#L','?plain=1#L') + ")\n"
        records.append(dict(**entry, card=card))
    raw = json.dumps(records, ensure_ascii=False, separators=(',', ':')).replace("<", "\\u003c")
    return (source.replace("@BASE@", ORIGIN).replace("@HASH@", digest)
            .replace("@JS@", code).replace("@RECORDS@", raw).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    html = ROOT / "Banking_Atlas.html"
    result = page()
    if args.check:
        if html.read_bytes() != result:
            sys.exit("HTML differs")
    else:
        html.write_bytes(result)
    print(html.name, len(result), hashlib.sha256(result).hexdigest())
