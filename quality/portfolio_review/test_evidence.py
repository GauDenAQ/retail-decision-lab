"""Check the published measurement table and edits entirely in memory."""
import json
import pytest

from .evidence import check, reconcile
from .replicate import HERE, load_reference


def test_review_files_match_declared_source():
    result = check()
    assert result["records"] == 51 and result["small"] == 720


@pytest.mark.parametrize("change", ["rows","score","seed","tree","v0","status","clock","bound","dp"])
def test_edit_in_saved_data(change):
    x = json.loads((HERE/"benchmark.json").read_bytes())
    first = x["rows"][0]
    if change == "rows":
        x["rows"].pop()
    if change == "score":
        first["score"]["guard"] -= 1
    if change == "seed":
        first["seed"] += 1
    if change == "tree":
        first["proof"]["guard"]["record_sha256"] = "0"*64
    if change == "v0":
        first["calls"]["guard"] = 1
    if change == "status":
        first["proof"]["guard"]["basis"] = "compared"
    if change == "clock":
        first["external_s"]["v0"] = -1
    if change == "bound":
        first["proof"]["guard"]["upper"] += 10
    if change == "dp":
        first["dp"]["guard"]["independent_upper"] = -100
    with pytest.raises(ValueError):
        reconcile(x,load_reference())

