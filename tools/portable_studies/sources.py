"""Closed asset lists and LF-normalized hashes. Source data is never executed."""
from hashlib import sha256
import json

from tools.offline.build import DOCS, NOTICE, need
from tools.portable_course.source import lf
from tools.portable_desk import manifest

BASE = ("reserve", "refill", "shift", "appointments", "roster")
TRIAL_PIN = "8a2a44ee62a0d399eb1810c160c2bcbf177c6eae4d8c0463205d72a96a41996e"
SCRIPTS = {
    "reserve": ("data.js", "model.js", "app.js"),
    "refill": ("data/catalog.js", "model.js", "app.js"),
    "shift": ("cases.js", "model.js", "app.js"),
    "appointments": ("signals.js", "model.js", "outcomes.js", "app.js"),
    "roster": (),
    "scale": ("cases.js", "model.js", "app.js"),
}
PERIODS = tuple(f"data/p{i:02}.js" for i in range(1, 33))
# Hash of a sorted inventory of path and SHA-256 values per module, after LF conversion.
PIN = {
    "reserve": "13ee7d2e5fc336d9ddd2b4d8f00a11a11e9e51ceff0cbee698217d29ab408f4f",
    "refill": "f6692df16d08271f3bc1d8b7459b8495eb9ff6f135ae8ae849f59cfe14d28517",
    "shift": "a7321ea5c83f98e062fb6f4f32555105fd173695944a3a804b6620590b5e9eec",
    "appointments": "c5f9a58791b5edbe223a922cc8f94459ac5ab4aa9cb343bec01748b956704955",
    "roster": "5607f1d8f2b04a16e206b128955c49dce6c8ad57123f3ec86d375c53ade6137f",
    "scale": "42e5a0a93ddf8de60bcd7d281c983a253f861f44d5a4d3ce9f4fc5aa5106ac8a",
}


def modules(with_scale):
    return (*BASE, "scale") if with_scale else BASE


def names(key):
    result = ["index.html"]
    if key != "roster":
        result.extend(("app.css", *SCRIPTS[key]))
    if key == "refill":
        result.extend(PERIODS)
    return result


def read(key):
    # Deliberately no path override, fallback URL or external source tree.
    folder = DOCS / key
    need(folder.is_dir(), f"Thiếu docs/{key}/ trong kho hiện tại")
    return {p: lf(folder / p) for p in names(key)}


def extract(value, prefix, suffix=";\n"):
    text = value[value.index(prefix) + len(prefix):]
    need(text.endswith(suffix), "Sai khai báo dữ liệu")
    raw = text[:-len(suffix)]
    need("<" not in raw, "Dữ liệu có ký tự đánh dấu HTML")
    return json.loads(raw), raw


def cover(sample):
    """Replay day by day to check the two denominators used on the front page."""
    bank = sample["scenes"]["reversal"]
    key = "p180-w75-c1-s1"
    item = bank["methods"][key]
    visits = sample["schedules"][item["schedule"]]
    targets = {(i, day): goal for i, day, goal in visits}
    need(len(targets) == len(visits) == 604, "Sai lịch của kỳ mở đầu")
    demand = served = short = 0
    for i, days in enumerate(bank["demand"]):
        stock = sample["initial"][i]
        lost = 0
        for day, required in enumerate(days):
            available = max(stock, targets.get((i, day), 0))
            lost += max(0, required - available)
            stock = max(0, available - required)
        wanted = sum(days)
        demand += wanted
        served += wanted - lost
        short += int(10 * lost > wanted)
        if i == 65:
            need((wanted, lost) == (77, 20), "Sai số liệu máy 65")
    need((demand, served, short) == (11683, 11453, 5), "Sai số liệu toàn mạng kỳ 1")
    score = item["score"]
    need((score["served_bundles"], score["demand_bundles"], score["below90"])
         == (served, demand, short), "Lịch kỳ 1 không khớp sổ")


def periods(src):
    catalog, _ = extract(src["data/catalog.js"], "window.AtmCatalog = ")
    need(catalog["notice"] == NOTICE and catalog["periods"] == 32 and catalog["machines"] == 180
         and catalog["days"] == 14 and catalog["visits"] == 604 and len(catalog["methods"]) == 23
         and catalog["scenes"] == ["base", "reversal", "shift"]
         and catalog["primary"] == "p180-w75-c1-s1"
         and catalog["files"] == [p[5:] for p in PERIODS], "Sai danh mục P13")
    for position, name in enumerate(PERIODS, 1):
        item, raw = extract(src[name], "window.AtmLoad(", ");\n")
        need(item["notice"] == NOTICE and item["position"] == position
             and item["version"] == catalog["version"] and item["hash"] == catalog["hash"]
             and set(item["scenes"]) == set(catalog["scenes"]), "Sai nhận dạng kỳ P13")
        for scene in item["scenes"].values():
            need(len(scene["demand"]) == 180 and all(len(day) == 14 for day in scene["demand"])
                 and set(scene["methods"]) == set(catalog["methods"]), "Thiếu dữ liệu P13")
        if position == 1:
            cover(item)
        yield raw


def checked(key, raw):
    need(set(raw) == set(names(key)), f"Sai tập nguồn {key}")
    identity = sha256(manifest(raw)).hexdigest()
    approved = (PIN[key], TRIAL_PIN) if key == "appointments" else (PIN[key],)
    need(identity in approved, f"Nguồn đã thay đổi tại docs/{key}/")
    src = {k: v.decode("utf8") for k, v in raw.items()}
    if key == "reserve":
        data, _ = extract(src["data.js"], "const RESERVE_DATA = ")
        need(data["notice"] == NOTICE and data["dry"]["n"] == 10 and data["approved"]["n"] == 1000
             and data["approved"]["mode"] == "trial", "Sai tập P04")
    if key == "shift":
        data, _ = extract(src["cases.js"], "window.ShiftCases=")
        need(len(data) == 12 and all(len(json.loads(case)["decisions"]) == 4
                                     for case in data.values()), "Thiếu lịch P07")
    if key == "appointments":
        need(('<details id="trial">' in src["index.html"]) == (identity == TRIAL_PIN),
             "Sai ghi chú đợt đăng ký riêng P07")
        inputs, _ = extract(src["signals.js"], "globalThis.AppointmentSignals = ")
        results, _ = extract(src["outcomes.js"], "globalThis.AppointmentOutcomes = ")
        seeds = {str(i) for i in range(19701, 19731)}
        need(inputs["notice"] == results["notice"] == NOTICE
             and set(inputs["menus"]) == set(results["results"]) == seeds
             and all(len(inputs["menus"][s]) == 3 and len(results["results"][s]) == 4
                     for s in seeds), "Sai mẫu hẹn P07")
    if key == "roster":
        rows = json.loads(src["index.html"].split("const data=", 1)[1].split(";\n", 1)[0])["rows"]
        need(len(rows) == 5 and all(len(group) == 20 for group in rows), "Sai mẫu ngày P09")
    if key == "scale":
        data, _ = extract(src["cases.js"], "const SCALE_DATA = ")
        need(data["notice"] == NOTICE
             and [(g["n"], len(g["rows"])) for g in data["reviewed"]["groups"]]
             == [(100_000, 30), (1_000_000, 3), (10_000_000, 1)], "Sai quy mô P01")
    return src
