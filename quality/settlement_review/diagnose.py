"""Numeric fingerprint for the single public smoke fixture. Never used by --public or RUN."""
from __future__ import annotations

from hashlib import sha256
import math
from pathlib import Path
import platform
import sys

from .inputs import (DISCLAIMER, SOURCES, Invalid, config, decode, dump, load, make_world,
                     need, same, verify_core)
from .review import public_file, verify_public
from . import market_profile
from .precision import bits, restore
from .profiles import archived_truth, compare_truth, matrix, LINUX_HIDDEN, LINUX_AVX2, avx2
from .boundary import (contact_changes, native_proof, pinned, reference_proof, validate_channels)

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



BASE_EXP = "ea1aac7974fd191cade5d72f6408cf26db6c8bd6b1ff6289032ccf120f560b5c"
BASE_PROOF = "748201ad3a5eb4f25624af61935d86728af139503e80386e8e38f136659650bf"
FIXED = dict(world=WORLD,truth=HIDDEN,
             P02="97b7c3ab90d654c08d130c792482832d0968c3a34d8cb0327debbfc8c571ebd6",
             P04="fbe030925e2bd16110202ac8e473faaa5e59ea4f920fddba0fdc1916d506f0a5",
             p03_primitives="fdcd39ca976b266202c660806a33f2904cd0abb93506e450ec7a0349017bfe96")
# Admission needs the full fingerprint AND a second digest of the reconstructed values.
WINDOWS_PROOF = "37a2ba27b96e959461550e36983f856697c7d1e979476220fe6568e379435418"
WINDOWS_EXP = "7090bfd2ef0171ca616ba5ba61e1aded864e5c667b529360a0a35a452aed0fb5"


def known_environment(environment):
    return environment == dict(system="Windows",machine="AMD64",implementation="cpython",
                               python="3.13.17",numpy="2.2.6",scipy="1.15.3",orjson="3.11.5")


LINUX_PROOF = "e649ea7ba3027e242fb2db2c92b408003adfb9dfd57bcacae06904c11e59dfe4"


AVX2_PROOF = "329bb58f6d6af9633d771c1416c26ab5dd32e5e66fea0de926519a1827a18036"
CONTACTS = {
    AVX2_PROOF: "02cc799d49e5c6e3ab95786a1bba9573ddd547b427c5bfd1c36ab5a0670f6fb0",
    BASE_PROOF: "15464c61644dac582e7324fc5f913851d5330500b8ca38ca4b610ab908a701cb",
    WINDOWS_PROOF: "1f36674999b69da1100f9b4141369519d072fdbc258d77ab864158f5e18a863b",
    LINUX_PROOF: "fb106877b7afbf48eda5b99a0d1e43f088674f001ea61b22803e9151cb18a9e9",
}


def admit(probe, values, fixture, error):
    if probe["host"]["system"] == "Linux" and error is not None:
        hosts = [row["probe"] for row in matrix() if row["probe"]["host"]["system"] == "Linux"]
        alternate = [row["probe"] for row in avx2()["measurements"]]
        need(error == "P03.input_sha256" and probe in hosts + alternate,"unregistered Linux measurement")
        same(tag(values),probe["digests"]["expm1"],"Linux expm1 hash")
        same(restore(fixture["expm1"],probe["steps"]),values,"Linux expm1 profile")
        if probe in alternate:
            same(probe["digests"]["truth"],LINUX_AVX2,"Linux AVX2 truth")
            return AVX2_PROOF
        same(probe["digests"]["truth"],LINUX_HIDDEN,"Linux truth")
        return LINUX_PROOF
    for k,v in FIXED.items():
        same(probe["digests"].get(k),v,"unregistered "+k)
    if error is None:
        want = (ORIGINAL,BASE_EXP,BASE_PROOF,"2"*117)
    else:
        need(error=="P03.input_sha256","different strict failure")
        need(known_environment(probe["host"]),"unregistered host")
        want = (WINDOWS_313,WINDOWS_EXP,WINDOWS_PROOF,fixture["windows313_steps"])
    p03,exp,proof,steps = want
    same(probe["digests"],dict(FIXED,P03=p03,expm1=exp),"unregistered numeric fingerprint")
    same(probe["steps"],steps,"unregistered step pattern")
    same(restore(fixture["expm1"],steps),values,"unregistered expm1")
    same(tag(values),exp,"expm1 hash")
    return proof


def diagnose():
    probe,products,values,w,t = fingerprint()
    output = dict(disclaimer=DISCLAIMER,mode="numeric_diagnosis",probe=probe)
    fixture = table()
    expected = decode(public_file(HERE/"evidence.json",FIGURES_SHA),"expected")["public"]
    original = pinned()
    error = None
    try:
        check = verify_public()
    except Invalid as exc:
        error = str(exc)
    else:
        same(check,expected,"public snapshot")
    output.update(public_error=error,public_match=error is None)
    try:
        expected_proof = admit(probe,values,fixture,error)
        origin = archived_truth()
        changed_truth = compare_truth(origin,t,probe["digests"]["truth"])
        base = reference_proof(products,w,origin,original,fixture["expm1"],expected)
        local,proof,details = native_proof(products,w,t,original,values,base)
        prices = market_profile.report(products["P02"],local["upstream"]["P02"],market_profile.kind(t))
        truth = validate_channels(local)
        same(tag({k:v for k,v in truth.items() if k!="rng"}),probe["digests"]["truth"],"settlement inputs")
        same(proof,expected_proof,"unregistered rebuilt result")
        stamp,contacts = contact_changes(original[0],local,origin,truth,original[1])
        same(stamp,CONTACTS[proof],"unregistered contact cash")
    except Invalid as exc:
        return dict(output,ok=False,classification="unverified",error=str(exc))
    return dict(output,ok=True,classification="exact" if error is None else "known_numeric_variant",
                proof_sha256=proof,exp_changes=117-probe["steps"].count("2"),truth_steps=changed_truth,
                contact_changes=contacts,contact_proof_sha256=stamp,p02=prices,
                unit=expected["unit"],archive_figures=base[2],archive_objective=base[1],
                saved_settlement_checked=False,saved_preferred_checked=False,independent_checked=False,
                scope="Hai lịch đã lưu được giữ cố định. Chấm lại và kiểm riêng lựa chọn P03. "
                      "Không xác nhận nghiệm tối ưu của chiến dịch.",**details)
