"""Read selected public Word tables, slide text and scope notes directly from Open XML."""

import re
from xml.etree import ElementTree
from zipfile import ZipFile

from . import NOTICE, ROOT, read, require
from .cohorts import FIVE, SCENES, SIX

REPORTS = {
    "scale": ("Retail_Decision_Lab.docx", "Retail_Decision_Lab.pptx", 17),
    "studio": ("studio/Decision_Studio.docx", "studio/Decision_Studio.pptx", 15),
    "adaptive": (
        "adaptive/word/Adaptive_Review.docx",
        "adaptive/slides/Adaptive_Brief.pptx",
        15,
    ),
    "dispatch": (
        "dispatch/word/Dispatch_Review.docx",
        "dispatch/slides/Dispatch_Brief.pptx",
        16,
    ),
}


def pieces(doc):
    root = ElementTree.fromstring(doc)
    for p in root.iter():
        if p.tag.endswith("}p"):
            value = "".join(
                node.text or "" for node in p.iter() if node.tag.endswith("}t")
            )
            if value.strip():
                yield " ".join(value.split())


def extract(tag):
    report, deck, n = REPORTS[tag]
    with ZipFile(ROOT / "reports" / report) as doc:
        contents = "|".join(pieces(doc.read("word/document.xml")))
        header = "|".join(pieces(doc.read("word/header1.xml")))
        require(NOTICE in header, report + " header")
    with ZipFile(ROOT / "reports" / deck) as ppt:
        slides = {}
        notes = []
        for k in ppt.namelist():
            m = re.fullmatch(r"ppt/slides/slide([0-9]+)\.xml", k)
            if m:
                parts = list(pieces(ppt.read(k)))
                require(NOTICE in parts, deck + " notice " + k)
                require(int(m[1]) not in slides, deck + " duplicate slide")
                slides[int(m[1])] = "|".join(parts)
            if re.fullmatch(r"ppt/notesSlides/notesSlide[0-9]+\.xml", k):
                notes.extend(pieces(ppt.read(k)))
    require(set(slides) == set(range(1, n + 1)), deck + " shape")
    return contents, slides, "|".join(notes)


def vn(number, digits=0, sign=False):
    value = format(number, ("+" if sign else "") + f",.{digits}f")
    return value.translate(str.maketrans({".": ",", ",": ".", "-": "−"}))


def required(text, *phrases):
    for phrase in phrases:
        require(phrase in text, "missing report text: " + phrase)


def check_scale(book, slides, notes, data):
    for key in ("million", "ten-million"):
        row = data[key]
        n, blocks = vn(row["n"]), vn(row["blocks"])
        t, p = row["seconds_recorded"], row["peak_mib_recorded"]
        required(book, f"|{n}|{blocks}|{vn(t, 4)}|{vn(p, 2)}|")
        required(slides[12], f"|{n}|{vn(row['edges'])}|{vn(t, 1)}|{vn(p, 1)}|0|")
    required(
        book, "Chỉ kiểm tra lại ba khối mỗi lượt", "Chưa chứng minh tối ưu toàn cục"
    )
    required(
        slides[12],
        vn(data["ten-million"]["positive"]),
        vn(data["small_split_loss_pct"], 2) + "%",
        "chưa bảo đảm tối ưu toàn cục",
    )


def wins(row, sep):
    return sep.join(str(row[k]) for k in ("wins", "ties", "losses"))


def check_studio(book, slides, notes, data):
    scope = "|".join((book, *slides.values(), notes))
    for phrase in ("600 bộ dữ liệu", "Mỗi bộ dữ liệu được chấm hai lần"):
        require(
            phrase.casefold() not in scope.casefold(),
            "Studio: seed and input are distinct",
        )
    cases = vn(data["cases"])
    n = f"{data['seeds']} hạt"
    required(book, cases, n, str(data["discarded_coordination"]) + " lượt")
    required(slides[3], cases, n, "một cặp tình huống")
    studies = data["studies"]
    for study, name in zip(
        SIX, ("P04", "P08", "P09", "P10", "P13", "P01 + P07"), strict=True
    ):
        base = studies[study]["base"]
        shift = studies[study]["shift"]
        d = 3 if study in ("portfolio", "coordination") else 2
        effect = vn(base["mean"], d, True)
        lo, hi = (vn(v, d) for v in base["ci95"])
        p = studies["holm_p"][study]
        pword = "< 0,001" if p < 0.001 else vn(p, 5 if study == "capital" else 3)
        pslide = "< 0,001" if p < 0.001 else vn(p, 4)
        row = f"|{effect}|[{lo} – {hi}]|{pword}|{wins(base, ' / ')}|"
        require(
            re.search(re.escape("|" + name) + r"[^|]*" + re.escape(row), book),
            "Studio Word " + name,
        )
        row1 = f"|{effect}|{lo} đến {hi}|{pslide}|"
        row2 = (
            "|"
            + "|".join(
                vn(v, d, True)
                for v in (base["vs_baseline"], shift["vs_baseline"], shift["mean"])
            )
            + "|"
        )
        for j, part in ((4, row1), (5, row2)):
            require(
                re.search(
                    re.escape("|" + name) + r"[^|]*\|[^|]*" + re.escape(part), slides[j]
                ),
                f"Studio slide {j} {name}",
            )
    queue = studies["queueing"]["shift"]
    for name in ("candidate", "adaptive_edf", "reference"):
        count = vn(queue["on_time_aggregate"][name], 2)
        required(book, "|" + count + "|")
        required(slides[8], "|" + count + "|")
    required(
        slides[8],
        vn(-queue["vs_edf_aggregate"], 2),
        vn(-queue["long_wait_delta_aggregate"], 2),
    )
    required(
        book,
        vn(-studies["portfolio"]["base"]["profit_delta_aggregate"], 3),
        vn(-studies["portfolio"]["base"]["cvar_delta_aggregate"], 3),
    )


