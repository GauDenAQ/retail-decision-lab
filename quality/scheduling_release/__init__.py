"""RDL-122. Integrate the frozen development panels without pooling cohorts."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "đồng dự báo trong 30 ngày"
MAIN = ROOT/"research/portfolio_components/development.json"
EXPECTED = "dd216d0ae79eaa9dd44609e2ad41cbc5acce26765d5ed61fd6b462126a364d21"
V1 = HERE/"recovered_v1.json"


def must(ok, label):
    if not ok:
        raise ValueError(label)


def digest(file):
    return sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dump(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False)+"\n").encode()


def compare(file, data, *, record=False):
    if record:
        with file.open("xb") as dest:
            dest.write(data)
    must(file.read_bytes().replace(b"\r\n", b"\n")==data, f"Changed {file.name}")

