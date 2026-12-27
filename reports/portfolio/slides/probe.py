"""Run in-memory corruption checks against a complete, already verified local release."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from verify import HERE, NOTICE, check, output, require


def patch(packed, parts, before, after):
    name = parts[0]
    result = BytesIO()
    with ZipFile(BytesIO(packed)) as source, ZipFile(result, "w") as target:
        require(name in source.namelist(), name)
        for key in source.namelist():
            data = source.read(key)
            if key == name:
                if len(parts) > 1:
                    data = patch(data, parts[1:], before, after)
                else:
                    require(before in data, key)
                    data = data.replace(before, after, 1)
            target.writestr(key, data)
    return result.getvalue()


def challenge(folder):
    body = (folder / "Portfolio_Brief.pptx").read_bytes()
    saved = json.loads((folder / "manifest.json").read_bytes())
    evidence = output()
    check(body, saved, evidence)

    def rejected(blob, receipt, why):
        try:
            check(blob, receipt, evidence)
        except ValueError as e:
            require(str(e).startswith(why), str(e))
            return
        raise AssertionError("Chưa chặn " + why)

    changed = deepcopy(saved)
    changed["evidence"]["appointments"]["chart"][0] += 1
    rejected(body, changed, "Nguồn")
    rejected(body + b"abc", saved, "SHA-256")
    samples = [
        (["ppt/slides/charts/chart1.xml"], b">218<", b">219<", "Biểu đồ"),
        (["ppt/slides/charts/embeddings/package.xlsx", "xl/worksheets/sheet1.xml"],
         b">218<", b">219<", "Dữ liệu hoặc nguồn Excel"),
        (["ppt/notesSlides/notesSlide8.xml"], b"over_prefix_blocks", b"bogus", "Ghi chú"),
        (["ppt/slideMasters/slideMaster3.xml"], b"VietinBank", b"Bank", "Trang 2"),
        (["ppt/slides/slide7.xml"], b"+905.026", b"+905.027", "Bảng trang 7"),
    ]
    for path, old, new, issue in samples:
        changed = patch(body, path, old, new)
        # Update the integrity hash deliberately so the semantic checks also have to fail.
        replacement = dict(saved, deck_sha256=sha256(changed).hexdigest())
        rejected(changed, replacement, issue)
        if issue == "Bảng trang 7":
            altered = deepcopy(replacement)
            altered["pages"][6]["tables"][0][1][3] = new.decode()
            rejected(changed, altered, "Số tính lại trang 7")
    print(NOTICE)
    print("Đã từ chối 8 thay đổi trên bản sao trong bộ nhớ.")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("probe.py [folder]")
    challenge(Path(sys.argv[1]) if sys.argv[1:] else HERE)
