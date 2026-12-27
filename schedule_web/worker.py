"""Calculate one validated recipe in a fresh interpreter with its own numeric libraries."""
import json
import sys

from scheduling_app import run
from scheduling_app.rules import encode
from scheduling_app.web.build import project


def main():
    recipe = json.loads(sys.stdin.buffer.read(2049))
    record = run(**recipe)
    view = project(record)
    sys.stdout.buffer.write(encode(view))


if __name__ == "__main__":
    main()
