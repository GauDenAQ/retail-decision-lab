"""Immutable one-record files. SHA links bind order, plan, payload and predecessor."""
from hashlib import sha256
import gzip
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile
import time
import psutil

from . import DEV,SMALL,HERE,SCHEMA,VERSION,NOTICE,SCALE,stream,require

MIB = 2**20
MAX_RECORD = 2*MIB
ZERO = "0"*64


def canonical(x):
    return (json.dumps(x,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)
            +"\n").encode("utf8")


def digest(x):
    return sha256(canonical(x)).hexdigest()


def same(a,b):
    return canonical(a)==canonical(b)


def source_sha():
    require(stream._version()==VERSION,"P01 version")
    root = HERE.parent
    result = {}
    modules = {
        "stream_bound":("__init__.py","integer.py","master.py","packing.py","trial.py","audit.py"),
        "stream_scale":("__init__.py","journal.py","guard.py","pipeline.py","check.py","__main__.py","measure.py","PROTOCOL.md"),
    }
    for folder,files in modules.items():
        for name in files:
            path = root/folder/name
            result[folder+"/"+name] = sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    return result


def plan(n,block,seed,seconds=180,memory_mib=512,disk_mib=16):
    require(all(type(i) is int for i in (n,block,seed,seconds,memory_mib,disk_mib)),
            "integer plan parameters only")
    require(n<=50000 and block<=10000 and (n,block,seed) in DEV+SMALL,"unapproved development case")
    require(1<=seconds<=180 and 1<=memory_mib<=512 and 1<=disk_mib<=16,"resource range")
    return dict(n=n,block=block,seed=seed,seconds=seconds,memory_mib=memory_mib,disk_mib=disk_mib,
                schema=SCHEMA,disclaimer=NOTICE,scale=SCALE,products=50,threads=1,
                source=source_sha(),p01=VERSION)


def validate_plan(p,pin):
    require(digest(p)==pin,"plan digest")
    fresh = plan(**{k:p[k] for k in ("n","block","seed","seconds","memory_mib","disk_mib")})
    require(same(fresh,p),"plan or source changed")


def folder(name):
    require(type(name) is str and re.fullmatch("[a-z][a-z0-9_-]{0,55}",name),"unsafe case name")
    base = HERE/"evidence"
    path = base/name
    require(base.resolve()==base and path.resolve()==path,"unexpected directory link")
    return path


def peak_mib():
    info = psutil.Process().memory_info()
    if hasattr(info,"peak_wset"):
        return info.peak_wset/MIB
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(MIB if sys.platform=="darwin" else 1024)


class Meter:
    def __init__(self):
        self.start = time.perf_counter()
        self.cpu = time.process_time()
        self.lp = 0.

    def guard(self,p,size):
        require(size<=p["disk_mib"]*MIB,"disk budget")
        require(peak_mib()<=p["memory_mib"],"peak memory budget")
        require(time.perf_counter()-self.start<=p["seconds"],"time budget")

    def report(self):
        return dict(wall_s=round(time.perf_counter()-self.start,6),
                    cpu_s=round(time.process_time()-self.cpu,6),
                    lp_s=round(self.lp,6),peak_mib=round(peak_mib(),3))


def stage(i,count):
    require(0<=i<=2*count+2,"unexpected journal length")
    if i==0:
        return "plan"
    if i<=count:
        return "first"
    if i==count+1:
        return "prices"
    if i<=2*count+1:
        return "second"
    return "summary"


def store(path,blob):
    require(shutil.disk_usage(path.parent).free>len(blob)+MIB,"insufficient free space")
    with NamedTemporaryFile(dir=path.parent,prefix=".pending-",delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        # A same-volume hard link publishes a complete file and never overwrites a step.
        os.link(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
    if os.name=="posix":
        fd = os.open(path.parent,os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def load(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=MAX_RECORD,
            "missing, linked or oversized record")
    with gzip.GzipFile(fileobj=io.BytesIO(path.read_bytes()),mode="rb") as f:
        raw = f.read(MAX_RECORD+1)
    require(len(raw)<=MAX_RECORD,"expanded record too large")
    obj = json.loads(raw)
    require(raw==canonical(obj),"non-canonical record")
    return obj


class Journal:
    def __init__(self,root,p,pin,mode,meter,anchor=None):
        validate_plan(p,pin)
        require(mode in ("run","resume","check"),"mode")
        self.p,self.pin,self.root,self.meter = p,pin,root,meter
        self.count = p["n"]//p["block"]
        self.heads,self.size = [],0
        self.writable = mode!="check"
        meter.guard(p,0)
        if mode=="run":
            root.mkdir(parents=True,exist_ok=False)
        require(root.is_dir() and root.resolve()==root,"invalid directory")
        files = sorted(a.name for a in root.iterdir() if not a.name.startswith(".pending-"))
        require(files==[self.path(i).name for i in range(len(files))],"hole or unknown file")
        for i in range(len(files)):
            self.size += self.path(i).stat().st_size
            meter.guard(p,self.size)
            obj = self._read(i)
            self.heads.append(obj["sha256"])
        if anchor is not None:
            require(self.head==anchor,"head mismatch")
        if mode=="check":
            require(self.complete,"journal incomplete")
        if self.heads:
            require(same(self.get(0),p),"plan record")

    @property
    def head(self):
        return self.heads[-1] if self.heads else ZERO

    @property
    def complete(self):
        return len(self.heads)==2*self.count+3

    def path(self,i):
        return self.root/f"{i:06d}.json.gz"

    def _read(self,i):
        obj = load(self.path(i))
        prev = ZERO if i==0 else self.heads[i-1]
        body = dict(seq=i,stage=stage(i,self.count),plan_sha256=self.pin,prev=prev,
                    disclaimer=NOTICE,data=obj["data"])
        require(same(obj,dict(**body,sha256=digest(body))),"record hash or sequence")
        return obj

    def get(self,i):
        require(0<=i<len(self.heads),"unavailable step")
        obj = self._read(i)
        require(obj["sha256"]==self.heads[i],"record changed")
        return obj["data"]

    def append(self,data):
        require(self.writable and not self.complete,"journal closed")
        i = len(self.heads)
        body = dict(seq=i,stage=stage(i,self.count),plan_sha256=self.pin,prev=self.head,
                    disclaimer=NOTICE,data=data)
        head = digest(body)
        raw = canonical(dict(**body,sha256=head))
        require(len(raw)<=MAX_RECORD,"oversized record")
        blob = gzip.compress(raw,compresslevel=6,mtime=0)
        require(len(blob)<=MAX_RECORD,"compressed record too large")
        self.meter.guard(self.p,self.size+len(blob))
        store(self.path(i),blob)
        self.size += len(blob)
        self.heads.append(head)
        self.get(i)
