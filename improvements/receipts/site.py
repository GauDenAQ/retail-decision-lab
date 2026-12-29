"""Pack the four public site files into one local HTML with no library imports."""
from pathlib import Path
import argparse
import json
import re

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT.parents[1]/"docs"/"settlement"


def build():
    def read(filename):
        return (PUBLIC/filename).read_text(encoding="utf-8")
    facts = (ROOT/"evidence"/"summary.json").read_text(encoding="utf-8")
    data = read("study.js")
    if data != "const STUDY = "+facts.strip()+";\n":
        raise ValueError("stale website evidence")
    page = read("index.html")
    numbers = json.loads(facts)
    if numbers["notice"] not in page:
        raise ValueError("missing scope")
    if any(row["late"] for m in numbers["results"].values()
           for s in m.values() for row in s["rates"].values()):
        raise ValueError("late-case disclosure needs updating")
    page = page.replace('<link rel="stylesheet" href="style.css">', "<style>\n"+read("style.css")+"</style>")
    page = page.replace('<script defer src="study.js"></script>\n<script defer src="lab.js"></script>', "")
    page = page.replace("</body>", "<script>\n"+data+read("lab.js")+"</script>\n</body>")
    if re.search(r'<(?:script|link|img)\b[^>]*(?:src|href)=', page) or page.count("<script>") != 1:
        raise ValueError("unresolved resource")
    return page.replace("../research/index.html", "https://gaudenaq.github.io/retail-decision-lab/research/").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    p = parser.parse_args().out
    content = build()
    if p:
        p.parent.mkdir(exist_ok=True, parents=True)
        with p.open("xb") as f:
            f.write(content)
    print("OK", len(content))
