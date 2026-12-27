"""python -B -S -X utf8 -m quality.practice_claims --check"""
from argparse import ArgumentParser
from hashlib import sha256
import sys
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from .core import WORD, DECK, NOTICE, OPEN, data, word
from .slides import check_deck


def main(argv=None):
    cli = ArgumentParser(description="Kiểm đối chiếu bộ phiếu và bài trình chiếu.", allow_abbrev=False)
    cli.add_argument("--check", required=True, action="store_true")
    cli.parse_args(argv)
    print(NOTICE)
    try:
        cases = data()
        doc, ppt = WORD.read_bytes(), DECK.read_bytes()
        inputs, scores = word(doc, cases)
        print("Word khớp 62 ô, 12 bài, 4 phiếu mở, 15 bảng dữ kiện, 46 ô chốt và 16 ô sau mở.")
        check_deck(ppt, cases, inputs, scores)
        total = sum(len(scores[k]) for k in OPEN)
        print(f"PowerPoint khớp {total} kết quả thuộc P08, P09, P10, P13 trên 15 trang, 8 bảng, 1 biểu đồ kèm Excel và 60 ý ghi chú.")
        print("P13 • Với chuyến nạp 0 bó, đi D0 và D1 cùng tốn 22 nghìn đồng ở phí 7. Chỉ nạp dương mới tăng chi giữ tại D0.")
        print("Word SHA-256",sha256(doc).hexdigest())
        print("PowerPoint SHA-256",sha256(ppt).hexdigest())
        return 0
    except (OSError, BadZipFile, ParseError, LookupError, ValueError, ArithmeticError,
            AttributeError, TypeError, RuntimeError) as exc:
        print("Không khớp •",exc,file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
