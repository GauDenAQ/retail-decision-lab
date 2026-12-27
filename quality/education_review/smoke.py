"""Exercise documented commands in a disposable copy. Never execute text from a README."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def smoke(tmp):
    for name in ("lab.py", "extended.py", "requirements.lock"):
        shutil.copyfile(ROOT / name, tmp / name)
    for folder in ("src", "projects", "configs", "extensions", "training"):
        shutil.copytree(ROOT / folder, tmp / folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=str(tmp / "src"), OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               OMP_NUM_THREADS="1")
    count = 0

    def run(*args, expected=0):
        nonlocal count
        r = subprocess.run([sys.executable, "-B", *args], cwd=tmp, capture_output=True,
                           encoding="utf-8", timeout=90, env=env)
        if r.returncode != expected:
            raise ValueError((" ".join(args), r.returncode, r.stderr[-350:], r.stdout[-350:]))
        count += 1
        return r.stdout

    print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
    for i in range(1, 17):
        code = f"P{i:02}"
        cli = "lab.py" if i < 13 else "extended.py"
        args = [cli, "run", code, "--profile", "small", "--seed", "42"]
        text = (tmp / f"projects/{code}/README.md").read_text(encoding="utf8")
        if " ".join(args) not in text:
            raise ValueError(f"Missing standard example for {code}")
        run(*args)
        files = list((tmp / "runs").glob(f"*/{code}/validator.json"))
        if len(files) != 1 or json.loads(files[0].read_bytes())["violations"]:
            raise ValueError("Unexpected validator result " + code)
        print(code, "small 42 OK", flush=True)

    run("lab.py", "exercise", "P01", "--new")
    sample, = (tmp / "runs").glob("*exercise*/P01/grade.py")
    arg = str(sample.relative_to(tmp))
    if "30/30 passed" in run(arg, expected=1):
        raise ValueError("P01 incomplete solution accepted")
    shutil.copyfile(tmp / "training/answers/p01.py", sample.with_name("student.py"))
    if "30/30 passed" not in run(arg):
        raise ValueError("P01 answer")
    print("P01 starter rejected, reference 30/30")

    for kit in ("training.labs.p03.cli", "training.labs.p04.cli", "training.labs.p07.cli",
                "training.impact"):
        name = kit.split(".")[2] if kit.endswith(".cli") else "impact"
        path = f"runs/{name}/"
        run("-m", kit, "new", "--seed", "42", "--out", path)
        base = ["-m", kit, "grade", "--case", path+"case.json", "--submission"]
        bad = json.loads(run(*base, path+"submission.json", expected=1))
        run("-m", kit, "solve", "--case", path+"case.json", "--out", path+"answer.json")
        good = json.loads(run(*base, path+"answer.json"))
        if bad["passed"] or not good["passed"] or good["score"] != 100:
            raise ValueError("Unexpected grade " + kit)
        print(kit, bad["score"], good["score"], flush=True)
    return count


if __name__ == "__main__":
    with TemporaryDirectory(dir=HERE) as folder:
        print(smoke(Path(folder)), "expected return codes")
