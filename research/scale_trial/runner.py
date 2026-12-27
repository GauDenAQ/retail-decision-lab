"""Append-only ordered batch. A stage cannot inherit statistical success from another."""
from contextlib import contextmanager
from pathlib import Path
import os
import time

from . import NOTICE,ZERO,require,digest,same,store,canonical
from . import registration as reg
from .kernel import Partition,Budget,execute,verify,reference,replay
from research.stream_scale.journal import peak_mib


@contextmanager
def exclusive(root):
    root.mkdir(exist_ok=True)
    require(root.resolve()==root,"linked workspace")
    lock = root/"writer.lock"
    require(not lock.is_symlink(),"writer path")
    with lock.open("a+b") as f:
        if not f.tell():
            f.write(b".")
            f.flush()
        f.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


class State:
    def __init__(self,p):
        self.p = p
        self.stage = None
        self.mode = "NEW"
        self.runs = {s:[] for s in reg.STAGES}
        self.git = None
        self.primary = None
        self.spent = 0.
        self.anchor = ZERO
        self.failed = None
        self.attempts = 0

    def apply(self,e):
        stage,kind,i,d = e["stage"],e["kind"],e["index"],e["data"]
        require(stage in self.runs and type(i) is int and i==len(self.runs[stage]),"sequence")
        count = self.p["stages"][stage]["count"]
        require(self.mode!="FAILED","failed batch is terminal")
        if kind=="GATE":
            require(self.mode in ("NEW","CHECKED") and i==0,"gate state")
            next_id = 0 if self.stage is None else reg.STAGES.index(self.stage)+1
            require(next_id<len(reg.STAGES) and reg.STAGES[next_id]==stage,"gate order")
            require(reg.hexid(d["review"]) and reg.hexid(d["commit"],40),"approval")
            require(self.git in (None,d["commit"]),"revision changed")
            self.git,self.stage,self.mode = d["commit"],stage,"READY"
            return
        require(stage==self.stage,"wrong stage")
        if kind=="FAIL":
            self.mode,self.failed = "FAILED",d
        elif kind=="OPEN":
            require(self.mode in ("READY","PAUSED") and i<count,"unexpected open")
            require(d==dict(attempt=self.attempts+1,checkpoint=self.anchor),"resume sequence")
            self.mode = "OPEN"
            self.attempts += 1
        elif kind=="PAUSE":
            require(self.mode=="OPEN" and d["spent"]>=self.spent,"pause")
            require(d["head"]==ZERO or reg.hexid(d["head"]),"bad checkpoint")
            self.mode,self.anchor,self.spent = "PAUSED",d["head"],d["spent"]
        elif kind=="DONE":
            cfg = self.p["stages"][stage]
            require(self.mode=="OPEN" and i<count and self.spent<=d["elapsed_s"]<=cfg["seconds"]
                    and d["attempts"]==self.attempts and d["steps"]==2*(cfg["n"]//cfg["block"])+3
                    and d["peak_mib"]<=cfg["memory_mib"] and d["bytes"]<=cfg["disk_mib"]*2**20,
                    "inconsistent receipt")
            r = d["metrics"]
            g0 = r["upper"]["v0"]-r["lower"]["v0"]
            g1 = r["upper"]["nested"]-r["lower"]["pooled"]
            hit = g0>0 and 5*g1<=4*g0 and r["lower"]["pooled"]>=r["lower"]["v0"]
            require(same((r["g0"],r["g1"],r["hit"]),(g0,g1,hit)) and min(g0,g1)>=0,"raw hit")
            self.runs[stage].append(d)
            self.mode = "FULL" if i+1==count else "READY"
            self.spent,self.anchor,self.attempts = 0.,ZERO,0
        elif kind=="VERIFY_OPEN":
            require(self.mode=="FULL" and i==count,"premature verification")
            self.mode="VERIFYING"
        elif kind=="CHECKED":
            require(self.mode=="VERIFYING" and i==count and len(d["timing"])==count,"incomplete stage")
            require(all(t["elapsed_s"]<=self.p["stages"][stage]["seconds"] and
                        t["peak_mib"]<=self.p["stages"][stage]["memory_mib"] for t in d["timing"]),
                    "verification over budget")
            if stage=="100k":
                self.primary = reg.decision([a["metrics"] for a in self.runs[stage]],self.p["dry"])
            require(same(d["primary"],self.primary),"false primary")
            self.mode = "CHECKED"
        else:
            raise ValueError("unknown transition")


class Batch:
    def __init__(self,root,p,pin,anchor=None):
        require(root.is_dir() and root.resolve()==root and digest(p)==pin,"root/registration")
        self.root,self.p,self.pin = root,p,pin
        self.head,self.history,self.state = ZERO,[],State(p)
        logs = sorted(root.glob("*.event"))
        for seq,path in enumerate(logs):
            require(path==self.path(seq),"missing batch event")
            obj = reg.read(path)
            head = obj.pop("sha256")
            require(set(obj)==set("seq prev registration stage index kind data time_ns disclaimer".split())
                    and same(obj["seq"],seq) and obj["prev"]==self.head and head==digest(obj)
                    and obj["registration"]==pin and obj["disclaimer"]==NOTICE,"batch event hash")
            self.state.apply(obj)
            self.history.append(obj)
            self.head = head
        if anchor is not None:
            require(anchor==self.head,"stale or missing ledger anchor")

    def path(self,n):
        return self.root/f"{n:05d}.event"

    def append(self,kind,data,stage=None):
        stage = stage or self.state.stage
        i = len(self.state.runs[stage])
        event = dict(seq=len(self.history),kind=kind,data=data,stage=stage,index=i,prev=self.head,
                     registration=self.pin,time_ns=time.time_ns(),disclaimer=NOTICE)
        head = digest(event)
        self.state.apply(event)
        store(self.path(event["seq"]),canonical(dict(**event,sha256=head)))
        self.head = head
        self.history.append(event)

    def status(self):
        st = self.state
        return dict(disclaimer=NOTICE,dry=self.p["dry"],registration=self.pin,head=self.head,
                    events=len(self.history),mode=st.mode,stage=st.stage,
                    completed={k:len(v) for k,v in st.runs.items()},
                    primary=st.primary,failure=st.failed,attempts=st.attempts)

    def approve(self,stage,commit,review):
        reg.verify(self.p,self.pin)
        if self.state.mode=="CHECKED":
            t = time.perf_counter()
            try:
                self.receipts()
            except Exception as exc:
                self.abort(exc,t)
                raise
        self.append("GATE",dict(commit=commit,review=review),stage)

    def receipts(self):
        """Structural replay across previously completed cases before opening a higher stage."""
        for stage,runs in self.state.runs.items():
            for i,row in enumerate(runs):
                root = self.root/f"{stage}_{i:02d}"
                from research.stream_scale.journal import load
                obj = load(root/"000000.json.gz")["data"]
                j = Partition(root,self.p,stage,i,obj["seed"],Budget(),anchor=row["head"])
                require(j.complete and row["bytes"]==j.size and row["plan"]==j.pin,"prior case drift")

    def case(self,i):
        return self.root/f"{self.state.stage}_{i:02d}"

    def abort(self,error,start):
        # Avoid leaking input, paths or seeds into the public report.
        self.append("FAIL",dict(error=type(error).__name__,
                                 reason=str(error)[:120] if type(error) is ValueError
                                 and str(error).isascii() and not any(ch.isdigit() for ch in str(error))
                                 else "inspect local error",
                                 elapsed_s=time.perf_counter()-start,peak_mib=peak_mib()))

    def recover(self,checkpoint):
        """A killed process left OPEN. Charge downtime conservatively and require its exact head."""
        if self.state.mode=="VERIFYING":
            self.append("FAIL",dict(error="VerificationInterrupted",reason="unknown verification time"))
            return
        require(self.state.mode=="OPEN","no unclosed attempt")
        st = self.state
        i = len(st.runs[st.stage])
        start = self.history[-1]["time_ns"]
        folder = self.case(i)
        steps = sorted(folder.glob("*.json.gz"))
        if steps:
            from research.stream_scale.journal import load
            actual = load(steps[-1])["sha256"]
        else:
            actual = ZERO
        require(actual==checkpoint,"recovery checkpoint not anchored")
        if st.anchor!=ZERO:
            from research.stream_scale.journal import load
            if not any(load(f)["sha256"]==st.anchor for f in reversed(steps)):
                self.append("FAIL",dict(error="Rollback",reason="prior checkpoint disappeared"))
                return
        dt = (time.time_ns()-start)/1e9
        require(dt>=0,"clock moved backwards")
        if st.spent+dt>self.p["stages"][st.stage]["seconds"]:
            self.append("FAIL",dict(error="RecoveryTimeExceeded",elapsed_s=st.spent+dt))
            return
        self.append("PAUSE",dict(head=actual,spent=st.spent+dt,reason="process_lost",
                                  cpu_s=None,peak_mib=None,lp_s=None))

    def batch(self,path=None,limit=30,steps=None):
        require(type(limit) is int and 1<=limit<=30 and
                (steps is None or type(steps) is int and steps>=1),"batch bounds")
        st = self.state
        require(st.mode in ("READY","PAUSED"),"batch not ready")
        for _ in range(limit):
            case_start = time.perf_counter()
            meter = Budget(st.spent)
            i = len(st.runs[st.stage])
            retry = st.mode=="PAUSED"
            self.append("OPEN",dict(attempt=st.attempts+1,checkpoint=st.anchor))
            j = None
            try:
                reg.verify(self.p,self.pin)
                seed = reg.seeds(self.p,path)[i]
                root = self.case(i)
                create = not retry or not root.exists()
                j = Partition(root,self.p,st.stage,i,seed,meter,create=create,
                              anchor=st.anchor if retry else None,recovery=retry)
                if retry:
                    verify(j,partial=True)
                    replay(j)
                    if j.missing_mark:
                        j.mark()
                    j.writable = True
                t = time.perf_counter()
                execute(j,steps)
                main_s = time.perf_counter()-t
                if not j.complete:
                    self.pause(j,meter,"checkpoint")
                    return
                a = time.perf_counter()
                # Reload from disk independently, without the planning cache.
                pinned = Partition(root,self.p,st.stage,i,seed,meter,anchor=j.head)
                metrics = verify(pinned)
                check_s = time.perf_counter()-a
                v0 = reference(pinned)
                reg.verify(self.p,self.pin)
                meter.guard(j.p,j.size)
                data = dict(head=j.head,plan=j.pin,steps=len(j.heads),bytes=j.size,metrics=metrics,
                            last_build_s=main_s,check_s=check_s,attempts=st.attempts,
                            **v0,**meter.snapshot())
            except KeyboardInterrupt:
                # os.link may have published a record before the in-memory head changed.
                # Keep OPEN and require the same explicit recovery as after a process loss.
                raise
            except Exception as exc:
                self.abort(exc,case_start)
                raise
            self.append("DONE",data)
            if st.mode=="FULL" or steps is not None:
                return

    def pause(self,j,meter,reason):
        info = meter.snapshot()
        info["spent"] = info.pop("elapsed_s")
        self.append("PAUSE",dict(head=j.head,reason=reason,**info))

    def certify(self,path=None):
        st = self.state
        require(st.mode=="FULL","stage must be full")
        start = time.perf_counter()
        times = []
        self.append("VERIFY_OPEN",{})
        try:
            reg.verify(self.p,self.pin)
            seeds = reg.seeds(self.p,path)
            for i,receipt in enumerate(st.runs[st.stage]):
                meter = Budget(receipt["elapsed_s"])
                j = Partition(self.case(i),self.p,st.stage,i,seeds[i],meter,anchor=receipt["head"])
                require(j.pin==receipt["plan"] and j.size==receipt["bytes"] and
                        len(j.heads)==receipt["steps"] and same(verify(j),receipt["metrics"]),
                        "receipt mismatch")
                before = time.perf_counter()
                replay(j)
                meter.guard(j.p,j.size)
                info = meter.snapshot()
                info["replay_s"] = time.perf_counter()-before
                info["recheck_s"] = info["elapsed_s"]-receipt["elapsed_s"]
                times.append(info)
            reg.verify(self.p,self.pin)
            primary = (reg.decision([r["metrics"] for r in st.runs[st.stage]],self.p["dry"])
                       if st.stage=="100k" else st.primary)
        except (Exception,KeyboardInterrupt) as exc:
            self.abort(exc,start)
            raise
        self.append("CHECKED",dict(timing=times,primary=primary))
