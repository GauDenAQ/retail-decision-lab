"""Cross-check values in the two Office documents, including spoken qualifications."""

from decimal import Decimal
import re
import unicodedata

from .measure import MEASURED, MODES, ROOT, VERSIONS, require


def money(x):
    return f"{x:,}".replace(",", ".")


def seconds(x):
    return f"{x:.3f}".replace(".", ",")


def clean(x):
    return "".join(unicodedata.normalize("NFC", str(x)).casefold().split()).replace("−", "-")


def must(label, body, *items):
    all_text = clean(body)
    for s in items:
        require(clean(s) in all_text, f"{label} · thiếu hoặc sai {s}")


def check_table(tables, anchor, titles, expected):
    matching = [tbl for tbl in tables if clean(anchor) == clean(tbl[0][0])]
    require(len(matching) == 1, "Không xác định được bảng " + anchor)
    headings, *actual = matching[0]
    require(len(headings) == len(titles)+1, "Số cột " + anchor)
    for title, header in zip(titles, headings[1:]):
        if title is not None:
            must(anchor, header, title)
    require(len(expected) == len(actual), "Số dòng " + anchor)
    got = {clean(row[0]): row[1:] for row in actual}
    for key, *values in expected:
        row = got.get(clean(key), [])
        require(len(row) == len(values), f"Dòng {anchor} · {key}")
        for label, value, present in zip(headings[1:], values, row):
            if value is not None:
                require(clean(present) == clean(value), f"Bảng {anchor} · {key} · {label} ≠ {value}")


def check_tables(word, slides, groups, t, examples):
    c, x, o = (examples[k] for k in ("combined", "exchange", "open"))
    labels = ("Đổi một lấy hai", "Ca trực thiếu người", "Khi cận còn mở")
    check_table(word, "Mẫu thực hành", ("Mã mẫu", "Điểm", "Cận trên", "Mã thoát"),
                [(title, k, money(d["score"]), money(d["upper"]), d["code"])
                 for title, k, d in zip(labels, ("exchange", "combined", "open"), (x, c, o))])
    counts, fee = c["v0"]["changes"], c["v0"]["penalty"]
    check_table(word, "Nhóm khách", ("Lịch cũ", "Lịch mới", "Phí (đồng)"),
                [("Giữ cả đề xuất và người", counts["kept"], counts["kept"], 0),
                 ("Đổi đề xuất", counts["changed"], counts["changed"], fee),
                 ("Bị chặn trong lịch cũ", counts["withdrawn"], 0, 0),
                 ("Bổ sung vào lịch", 0, counts["added"], 0),
                 ("Tổng", c["context"]["prior_contacts"], c["v0"]["contacts"], fee)])
    names = ("Tin A, điểm cao nhất", "Tin B, tốt nhất ở mức 51 triệu",
             "Tin C, ít giữ chỗ nhất", "Cuộc gọi riêng")
    check_table(word, "Phương án", ("Giữ chỗ (đồng)", "Điểm (đồng)"),
                [(n, money(a), money(b)) for n, (a, b) in zip(names, x["offers"])])
    amounts = [x["context"]["budget"], x["budget99"], x["context"]["budget"]]
    choices = ("Giữ nguyên", "Quỹ còn 99%", "Lượt còn 99%")
    configurations = zip(choices, amounts, ("1/999", "1/999", "0/989"), ("B, C và gọi", "A và gọi", "B và C"),
                         x["scores"], strict=True)
    check_table(word, "Điều chỉnh", ("Quỹ (đồng)", "Lượt gọi/tin", "Lịch tốt nhất", "Điểm (đồng)"),
                [(k, money(a), limit, plan, money(point)) for k, a, limit, plan, point in configurations])
    check_table(slides, "Giới hạn thay đổi", ("Quỹ (triệu đồng)", "Lịch tối ưu", "Điểm (đồng)"),
                [(k, str(Decimal(a)/10**6).replace(".", ","), plan, money(point))
                 for k, a, plan, point in zip((*choices[:2], "Lượt mỗi kênh còn 99%"), amounts,
                                              ("Hai tin và một cuộc gọi", "Một tin và một cuộc gọi",
                                               "Hai tin, không gọi"), x["scores"])])
    resolution = [(f"{sec} giây", money(r["score"]), money(r["upper"]), r["upper"]-r["score"], r["code"])
                  for sec, r in ((0, o), (5, o["closed"]))]
    check_table(word, "Tìm thêm", ("Điểm", "Cận chung", "Còn cách cận", "Mã thoát"), resolution)
    check_table(slides, "Hạn tìm thêm", ("Điểm (đồng)", "Cận trên (đồng)", "Còn cách (đồng)", "Mã thoát"),
                resolution)
    panels = ("campaign", "constructed")
    check_table(word, "Nhóm đề", VERSIONS,
                [(title, seconds(d["v0"]), "Không đo riêng", seconds(d["v2"]), seconds(d["v3"]))
                 for title, d in zip(("Chiến dịch", "Dựng tay"), [groups[p]["seconds"] for p in panels])])
    check_table(slides, "Bộ lập lịch", ("Cách tìm lịch", "Đề chiến dịch", "Đề dựng tay"),
                [(v, None, *(f"{groups[p]['hits'][v]}/{groups[p]['n']}" for p in panels)) for v in VERSIONS])
    check_table(word, "Hạt và thời điểm", ("Điểm v3", "Cận v3", "Tối ưu", "Số khách đổi"),
                [(f"{r['seed']} " + ("đầu kỳ" if r["case"] == "initial" else "sau biến động"),
                  money(r["v3"]["score"]), money(r["v3"]["upper"]), money(r["best"]), r["changed"])
                 for r in groups["misses"]])
    modes = ("Chuẩn, tìm 30 giây", "Chỉ kiểm trước", "Kiểm trước, tìm 1 giây", "Kiểm trước, tìm 30 giây")
    check_table(word, "Cách kiểm", ("Khép cận", "Có lịch tốt hơn", "Tổng giây"),
                [(key, f"{t[m]['certified']}/{t['all']['n']}", t[m]["beaten"], seconds(t[m]["total_s"]))
                 for key, m in zip(modes, MODES)])
    check_table(slides, "Hồ sơ", ("Thao tác kiểm tra", "Kết quả cần giải thích"),
                [("combined", None, "Ba người rời lịch, phí hủy bằng 0"),
                 ("exchange", None, "Phải bỏ tin đầu mới ghép được hai tin"),
                 ("open", None, "Điểm giữ nguyên, cận khép lại")])


