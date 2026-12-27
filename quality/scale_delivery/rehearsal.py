"""Voluntary development rehearsal. No external paths, registrations or sample arguments."""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import zipfile

from quality.scale_trial_review import NOTICE, STAGES, need
from quality.scale_trial_review.common import same, encoded
from quality.scale_trial_review.dev import build
from threadpoolctl import threadpool_limits
from . import HERE
from .__main__ import package


def rehearse(stage):
    with TemporaryDirectory(dir=HERE) as name, threadpool_limits(1):
        root = Path(name)
        src = root/"source"
        p, registration, head, commit, reviews, stage = build(src, stage)
        folder = shutil.copytree(src, root/"export", ignore=shutil.ignore_patterns("writer.lock"))
        (folder/"registration.json").write_bytes(encoded(p))
        options = dict(folder=folder, registration=registration, head=head, commit=commit,
                       reviews=reviews, stage=stage, dry=True, archive=root/"out.zip",
                       report=root/"out.json")
        result = package(**options)
        same(package(**options, verify=True), result, "reproduction")
        with zipfile.ZipFile(options["archive"]) as z:
            need(z.testzip() is None, "CRC")
            # Extract only the ZIP created here, after byte verification against the fixture.
            z.extractall(root/"copy")
        options["folder"] = root/"copy"
        same(package(**options, verify=True), result, "extraction")
        return {k: result[k] for k in ("disclaimer","dry","stage","stages","zip","inventory",
                                        "review","published_review_run")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    parser.add_argument("--stage", required=True, choices=STAGES)
    print(json.dumps(rehearse(parser.parse_args().stage), ensure_ascii=False, allow_nan=False))
