"""Create a disposable, real P12 engine run and exercise the public folder check."""

from pathlib import Path
from tempfile import TemporaryDirectory

from retail_lab import engine
from threadpoolctl import threadpool_limits
from .records import HERE
from .__main__ import main


def demo():
    with TemporaryDirectory(dir=HERE) as tmp, threadpool_limits(limits=1):
        root=Path(tmp)
        engine.execute("P12","small",5201,root)
        return main(["check-run","--folder",str(root/"P12")])


if __name__=="__main__":
    raise SystemExit(demo())

