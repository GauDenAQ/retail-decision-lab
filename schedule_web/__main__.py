import argparse

from .server import serve


def main():
    ap = argparse.ArgumentParser(description="Thực hành lập lịch trên dữ liệu mô phỏng.")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    return serve(args.port, not args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
