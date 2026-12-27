"""Historical source profile and signed bit offsets for the public smoke sample only."""
from __future__ import annotations

from decimal import Decimal, localcontext
from hashlib import sha256
from pathlib import Path
import struct

from .inputs import DISCLAIMER, decode, dump, need, same
from .precision import bits
from .review import public_file

MATRIX_SHA = "ac42580e68920edb945fc1c03192b247b14a4e4e310832c8099d73dae760663f"
HERE = Path(__file__).resolve().parent
HIDDEN = "84920295d2b46d6d56dc808983d50afe984e20b959df4545a7336dfe276e1d0e"
LINUX_HIDDEN = "e81145b102d342abdc89258dc6d3f4522bcb24965eab617f33046986ffb401bc"
DRAW = "86f2272b833b0409f2155cd1602939e4fdebde7df49f0ea2bdd042fd56c4003b"
LINUX_AVX2 = "f32d098638e369d90d04dc8ad4479289fca66a62a2d639e1f96d7421dbd2dbfa"
AVX2_SHA = "e477392f902b96082721235d70a3de1f111d2197c979cc2a8357aa4d4ff9f040"
WINDOWS_DATA = {"default": {75: 1}}
# Measured on two Linux interpreters in run 52109340300, relative to 90-digit exp.
LINUX_DATA = {"demand": {0:-1,44:-1,54:-1,58:-1,59:-1,75:-1},
              "sensitivity": {65:-1,67:-1}, "default": {25:-1,38:-1,51:-1}}


def avx2():
    fixture = decode(public_file(HERE/"linux_avx2.json", AVX2_SHA), "AVX2 measurements")
    same(fixture["disclaimer"], DISCLAIMER, "AVX2 notice")
    return fixture


def matrix():
    snapshot = decode(public_file(HERE/"matrix.json",MATRIX_SHA),"measurement matrix")
    same(snapshot["disclaimer"],DISCLAIMER,"measurement notice")
    return snapshot["measurements"]


def digest(values):
    return sha256(dump(values)).hexdigest()


def numerical_reference():
    import numpy as np
    rng = np.random.default_rng(np.random.SeedSequence(98001).spawn(4)[2])
    drift = rng.normal(0,0.095)
    params = (("demand",.27,drift),("sensitivity",.31,-drift),("default",.35,drift/2))
    arguments = {k:rng.normal(-0.5*s*s+d,s,80) for k,s,d in params}
    same(digest(arguments),"4a234271582fdfeb956bbf0a665b860361511c248fc73ccea7879aadb2375d90",
         "pre-exp normal stream")
    draw = rng.random(80)
    same(digest(draw),DRAW,"reimbursement draws")
    with localcontext() as ctx:
        ctx.prec = 90
        return {k:np.array([min(2.,max(.3,float(Decimal.from_float(float(x)).exp())))
                            for x in column]) for k,column in arguments.items()} | {"u":draw}


def with_offsets(reference, corrections, expected):
    projected = {k:v.copy() for k,v in reference.items()}
    for name,edits in corrections.items():
        for pos,shift in edits.items():
            code = bits(projected[name][pos])+shift
            projected[name][pos] = struct.unpack(">d",code.to_bytes(8,"big"))[0]
    same(digest(projected),expected,"numeric truth table")
    return projected


def archived_truth():
    return with_offsets(numerical_reference(),WINDOWS_DATA,HIDDEN)


def compare_truth(original, fresh, claimed):
    candidate = {k:v for k,v in fresh.items() if k!="rng"}
    same(digest(candidate),claimed,"numeric truth mismatch")
    same(digest(original),HIDDEN,"archived truth")
    same(digest(candidate["u"]),DRAW,"reimbursements")
    need(claimed in (HIDDEN,LINUX_HIDDEN,LINUX_AVX2),"unregistered settlement stream")
    if claimed == LINUX_AVX2:
        # The two 3.10/3.13 runs had zero offsets vs 90-digit exp rounded to double.
        same(dump(numerical_reference()),dump(candidate),"AVX2 settlement stream")
    if claimed == LINUX_HIDDEN:
        known = with_offsets(numerical_reference(),LINUX_DATA,LINUX_HIDDEN)
        same(dump(known),dump(candidate),"unmeasured changes")
    return {k:[[i,bits(b)-bits(a)] for i,(a,b) in enumerate(zip(original[k],candidate[k]))
               if bits(a)!=bits(b)] for k in original}