def check_adaptive(book, slides, notes, data):
    required(
        book,
        vn(data["cases"]) + " lượt",
        str(data["seeds"]) + " cụm",
        vn(data["scores_in_csv"]) + " điểm",
    )
    required(slides[3], vn(data["cases"]) + " lượt", str(data["seeds"]) + " hạt")
    required(slides[14], vn(data["scores_in_csv"]) + " điểm")
    for text in (book, slides[6]):
        required(
            text,
            str(data["old_deposits"]["discarded"]) + " lượt",
            vn(data["old_deposits"]["feasible_improvement_k"], 2),
        )
    for study, name in zip(FIVE, ("P02", "P03", "P04", "P09", "P13"), strict=True):
        block = data["studies"][study]
        primary = block["primary"]
        lo, hi = primary["ci95"]
        fields = f"|{vn(primary['mean'], 2, True)}|{vn(lo, 2)} đến {vn(hi, 2)}|"
        pattern = re.escape("|" + name) + r"[^|]*"
        require(
            re.search(pattern + re.escape(fields + wins(primary, "/") + "|"), book),
            "Adaptive Word " + name,
        )
        p = data["studies"]["holm_p"][study]
        adjusted = "< 0,0001" if p < 0.0001 else vn(p, 4)
        require(
            re.search(
                pattern + r"\|[^|]*" + re.escape(fields + adjusted + "|"), slides[3]
            ),
            "Adaptive slide " + name,
        )
        row = [vn(block[k]["mean"], 2, True) for k in SCENES]
        required(
            book, "|".join(["", name, *row, vn(block["worst"]["mean"], 2, True), ""])
        )
    worst = data["studies"]["reserves"]["worst"]
    required(slides[2], vn(-worst["mean"], 2), f"thua cả {worst['losses']} lần")


def check_dispatch(book, slides, notes, data, example):
    scope = "|".join((book, *slides.values(), notes)).casefold()
    for phrase in ("rút đồng ý", "rút quyền", "khách rút", "44 người khác rút"):
        require(phrase not in scope, "Dispatch: blocked is not newly withdrawn")
    for text in (book, slides[2]):
        required(
            text,
            f"{example['blocked']} mã bị chặn",
            "52 khách",
            "8 khách chưa đồng ý",
            str(example["prior"]) + " việc",
            str(example["removed"]) + " ",
        )
    required(
        book, "44 mã không có lịch cũ", "36 khách", vn(data["scores_in_csv"]) + " dòng"
    )
    required(slides[10], "Tỷ lệ chặn", "|Kết hợp|80%|1|6%|")
    required(slides[4], vn(example["forecast_delta_vnd"], 0, True) + " đ")
    required(slides[5], vn(example["realized_delta_vnd"], 0, True))
    x = read("docs/desk/examples/3701-combined.json")
    for row in x["plans"].values():
        required(
            book,
            "|"
            + "|".join(
                vn(row[k]) for k in ("contacts", "reserve", "gain", "friction", "score")
            )
            + "|",
        )
    for k in ("reserve", "gain", "friction", "score"):
        required(
            slides[4],
            "|"
            + "|".join(vn(x["plans"][name][k]) for name in ("candidate", "rebuild"))
            + "|",
        )
    primary = data["primary"]
    for text in (book, slides[13]):
        required(
            text,
            vn(data["initial_loss"], 2),
            vn(primary["mean"], 2, True),
            vn(data["double"], 2, True),
            vn(data["break_even_pct"], 2) + "%",
        )
    for text in (book, slides[11]):
        required(
            text,
            vn(primary["mean"], 2),
            vn(data["p10"], 2),
            " đến ".join(vn(x, 2, True) for x in primary["ci95"]),
            f"thắng {primary['wins']} và thua {primary['losses']}",
        )
    required(book, f"{data['reversals']}/{data['cases']}", vn(data["p"], 7))
    required(
        slides[12], f"{data['reversals']} lần đảo chiều trong {data['cases']} lượt"
    )
    for scene, title in zip(
        ("absence", "withdrawals", "contraction", "combined"),
        ("Vắng người", "Chặn liên hệ", "Quỹ còn 75%", "Kết hợp"),
        strict=True,
    ):
        row = data["scenarios"][scene]
        head = f"|{title}|{vn(row['forecast'], 2, True)}|{vn(row['delta'], 2, True)}|"
        required(slides[12], head)
        required(book, head + vn(row["p10"], 2) + f"|{row['reversals']}|")


def office(scale, studio, adaptive, dispatch, desk):
    check_scale(*extract("scale"), scale)
    check_studio(*extract("studio"), studio)
    check_adaptive(*extract("adaptive"), adaptive)
    check_dispatch(*extract("dispatch"), dispatch, desk)
    return dict(
        word=len(REPORTS),
        powerpoint=len(REPORTS),
        notices_in_slides=sum(r[2] for r in REPORTS.values()),
    )
