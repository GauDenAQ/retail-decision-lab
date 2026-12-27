"""Build a static Pages edition with local resources and an explicit path back to the lab."""
import argparse
from pathlib import Path
from schedule_web.server import ASSETS, ROOT, UI
from scheduling_app.web.build import render


def generate():
    folder = ROOT / "scheduling_app" / "web"
    files = {n: (folder / n).read_text("utf8") for n in ASSETS}
    if files["cases.js"] != render():
        raise ValueError("Stale cases.js. Run python -m scheduling_app.web.build")
    html = files["index.html"]
    start, stop = '<div class="brand">', '<span class="index">P01</span></div>'
    if html.count(start) != 1 or html.count(stop) != 1:
        raise ValueError("Expected one brand link")
    files["index.html"] = html.replace(start, '<a class="brand" href="../" aria-label="Mở Retail Decision Lab">').replace(
        stop, '<span class="index">P01</span></a>')
    files["app.css"] += "\na.brand{color:inherit;text-decoration:none}a.brand:hover{text-decoration:underline}\n"
    return files


def publish(write=False):
    files = generate()
    if UI.resolve() != UI:
        raise ValueError("Unexpected output location")
    if write:
        UI.mkdir(exist_ok=True)
    if set(p.name for p in UI.iterdir()) - set(ASSETS):
        raise ValueError("Unexpected deployed page or artifact")
    for n, data in files.items():
        target = UI / n
        if target.is_symlink() or target.resolve() != target:
            raise ValueError("Unexpected asset")
        if write:
            target.write_bytes(data.encode())
        if target.read_text("utf8") != data:
            raise ValueError(f"Outdated {n}")
    print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
    print("Verified three submitted bundles and", len(files), "website files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    publish(parser.parse_args().write)
