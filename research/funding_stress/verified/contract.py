"""Read immutable inputs once. Accept only the published development schema."""
from decimal import Decimal
from hashlib import sha256
import json
import math

from .. import NOTICE, SEEDS
from ..study import HERE, source
from ..dates import p, require

# Separate from the mutable summaries. Values are the prior review's LF fingerprints.
PINS = {
    "development.jsonl": "9de80511203a66959fabb98d1462040dbf26b126d961d7ae505129f3c789fdea",
    "development.csv": "e67bb191332f5f4c60b61a084acfc42dd0c11895d2d453951a8e66a61ad2058a",
    "summary.json": "3f675c5ba93db4caf3cbf198af4eecdc2a0d2bfbda17567ba44ca1e8defb6e6d",
    "menu/development.jsonl": "b827f881321966ad0d88778dd871e56c64aa3377ed059da88b048d54761156a3",
    "menu/summary.json": "d2cd63e9abc44264f4e59bc37cf69da540174c5368d5c92ec88f137377c69f51",
    "bridge/development.json": "74e9c55487e1eb28a7d1ab102df9b71e598f59d09c3b1c2b19429b7b3c6d8af4",
}
LIMIT = 131072


def decode(raw):
    def pairs(items):
        obj = dict(items)
        require(len(obj) == len(items), "Khóa JSON trùng")
        return obj

    def finite(token):
        value = float(token)
        require(math.isfinite(value) and Decimal(token) == Decimal(str(value)),
                "Số không hữu hạn hoặc mất độ chính xác")
        return value

    return json.loads(raw.decode("utf8"), object_pairs_hook=pairs, parse_constant=finite,
                      parse_float=finite)


def exact(value, reference, label):
    """Typed comparison, including absent/extra fields, bool vs number and list order."""
    require(type(value) is type(reference), f"Sai kiểu tại {label}")
    if type(value) is dict:
        require(value.keys() == reference.keys(), f"Sai trường tại {label}")
        for key in reference:
            exact(value[key], reference[key], f"{label}.{key}")
    elif type(value) is list:
        require(len(value) == len(reference), f"Sai số phần tử tại {label}")
        for i, item in enumerate(value):
            exact(item, reference[i], f"{label}[{i}]")
    else:
        require(value == reference, f"Sai giá trị tại {label}")


def pinned():
    data = {}
    for name, checksum in PINS.items():
        raw = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        require(sha256(raw).hexdigest() == checksum, f"Sai dấu {name}")
        data[name] = raw
    main = decode(data["summary.json"])
    menu = decode(data["menu/summary.json"])
    bridge = decode(data["bridge/development.json"])
    require(source() == main["source_sha256_lf"] == menu["main_sha256_lf"], "Mã gốc đã đổi")
    for sub, report in (("menu", menu), ("bridge", bridge)):
        path = HERE / sub
        hashes = {f.name: sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                  for f in path.glob("*.py")}
        require(p.digest(hashes) == report["source_sha256_lf"], f"Mã {sub} đã đổi")
        require(sha256((path/"SCOPE.md").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                == report["scope_sha256_lf"], f"Phạm vi {sub} đã đổi")
    tables = [[decode(row) for row in data[key].splitlines()]
              for key in ("development.jsonl", "menu/development.jsonl")]
    tables.append(bridge["rows"])
    for table in tables:
        exact([r["seed"] for r in table], list(SEEDS), "seed")
        require(all(r["notice"] == NOTICE for r in table), "Thiếu cảnh báo")
    cases = {s: dict(main=a, menu=m, bridge=b) for s, a, m, b in zip(SEEDS, *tables)}
    return cases, bridge["paired"]


def check_seed(seed):
    require(type(seed) is int and seed in SEEDS, "Chỉ dùng hạt phát triển 4501–4530")


def published(seed):
    check_seed(seed)
    return pinned()[0][seed]