def check_prose(body, slides, notes, groups, times, examples, root=ROOT):
    c, x, o = (examples[k] for k in ("combined", "exchange", "open"))
    saving = times["all"]["saved_s"]
    special = times["open"]
    remaining = times["previously_closed"]
    require(special["saved_s"] > saving > 0 > remaining["saved_s"], "Dấu thời gian")
    require(groups["all_four"] == list(range(44, 54)), "Cùng tối ưu trên 10 đề dựng tay")
    require(groups["campaign"]["vs_v2"]["ties"] == 30 and
            groups["constructed"]["vs_v2"] == dict(wins=21, ties=12, losses=0), "Thắng và hòa")
    require(groups["partition"]["certificates"] == dict(portfolio=25, separation=22, open=16) and
            groups["partition"]["later_equal"] == 14, "Số chứng minh")
    must("Word · tuyên bố", body, "đồng dự báo ròng cho 30 ngày", "không phải 30 mẫu độc lập",
         "21 đề, hòa 12 đề", "V1 được khôi phục", "61 lịch đạt tối ưu", "47 có chứng minh",
         "63 lịch v3", "FEASIBLE", "25 lịch", "22 lịch", "16 lịch", "14 lịch", "chưa chắc là số ít nhất",
         "2.900 + 3.100 + 1.900 = 7.900", "9.800", "3.700", "601 tin nhắn", "602 mã")
    must("Word · thời gian", body, "240 lượt", "mili giây", "sau khi đo", "7501 và 7503",
         f"giảm {seconds(saving)} giây", f"tiết kiệm {seconds(special['saved_s'])} giây",
         f"tăng {seconds(-remaining['saved_s'])} giây", "8 trong 20", "v3 hòa điểm v2 và chậm hơn",
         *(seconds(g[field]) for g in (special, remaining) for field in ("ordinary_s", "screen30_s")))
    must("Word · học liệu", body, money(x["short"]), money(x["scores"][0]-x["scores"][1]),
         money(c["v0"]["reserve"]), money(c["v0"]["gross"]), money(c["v0"]["price_upper"]),
         "-9.000 đồng", "6 tin nhắn và 13 lượt", "dư 54 đồng", "13603", "1.320.000", "60 mã", "24 mã",
         money(o["v0"]["gross"]), money(o["v0"]["penalty"]), money(o["score"]+1),
         money(o["posthoc"]["work"]), money(o["posthoc"]["peak_states"]), "Mã 3 ban đầu", "thời hạn mềm")
    require(times["standard"]["faster"] == 8 and times["standard"]["n"] == 20, "Cỡ lớn")
    must("Slide 1", notes[1], "30 ngày", "giả lập")
    must("Slide 2", slides[2], "19 người", "133.179 đồng", "400 đồng", "80%")
    must("Ghi chú 2", notes[2], "80 mã khách", "133.579 đồng", "600", "200", "50 đồng")
    must("Ghi chú 3", notes[3], "7501", "7505", "10.000", "10 đề", "7601", "7605", "hậu kiểm",
         "21 đề", "12 đề", "30 đề chiến dịch", "63 dòng")
    must("Slide 4", slides[4], "30 đề chiến dịch", "một đồng", "v3 gọi v2")
    must("Ghi chú 4", notes[4], "7502", "7505", "23 và 29",
         *(seconds(groups["campaign"]["seconds"][v]) for v in MEASURED))
    first = groups["misses"][0]
    must("Slide 5", slides[5], money(first["v3"]["score"]), money(first["v3"]["upper"]),
         money(first["best"]), "6 đồng", "2 đồng")
    must("Ghi chú 5", notes[5], "47 lịch", "16 đề", "14 lịch", "7504", "ít mã nhất")
    must("Slide 6", slides[6], "7501", "7503", "56 lịch", "sau khi xem", "4 lịch (giây)",
         *(seconds(g[field]) for g in (remaining, times["all"]) for field in ("ordinary_s", "screen30_s")))
    must("Ghi chú 6", notes[6], "240", "không thể suy rộng", "39 trong 60", "21 lịch", "15 lịch",
         "56 hồ sơ", "50 lịch", "tám trong 20", f"tăng {seconds(-remaining['saved_s'])} giây")
    must("Slide 7", slides[7], money(x["scores"][0]), money(x["scores"][1]),
         money(x["scores"][0]-x["scores"][1]), "49 triệu")
    must("Ghi chú 7", notes[7], "13601", "998", "999", "4.975.000", "5.099.999")
    must("Ghi chú 8", notes[8], "13601", money(x["budget99"]), "0,99", "1.000")
    must("Slide 9", slides[9], "13603", "--seconds 0", "--seconds 5")
    must("Ghi chú 9", notes[9], "problem_sha256", "141 đồng", money(o["score"]+1), "hạn mềm", "mã 3")
    qa = (root / "scheduling_app/QA.md").read_text(encoding="utf-8")
    rows = [[v.strip() for v in line.strip("|").split("|")] for line in qa.splitlines()
            if re.search(r"\| 1360[13] \|", line)]
    require(len(rows) == 6, "Sáu phép đo toàn lệnh")
    for ex, n in ((c, "80"), (x, "1.000"), (o, "1.000"), (o["closed"], "1.000")):
        matched, = [r for r in rows if r[2:6] == [n, money(ex["score"]), str(ex["upper"]-ex["score"]),
                                                  str(ex["code"])]]
        must("Ghi chú 9 · cả lệnh", notes[9], matched[6]+" giây")
    must("Ghi chú 10", notes[10], "30 đề chiến dịch", "33", "mẫu xác nhận độc lập", "trên đề mới")
