"""Scale-specific bounded journal and arithmetic verification. Reuses the locked policy."""
import math
import os
import json
from tempfile import NamedTemporaryFile
import time

from research.stream_bound import PRICES,SCHEDULES
from research.stream_bound.audit import cap
from .scan import inspect_edges
from research.stream_bound.integer import Block,prices
from research.stream_bound.trial import select,minus,add
from . import strict as pipeline
from .strict import solve
from research.stream_scale.guard import fingerprint,eligibility
from research.stream_scale.journal import Journal,Meter,ZERO
from research.stream_scale.check import validate_master,check_first,charge,close

from . import SCALE,NOTICE,VERSION,require,digest,same,stream,canonical,store
from .registration import layout,LOW,HIGH,DEV

def parameters(reg,stage,index,seed):
    cfg = layout(reg["dry"])[stage]
    require(same(reg["stages"][stage],cfg) and type(index) is int and 0<=index<cfg["count"],"position")
    require(type(seed) is int and (seed==DEV[index] if reg["dry"] else LOW<=seed<HIGH),"seed domain")
    return dict(**cfg,seed=seed,registration=digest(reg),stage=stage,index=index,products=50,
                threads=1,disclaimer=NOTICE,scale=SCALE,p01=VERSION)


class Budget(Meter):
    def __init__(self,spent=0.):
        super().__init__()
        self.spent = spent
        self.start -= spent

    def snapshot(self):
        return dict(elapsed_s=time.perf_counter()-self.start,cpu_s=time.process_time()-self.cpu,
                    lp_s=self.lp,peak_mib=self.report()["peak_mib"])


class Partition(Journal):
    """Same on-disk record format, own registration and capacity gate. Never patch the old package."""
    def __init__(self,path,reg,stage,index,seed,meter,create=False,anchor=None,recovery=False):
        self.p = parameters(reg,stage,index,seed)
        self.pin,self.root,self.meter = digest(self.p),path,meter
        self.count = self.p["n"]//self.p["block"]
        self.heads,self.size,self.writable,self.cache = [],0,create,None
        meter.guard(self.p,0)
        if create:
            path.mkdir(exist_ok=False)
        require(path.is_dir() and path.resolve()==path,"case directory")
        names,marks = [],[]
        self.missing_mark = False
        for f in path.iterdir():
            require(f.is_file() and not f.is_symlink(),"unexpected case object")
            if f.name.startswith(".pending-"):
                self.size += f.stat().st_size
            elif f.name.endswith(".anchor"):
                marks.append(f.name)
            else:
                names.append(f.name)
        names.sort()
        require(sorted(marks)==[f"{i:06d}.anchor" for i in range(len(marks))]
                and (len(marks)==len(names) or (recovery and len(marks)+1==len(names))),
                "missing checkpoint receipt")
        require(len(names)<=2*self.count+3 and
                names==[self.path(k).name for k in range(len(names))],"missing or extra case step")
        for i in range(len(names)):
            self.size += self.path(i).stat().st_size
            self.heads.append(self._read(i)["sha256"])
            if i<len(marks):
                mark = self.root/f"{i:06d}.anchor"
                require(mark.stat().st_size<=512 and mark.read_bytes()==self.marker(i),"checkpoint mismatch")
                self.size += mark.stat().st_size
            else:
                self.missing_mark = True
            meter.guard(self.p,self.size)
        if self.heads:
            require(same(self.get(0),self.p),"case identity")
        if anchor is not None:
            require(anchor==self.head,"checkpoint anchor")

    def get(self,i):
        if i!=self.count+1:
            return super().get(i)
        # Immutable settings. Decompress the complete B-row allocation only once.
        if self.cache is None:
            self.cache = super().get(i)
        return self.cache

    def marker(self,i):
        return canonical(dict(seq=i,head=self.heads[i],plan=self.pin,disclaimer=NOTICE))

    def mark(self):
        i = len(self.heads)-1
        raw = self.marker(i)
        self.meter.guard(self.p,self.size+len(raw))
        store(self.root/f"{i:06d}.anchor",raw)
        self.size += len(raw)
        self.missing_mark = False

    def append(self,data):
        super().append(data)
        self.mark()


