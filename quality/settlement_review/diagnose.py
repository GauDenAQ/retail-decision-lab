"""Numeric fingerprint for the single public smoke fixture. Never used by --public or RUN."""
from __future__ import annotations

from hashlib import sha256
import math
from pathlib import Path
import platform
import struct
import sys

from .inputs import (DISCLAIMER, SOURCES, Invalid, config, decode, dump, load, make_world,
                     need, same, verify_core)
from .review import public_file, verify_public

HERE = Path(__file__).resolve().parent
TABLE_SHA = "b0403b20fcd986fe3403607192a934960e97aab211ce37f6f672148c541a60f8"
FIGURES_SHA = "e9937e3f8536f2eb0d926d85add3ce2c356ed0bc5bd411d47007a946db801863"
ORIGINAL = "c068fe0e971d7b8f00d95e343c6cdf5fe585c1190304118c4ea91276c83ae4fc"
WORLD = "8c214f8f8b1916a7cf7317d85436af745206864b2f268eaa27a73ab44301a9c7"
HIDDEN = "84920295d2b46d6d56dc808983d50afe984e20b959df4545a7336dfe276e1d0e"
WINDOWS_313 = "935470db9ba37c6b1b5bfb04ee91a1fb43f9c685f6e9d67051255603eab5734a"


def tag(obj):
    return sha256(dump(obj)).hexdigest()


def table():
    data = decode(public_file(HERE/"expm1.json", TABLE_SHA), "table")
    same(data["disclaimer"], DISCLAIMER, "notice")
    return data


def bits(value):
    return int.from_bytes(struct.pack(">d",value), "big")


def signature(values, reference):
    if list(values) != list(reference):
        return "arguments_changed"
    offsets = [bits(float.fromhex(v))-bits(float.fromhex(reference[k])) for k,v in values.items()]
    return "".join(str(x+2) if -2 <= x <= 2 else "?" for x in offsets)


def host():
    import numpy, scipy, orjson
    return dict(system=platform.system(),machine=platform.machine(),
                python=platform.python_version(),implementation=sys.implementation.name,
                numpy=numpy.__version__,scipy=scipy.__version__,orjson=orjson.__version__)


def fingerprint():
    verify_core()
    before = table()
    w,t = make_world(80,98001)
    products = {}
    for pid in SOURCES:
        model,_ = load(pid)
        products[pid] = model.generate(w,dict(config(model,"smoke"),n=80))
    p03 = products["P03"]
    values = {}
    for customer in p03["clients"]:
        for term in p03["terms"]:
            for bp in p03["levels"]:
                x = -bp*(customer["elasticity"]*term["fit"])
                values[x.hex()] = math.expm1(x).hex()
    visible = {k:v for k,v in w.items() if k != "rng"}
    hidden = {k:v for k,v in t.items() if k != "rng"}
    digests = {pid:tag(products[pid]) for pid in SOURCES}
    digests.update(world=tag(visible),truth=tag(hidden),expm1=tag(values),
                   p03_primitives=tag({k:v for k,v in p03.items() if k!="choices"}))
    if digests["world"] != WORLD or digests["truth"] != HIDDEN:
        digests.update({k:tag(v) for k,v in dict(**visible,**hidden).items()})
    probe = dict(host=host(),digests=digests,steps=signature(values,before["expm1"]))
    return probe,products,values,w,t


def diagnose():
    probe,products,values,w,t = fingerprint()
    output = dict(disclaimer=DISCLAIMER,mode="numeric_diagnosis",probe=probe)
    try:
        result = verify_public()
    except Invalid as exc:
        return dict(output,ok=False,classification="unverified",public_error=str(exc))
    expected = decode(public_file(HERE/"evidence.json",FIGURES_SHA),"expected")["public"]
    same(result,expected,"public snapshot")
    return dict(output,ok=True,classification="exact",public_error=None)
