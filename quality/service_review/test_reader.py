"""Post-lock comparison reader regression. Changes exist only as local bytes in memory."""

from pathlib import Path

import pytest

from .common import STUDY


@pytest.mark.parametrize("mode", ["unchanged", "crlf", "transport", "cohort"])
def test_reader_verifies_what_it_uses(monkeypatch, mode):
    from research.service_level import compare as reader

    calls = []
    original = Path.read_bytes

    def once(path):
        value = original(path)
        if path.parent != STUDY:
            return value
        assert path.name not in calls
        calls.append(path.name)
        if mode == "transport" and path.name == "evaluation.csv":
            start = b"2229289905959,shift,premium,322,"
            lines = []
            for row in value.splitlines(keepends=True):
                if row.startswith(start):
                    fields = row.split(b",")
                    assert fields[5] == b"8050"
                    fields[5] = b"188050"
                    row = b",".join(fields)
                lines.append(row)
            changed = b"".join(lines)
            assert value != changed
            return changed
        if mode == "cohort" and path.name == "cohort.json":
            assert value.count(b"2229289905959") == 1
            return value.replace(b"2229289905959", b"2229289905960")
        if mode == "crlf":
            return value.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        return value

    monkeypatch.setattr(Path, "read_bytes", once)
    if mode in ("cohort", "transport"):
        with pytest.raises(ValueError, match="Checksum"):
            reader.compare()
    else:
        ranked = reader.compare()
        assert next(m for m, r in ranked.items() if r["certified"]) == "premium"
        assert set(calls) == {"evaluation.csv", "cohort.json"}
