"""Audited LF sources. The inherited catalog keeps its own source locks as well."""
from hashlib import sha256
import json
from pathlib import Path

from tools.offline.build import LOCK as LEGACY, NOTICE, need

HERE = Path(__file__).resolve().parent
PREVIOUS = "10efa14f7b97205735657f0b1d67f80d7d28eadce70d7543837ddd7d2a80a832"
LOCK = {
    "docs/mark.svg": LEGACY["mark.svg"],
    "docs/scheduling/app.css": "49b8a0e619c6f129ac40434968d4f961b48f53c1a9cd73f77ac2b8b8216ed9b2",
    "docs/scheduling/app.js": "6ded68e199fcc8414b5050678a45caa0082cf0677eff6f125230791d2ac20f13",
    "docs/scheduling/cases.js": "bdb95e7dc68519a4a2664e014b75bab4d2f4cf613a2fb61ce22174f3d68cbf7a",
    "docs/scheduling/index.html": "18f183c12e6c062df687b3c3af652d6bc7fbf1d964e9a10149e4faca549eaa2a",
    "docs/scheduling/model.js": "5394161deb40b217e3e048ce9b59c3b633193cfb8a0e51a7ab2d0cb803e100fa",
    "docs/stress/app.js": "0e758fbeb66f19d7d9e62d6a1178d253f7cab5f237617b057cafeb528891eff4",
    "docs/stress/data.js": "17fa73678f17698377980ccbd44cc57a9aba98983206ac5da0f098943b4fc740",
    "docs/stress/index.html": "6a304f77df4b3aeaacb8032a94b26ecba18822a1b650b77491e01188e2038c7e",
    "docs/stress/stress.css": "de164bc4031e4a9b6bac35e1d6ba81028d0434544a618aa06e0685ddc6d773c3",
    "quality/stress_release/summary.json": "352f90ecaefc8f786ac69f0a3c4a4f0393f67fe1740a9a8cf43b780f750a2d0b",
    "docs/practice/app.js": "4eeb49c0c447c516c2cef2a9e4e4a1931de2e03015afc42aa5ca6f4dff9c2cb5",
    "docs/practice/exercises.js": "4f0942a873bec4f37f0e25c11bc37739b49348e809a24b3e021cd5b774ec85c6",
    "docs/practice/index.html": "e686f59fc889c8e2fa91fc1225a4482bbeb29a834a69d956343f2497315920b0",
    "docs/practice/model.js": "fd78ec1e7701549f8e8b5c816ac538944585e13353e14b6adc265864e0a4f512",
    "docs/practice/practice.css": "47dfc37c3472bf0fe899dde608cebb5208465727b26d8168e617b51a78096ce6",
}


def lf(path):
    path = Path(path).absolute()
    need(path.is_file() and not path.is_symlink() and path.resolve() == path,
         "Expected direct source file: "+path.name)
    return path.read_bytes().replace(b"\r\n", b"\n")


def locked(name, raw):
    need(sha256(raw).hexdigest() == LOCK[name], "Unexpected source version: "+name)
    return raw.decode("utf8")


def read(docs):
    docs = Path(docs).absolute()
    need(docs.name == "docs" and docs == docs.resolve(), "Unexpected docs path")
    return {name: locked(name, lf(docs.parent / name)) for name in LOCK}


def unpack(js, start):
    need(js.startswith(start) and js.endswith(";\n"), "Changed data declaration")
    return json.loads(js[len(start):-2])


def inspect(src):
    raw = src["quality/stress_release/summary.json"]
    need(src["docs/stress/data.js"] == "const RESEARCH = " + raw.strip() + ";\n",
         "Study data mismatch")
    stress = json.loads(raw)
    need(stress["notice"] == NOTICE and set(stress["studies"]) == {"P02","P03","P13"},
         "Wrong study collection")
    book = unpack(src["docs/practice/exercises.js"], "const WORKBOOK = ")
    topics = book["problems"]
    need(book["notice"] == NOTICE and list(topics) == [f"P{i:02d}" for i in range(5,17)]
         and sum(len(p["fields"]) for p in topics.values()) == 62
         and {k:p["lock"] for k,p in topics.items() if p["reveal"]} ==
         {"P08":4,"P09":0,"P10":2,"P13":4}, "Practice workbook changed")
    samples = unpack(src["docs/scheduling/cases.js"], '"use strict";\nglobalThis.ScheduleCases = ')
    need(set(samples) == {"exchange","combined","open"}
         and all(x["summary"]["disclaimer"] == NOTICE for x in samples.values()),
         "Unexpected scheduling cases")
    summary = samples["open"]["summary"]
    decision = summary["decision"]
    need(summary["recipe"]["seed"] == 13603 and summary["recipe"]["seconds"] == 0 and
         decision["upper"] - decision["score"] == decision["gap"] == 141, "Changed case on cover")
    return book, decision
