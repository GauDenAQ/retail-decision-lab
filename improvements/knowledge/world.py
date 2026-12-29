"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

from dataclasses import dataclass
from random import Random

from . import MODES

# Words that may be seen by the index, not per-question hidden labels.
VOCAB = (
    ("trạng thái đơn", "tình hình đơn", "ttđ", "đơn tới đâu"),
    ("giờ hỗ trợ", "lịch trực", "ght", "giờ đèn sáng"),
    ("lịch bảo trì", "giờ tạm nghỉ", "bt", "lúc dọn quầy"),
    ("bản sao biên nhận", "chứng từ phụ", "bsbn", "vé thứ hai"),
    ("trạng thái bản sao", "tình hình bản phụ", "ttbs", "vé phụ tới đâu"),
)
NAMES = tuple(f"{x} {y}" for x in ("mây", "sao", "hoa", "lá", "nắng")
              for y in ("lam", "tím", "xanh", "hồng"))
CHANNELS = ("quầy", "kiosk")
DAYS = ("ngày thường", "cuối tuần")


@dataclass(frozen=True)
class Document:
    code: str
    family: str
    title: str
    group: str
    channels: tuple
    publish: int
    start: int
    end: int
    replaces: str | None
    parts: tuple  # exactly two literal strings, weekday and weekend


@dataclass(frozen=True)
class Query:
    text: str
    channel: str | None
    event: int | None
    weekend: bool | None
    group: str  # current group only


@dataclass(frozen=True)
class Ticket:
    arrival: int
    due: int
    skill: int
    question: Query


@dataclass(frozen=True)
class Hidden:
    title: str
    channel: str
    event: int
    after: str
    short: bool
    cost: int


@dataclass(frozen=True)
class Shift:
    docs: tuple
    tickets: tuple
    hidden: tuple
    book: tuple  # independent answer ledger, never handed to search


def excerpt(kind, value, weekend):
    line = (
        f"Đơn mẫu mang nhãn V{value}.",
        f"Điểm mô phỏng trực lúc {8 + value % 10:02d}h{value % 60:02d}.",
        f"Bảng thử tạm nghỉ {value % 30 + 1} phút.",
        f"Chọn phiếu giấy mẫu số {value} để xin bản sao.",
        f"Phiếu phụ có nhãn B{value}.",
    )[kind]
    return DAYS[weekend].capitalize() + ". " + line


def generate(seed, mode):
    if mode not in MODES:
        raise ValueError("Chế độ không hợp lệ")
    rng = Random(seed)
    names = rng.sample(NAMES, 10)
    namespace = f"S{rng.getrandbits(64):016x}"
    changes = set(rng.sample(range(50), 10)) if mode == "updates" else set()
    docs, book = [], []
    for i in range(50):
        kind = i // 10
        title = f"{VOCAB[kind][0]} {names[i % 10]}"
        family = f"{namespace}-{i:02d}"
        cut = rng.randint(30, 130)
        publication = cut + rng.choice((-10, 0, 0, 10))
        stop = 180 if i in changes else 720
        # One document in force per family at 179. At 180 ten switch in updates.
        periods = [(-720, cut, -720, None), (cut, stop, publication, 1)]
        if i in changes:
            periods.append((180, 720, rng.choice((180, 190)), 2))
        if rng.random() < 0.12:
            periods.append((cut, cut + 30, cut, 1))  # contradictory live note
        for version, (start, end, publish, parent) in enumerate(periods, 1):
            ref = f"{family}-V{version}"
            replaces = f"{family}-V{parent}" if parent else None
            group = rng.choice(("*", "*", "*", "*", "A", "B"))
            channels = rng.choice((CHANNELS, CHANNELS, CHANNELS, ("quầy",), ("kiosk",)))
            values = rng.sample(range(10, 990), 2)
            parts = tuple(excerpt(kind, v, j) for j, v in enumerate(values))
            docs.append(Document(ref, family, title, group, channels, publish,
                                 start, end, replaces, parts))
            # Store the authoritative strings separately, before indexing.
            book.append((title, start, end, publish, channels, group, ref, parts))
    tickets, hidden = [], []
    for i in range(120):
        if mode == "surge":
            arrival = rng.randrange(150, 180) if i < 48 else rng.randrange(330)
            if i >= 48 and arrival >= 150:
                arrival += 30
        else:
            arrival = rng.randrange(360)
        kind = rng.randrange(5)
        name = rng.choice(names)
        form = rng.choices(range(4), (40, 22, 27, 11))[0]
        title = f"{VOCAB[kind][0]} {name}"
        text = f"{VOCAB[kind][form]} {name}"
        if rng.random() < 0.05:
            title = text = f"màu hộp giấy {name}"  # deliberately out of scope
            form = 0
        group = rng.choice(("A", "B"))
        after = ({"A": "B", "B": "A"}[group]
                 if rng.random() < 0.2 else group)
        channel = rng.choice(CHANNELS)
        event = arrival - rng.randint(0, 35)
        missing = rng.random() < (0.35 if mode == "surge" else 0.12)
        lost = rng.choice(("event", "channel", "both")) if missing else None
        query = Query(text, channel if lost not in ("both", "channel") else None,
                      event if lost not in ("both", "event") else None,
                      bool(rng.getrandbits(1)), group if arrival < 210 else after)
        tickets.append(Ticket(arrival, arrival + rng.choice((15, 30, 60)), kind % 3, query))
        hidden.append(Hidden(title, channel, event, after, form == 2,
                             2 if rng.random() < (0.40 if form >= 2 else 0.2) else 1))
    return Shift(tuple(docs), tuple(tickets), tuple(hidden), tuple(book))
