"""Extract numeric spellings from the 44 frozen run manifests, never shell text."""

import argparse
import json
from pathlib import Path
import re

DOCS = Path(__file__).resolve().parents[2] / "docs"
START = "// BEGIN SNAPSHOT OPTIONS\n"
END = "// END SNAPSHOT OPTIONS\n"


def require(ok, name):
    if not ok:
        raise ValueError(f"Invalid example command or source: {name}")


def options(docs=DOCS):
    """Keep only parameter names and decimal strings. Verify each ordered argument."""
    projects = json.loads((docs / "catalog.json").read_bytes())["projects"]
    expected = [f"P{i:02d}" for i in range(1, 13)]
    require([p["pid"] for p in projects] == expected, "catalog")
    table = {}
    for p in projects:
        pid = p["pid"]
        rows = p["snapshots"]
        grid = p["grid"]
        require(len(rows) == (9 if pid in expected[:4] else 1), pid)
        require(all(k in p["controls"] and re.fullmatch("[a-z][a-z0-9_]*", k)
                    for k in grid), pid)
        choices = table[pid] = {k: [] for k in grid}
        seen = set()
        for i, row in enumerate(rows):
            name = f"evidence/{pid}{i}.json"
            result = row["result"]
            require(result["evidence"] == name and list(row["params"]) == list(grid), name)
            record = json.loads((docs / name).read_bytes())
            meta = record["manifest"]
            require(all(record[k] == v for k, v in result.items() if k != "evidence"), name)
            require(meta["project"] == result["project"] == pid and meta["profile"] == "small"
                    and meta["seed"] == 42 and meta["run_id"] == result["run"]
                    and meta["data_hash"] == result["data_hash"] and meta["mode"] == "snapshot"
                    and meta["state"] == "VERIFIED" and meta["exit_code"] == 0, name)
            argv = ["python", "lab.py", "run", pid, "--profile", "small", "--seed", "42"]
            for key, value in row["params"].items():
                literal = str(value)
                require(type(value) in (int, float) and re.fullmatch(r"-?\d+(?:\.\d+)?", literal)
                        and value in grid[key] and result["params"][key] == value, name)
                argv += ["--set", f"{key}={literal}"]
            require(meta["command"] == argv and tuple(argv) not in seen, name)
            seen.add(tuple(argv))
            # Extract only checked numbers, with the original integer/float notation.
            for key, pair in zip(grid, meta["command"][9::2]):
                literal = pair.split("=")[1]
                if literal not in choices[key]:
                    choices[key].append(literal)
        require(all([float(v) for v in choices[k]] == grid[k] for k in grid), pid)
    return table


def refresh(source, docs=DOCS):
    require(source.count(START) == source.count(END) == 1, "app.js")
    head, body = source.split(START)
    _, tail = body.split(END)
    lines = [f" {pid}: {json.dumps(row, separators=(',', ':'))}" for pid, row in options(docs).items()]
    return head + START + "const snapshotOptions={\n" + ",\n".join(lines) + "\n}\n" + END + tail


def check_inputs():
    """Recreate inputs only. No solver, persisted run or subprocess invocation."""
    import lab  # Configure the same module search path and one-thread limits as the CLI.
    from retail_lab.cli import overrides
    from retail_lab.engine import code_hash, config, digest, dump, load, make_world

    require(lab.ROOT == DOCS.parent, "runtime source")
    count = 0
    for path in sorted((DOCS / "evidence").glob("P*.json")):
        meta = json.loads(path.read_bytes())["manifest"]
        pid = meta["project"]
        argv = meta["command"]
        require(meta["code_hash"] == code_hash(pid), path.name + " code_hash")
        model, _ = load(pid)
        cfg = config(model, argv[5], overrides(argv[9::2]))
        require(digest(dump(cfg)) == meta["config_hash"], path.name + " config_hash")
        world, _ = make_world(cfg["n"], int(argv[7]))
        if hasattr(model, "generate_timed"):
            data = model.generate_timed(world, cfg, {})
        else:
            data = model.generate(world, cfg)
        require(digest(dump(data)) == meta["data_hash"], path.name + " data_hash")
        count += 1
    require(count == 44, "example count")
    print(f"{count}/44 config_hash, {count}/44 data_hash.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true", help="Refresh the numeric options only")
    actions.add_argument("--check-inputs", action="store_true", help="Require matching numerical runtime")
    wanted = parser.parse_args()
    path = DOCS / "app.js"
    old = path.read_text("utf8")
    new = refresh(old)
    if wanted.write:
        path.write_bytes(new.encode())
    elif old != new:
        raise ValueError("Stale example options. Run python -m publication.portal.commands --write")
    print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
    print("44 snapshot command sources checked.")
    if wanted.check_inputs:
        check_inputs()


if __name__ == "__main__":
    main()