def finish(j):
    last = j.get(2*j.count+1)
    schedules = last["schedules"]
    bounds = {k:-(-v//SCALE) for k,v in last["total_ticks"].items()}
    return dict(schedules=schedules,bounds=bounds,prefix=select(schedules,bounds,True),
                final=select(schedules,bounds,False),status="FEASIBLE")


def execute(j,limit=None):
    old = len(j.heads)
    while not j.complete and (limit is None or len(j.heads)-old<limit):
        j.meter.guard(j.p,j.size)
        i = len(j.heads)
        if i==0:
            part = j.p
        elif i<=j.count:
            part = pipeline.first(j,i)
        elif i==j.count+1:
            part = pipeline.pricing(j)
        elif i<=2*j.count+1:
            part = pipeline.second(j,i)
        else:
            part = finish(j)
        j.append(part)
    j.meter.guard(j.p,j.size)


def replay(j):
    """Replay the committed prefix, including every raw solver digest and the LP proof."""
    for i in range(1,len(j.heads)):
        j.meter.guard(j.p,j.size)
        if i<=j.count:
            row = pipeline.first(j,i)
        elif i==j.count+1:
            row = pipeline.pricing(j)
        elif i<=2*j.count+1:
            row = pipeline.second(j,i)
        else:
            row = finish(j)
        require(same(row,j.get(i)),"algorithm replay differs")
    j.meter.guard(j.p,j.size)


def reference(j):
    with NamedTemporaryFile(dir=j.root,prefix=".pending-v0-") as output:
        return _benchmark(j,output)


def _benchmark(j,output):
    # Separate wall-clock: generation, input fingerprints, solver, commitment, bound, comparison.
    t = time.perf_counter()
    used = [0]*4
    total = 0
    price = j.get(j.count+1)["settings"][0]["prices"]["v0"]
    width = j.p["block"]
    for i in range(1,j.count+1):
        j.meter.guard(j.p,j.size)
        a = j.get(i)
        d = stream.build_block((i-1)*width,width,j.p["seed"],50)[0]
        b = Block.load(d)
        eligibility(d,b)
        require(fingerprint(d)==a["fingerprint"],"baseline inputs")
        ix,raw,v,diag = solve(d,b,minus(cap(i*width),used))
        require(fingerprint(d)==a["fingerprint"] and same(ix,a["picks"]) and
                same(raw,a["raw"]) and same(v,a["objective_k"]) and same(diag,a["solver"]),"v0 reproduction")
        used = add(used,b.use(ix))
        term = b.terms(price)
        total += term
        line = canonical(dict(picks=ix,used=used,term=term,solver=diag,objective_k=v,
                              fingerprint=a["fingerprint"]))
        j.meter.guard(j.p,j.size+output.tell()+len(line))
        output.write(line)
        output.flush()
        os.fsync(output.fileno())
        del b,d
    total += sum(x*y for x,y in zip(price,cap(j.p["n"])))
    require(total==j.get(2*j.count+1)["total_ticks"]["v0"],"v0 bound")
    size = output.tell()
    output.seek(0)
    built = time.perf_counter()
    ledger = dict(used=[0]*4,ticks=0,contacts=0,prefix_ok=True)
    for k in range(j.count):
        j.meter.guard(j.p,j.size+size)
        row = json.loads(output.readline())
        d = stream.build_block(k*width,width,j.p["seed"],50)[0]
        require(fingerprint(d)==row["fingerprint"],"v0 snapshot mismatch")
        terms,_,selected = inspect_edges(d,dict.fromkeys(PRICES,price),j.get(1)["raw"],
                                       dict(v0=row["picks"],pooled=[],free=[]))
        require(terms["v0"]==row["term"],"v0 old terms")
        charge(ledger,row["picks"],selected,cap((k+1)*width),(k+1)*width)
        require(ledger["used"]==row["used"],"v0 ledger")
        del d,selected
    require(same(ledger,j.get(2*j.count+1)["schedules"]["v0"]),"v0 audit")
    return dict(v0_build_s=built-t,v0_check_s=time.perf_counter()-built,
                v0_s=time.perf_counter()-t,v0_temp_bytes=size)


def verify(j,partial=False):
    require(partial or j.complete,"unfinished case")
    last = len(j.heads)-1
    if last<1:
        return None
    width,n = j.p["block"],j.p["n"]
    base = j.get(1)["raw"]
    settings = None
    if last>j.count:
        alloc = j.get(j.count+1)
        groups = [j.get(t)["columns"] for t in range(1,j.count+1)]
        ends = [t*width for t in range(1,j.count+1)]
        require(set(alloc)=={"settings","proof"} and same(alloc["settings"],
                pipeline.reconstruct(groups,ends,prices(base),alloc["proof"])),"LP certificate")
        del groups
        settings = alloc["settings"]
        validate_master(j,settings,base)
    books = {k:dict(used=[0]*4,ticks=0,contacts=0,prefix_ok=True) for k in SCHEDULES}
    sums = dict.fromkeys(PRICES,0)
    free_max,violating = [0]*4,0
    search = {k:[0,0,0,0] for k in SCHEDULES}
    stopped = []
    edges = 0
    for i in range(1,min(last,j.count)+1):
        j.meter.guard(j.p,j.size)
        start,end = (i-1)*width,i*width
        a = j.get(i)
        diag = a.pop("solver")
        check_first(a,start,width)
        idx = i+j.count+1
        b = j.get(idx) if idx<=last else None
        picks = dict(v0=a["picks"],pooled=[],free=[])
        if b is not None:
            require(set(b)==set("start size edges picks terms total_ticks schedules old_terms_k solver".split())
                    and set(b["picks"])==set(b["solver"])=={"pooled","free"}
                    and all(same(a[k],b[k]) for k in ("start","size","edges")),"block order")
            picks.update(b["picks"])
        d = stream.build_block(start,width,j.p["seed"],50)[0]
        require(fingerprint(d)==a["fingerprint"] and same(a["edges"],len(d["id"])),"data identity")
        table = Block.load(d)
        eligibility(d,table)
        for name in (("v0","pooled","free") if b is not None else ("v0",)):
            target = cap(end) if name=="v0" else settings[i-1]["targets"][name]
            available = minus(target,books[name]["used"])
            number = pipeline.count(d,table,available)
            declared = diag if name=="v0" else b["solver"][name]
            expected = pipeline.status(number)
            code = declared["search_code"]
            require(all(same(declared[k],v) for k,v in expected.items()) and
                    same(declared["eligible_positive"],number) and
                    bool(picks[name])==bool(number) and
                    (type(code) is int and code in (0,1,2) if number else code is None)
                    and type(declared["iterations"]) is int and 0<=declared["iterations"]<=25
                    and len(declared["response_sha256"])==64,"declared status")
            require(len(declared["raw_prices"])==4 and all(type(x) is float and math.isfinite(x)
                    and x>=0 for x in declared["raw_prices"]),"local prices")
            search[name][code if number else 3]+=1
            if code in (1,2):
                stopped.append([i,name,code,declared["iterations"]])
        require(same(a["raw"],diag["raw_prices"]),"baseline prices")
        pipeline.incumbent(a["columns"],table,a["picks"],a["objective_k"])
        pipeline.check_columns(d,table,base,a["raw"],a["picks"],a["columns"])
        del table
        edges += a["edges"]
        pp = settings[i-1]["prices"] if settings else dict.fromkeys(PRICES,[0]*4)
        residual,old,selected = inspect_edges(d,pp,base,picks)
        del d
        require(same(a["objective_k"],math.fsum(selected[x][-1] for x in picks["v0"])),"v0 objective")
        charge(books["v0"],picks["v0"],selected,cap(end),end)
        require(a["used"]==books["v0"]["used"],"v0 charges")
        if b is not None:
            close(b["old_terms_k"],old)
            for k in ("pooled","free"):
                charge(books[k],picks[k],selected,settings[i-1]["targets"][k],end)
            over = minus(books["free"]["used"],cap(end))
            violating += int(max(over)>0)
            free_max = [max(x,y) for x,y in zip(free_max,over)]
            for k in PRICES:
                sums[k] += residual[k]+sum(x*(u-v) for x,u,v in zip(pp[k],cap(end),cap(start)))
            require(same(b["terms"],residual) and same(b["total_ticks"],sums)
                    and same(books,b["schedules"]),"integer reconciliation")
        del selected
    j.meter.guard(j.p,j.size)
    if not j.complete:
        return None
    upper = {k:(sums[k]+SCALE-1)//SCALE for k in PRICES}
    def choose(prefix):
        names = [k for k in SCHEDULES if not prefix or books[k]["prefix_ok"]]
        best = max(names,key=lambda k:books[k]["ticks"])
        valid = PRICES if prefix else PRICES[:2]
        require(min(sums[k] for k in valid)>=books[best]["ticks"],"certificate contradiction")
        u,l = min(upper[k] for k in valid),books[best]["lower_vnd"]
        return dict(winner=best,upper_vnd=u,lower_vnd=l,gap_vnd=u-l)
    P,F = choose(True),choose(False)
    require(same(j.get(last),dict(schedules=books,bounds=upper,prefix=P,final=F,status="FEASIBLE")),
            "false summary")
    L = {k:a["lower_vnd"] for k,a in books.items()}
    g0,g1 = upper["v0"]-L["v0"],upper["nested"]-L["pooled"]
    require(g0>=0 and g1>=0,"negative raw gap")
    return dict(g0=g0,g1=g1,hit=g0>0 and 5*g1<=4*g0 and L["pooled"]>=L["v0"],
                edges=edges,lower=L,upper=upper,prefix=P,final=F,
                relative={k:r["gap_vnd"]/r["lower_vnd"] if r["lower_vnd"] else None
                          for k,r in (("prefix",P),("final",F))},
                tighten=[upper["v0"]-upper[k] for k in ("nested","shared")],
                gain=[L[k]-L["v0"] for k in ("pooled","free")],
                free_max=free_max,free_blocks=violating,search_codes=search,stopped=stopped,
                slack={k:minus(cap(n),a["used"]) for k,a in books.items()},
                loss=[max(0,F["lower_vnd"]-P["upper_vnd"]),F["upper_vnd"]-P["lower_vnd"]])
