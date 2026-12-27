"""Check the published Shift documents by re-reading their Office packages."""

import argparse
from hashlib import sha256
from io import BytesIO
import json

from .data import NOTICE, REPORTS, reconstruct
from .slides import check_slides
from .words import check_word


def check():
    book = reconstruct()
    report = {"notice":NOTICE,"manifest_sha256":book["manifest"],
              "records":128,"observations":600,"appointment_cost":120}
    for path,read in ((REPORTS/"word/Shift_Review.docx",check_word),
                      (REPORTS/"slides/Shift_Brief.pptx",check_slides)):
        raw = path.read_bytes()
        report[path.name] = {**read(BytesIO(raw),book),"sha256":sha256(raw).hexdigest()}
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",required=True)
    parser.parse_args()
    print(json.dumps(check(),ensure_ascii=False,indent=2))
