"""Small independent integer instances, adversarial trace/score and tie tests."""
from copy import deepcopy
from io import BytesIO
from itertools import product
import unittest
from zipfile import ZipFile

from . import DAYS, DELTAS, POLICIES
from .audit import (build_plans, check_one, check_zip, decode, one, read_panel, verify_plans)
from .oracle import (HISTORY, STAFF, accumulated, argmin_convex, convex_rank, counts, cumulative,
                     curves, cut, fixed, nearest, shifted, solve)
from .replay import day_input, replay
from .report import critical, optimal_intervals


def brute_hour(demand, staff, unit):
    """Allocate each indivisible flexible unit to one of three skills, or leave it idle."""
    cap = unit*staff[3]
    value = 0
    for allocation in product(range(cap+1), repeat=3):
        if sum(allocation) <= cap:
            value = max(value,sum(min(demand[g],unit*staff[g]+allocation[g]) for g in range(3)))
    return value


def tiny_search(staff, history, unit):
    schedules = list(product((0,1),repeat=len(staff)))
    target = fixed(staff)
    points = {}
    for s in schedules:
        vector = counts(staff,s)
        path = []
        for delta in DELTAS:
            hours = [[0]*3 for _ in range(10)]
            for k,hist in enumerate(history):
                for i,minute in enumerate(hist):
                    hours[max(0,min(i+delta,9))][k] += minute
            value = 0
            for h,demand in enumerate(hours):
                live = [0]*4
                for skill,x in zip(staff,s):
                    if 4*x <= h < 4*x+6:
                        live[skill] += 1
                value += brute_hour(demand, live, unit)
            path.append(value)
        points[s] = vector,tuple(path)
    peaks = tuple(max(y[j] for x,y in points.values()) for j in range(5))
    def key(s):
        vector,values = points[s]
        losses = [a-b for a,b in zip(peaks,values)]
        return max(losses),sum(losses),sum(x!=y for x,y in zip(s,target)),vector,s
    return points,peaks,min(map(key,schedules))


class Math(unittest.TestCase):
    def test_units_and_clipping(self):
        for d in DELTAS:
            self.assertEqual(tuple(shifted(HISTORY,d)),cumulative(HISTORY,d))
        self.assertEqual(shifted(HISTORY,-2)[0][0], 7680*15)
        self.assertEqual(shifted(HISTORY,2)[9][1], 7776*39)
        self.assertEqual(sum(map(sum,HISTORY)), 2203200)
        with self.assertRaises(ValueError):
            shifted(HISTORY,True)

    def test_cut_equals_integer_flow_for_every_small_hour(self):
        for d in product(range(4),repeat=3):
            for specialists in product(range(2),repeat=3):
                for f in (0,1,2):
                    value = sum(d)-max(0, cut(d,specialists,1)-f)
                    self.assertEqual(value,brute_hour(d,specialists+(f,),1))

    def test_curve_including_flat_sections(self):
        self.assertEqual(accumulated([0,7,4,4,1],4,2), [16,9,3,1,0])
        self.assertEqual(argmin_convex(lambda n: max(0,3-n,n-6),12),3)

    def test_tiny_exhaustive_including_assignment(self):
        for staff,seedless in [((),0),((3,0,1,2),3),((3,1,3,1,0),5),((0,0,3,1,2,3),4)]:
            history = tuple(tuple((g*h+2*h+g)%seedless if seedless else 0 for h in range(10))
                            for g in range(3))
            points,peaks,winner = tiny_search(staff,history,2)
            totals = tuple(staff.count(k) for k in range(4))
            self.assertEqual(dict(curves(history,totals,2)),dict(points.values()))
            ans = solve(staff,history,2)
            self.assertEqual((ans["optimum"],ans["balanced"],ans["rank"]),
                             (peaks,winner[3],winner[:3]))
            self.assertEqual(nearest(staff,ans["balanced"]),winner[-1])
            self.assertEqual(convex_rank(staff,history,2),(peaks,winner[3],winner[:3]))

    def test_minimal_edits_and_lex_for_every_count(self):
        staff = (1,0,1,3,2,0,1,0)
        source = fixed(staff)
        opt = {}
        for plan in product((0,1),repeat=len(staff)):
            v = counts(staff,plan)
            k = sum(a!=b for a,b in zip(source,plan)),plan
            opt[v] = min(k,opt.get(v,k))
        for v,expected in opt.items():
            self.assertEqual(nearest(staff,v),expected[1])

    def test_three_strategy_weight_envelope_and_ties(self):
        from fractions import Fraction
        values = {"a":(0,40),"b":(7,28),"c":(10,0),"d":(6,24),"e":(7,28)}
        spans = optimal_intervals(values)
        self.assertEqual(spans["b"], (Fraction(3,10),Fraction(7,10)))
        self.assertEqual(spans["b"],spans["e"])
        self.assertIsNone(spans["d"])
        self.assertEqual(spans["a"],(0,Fraction(3,10)))
        self.assertEqual(spans["c"],(Fraction(7,10),1))

    def test_t_critical_and_scoring_type(self):
        self.assertAlmostEqual(critical(),2.093024054408263,11)
        with self.assertRaisesRegex(ValueError,"duplicate"):
            decode(b'{"a": 1, "a": 0}')
        with self.assertRaisesRegex(ValueError,"malformed"):
            decode(b'{"a": NaN}')


class PlanAndData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid = solve()
        cls.plans = build_plans(cls.grid,cls.grid["nominal"][0])

    def test_priority_counts(self):
        self.assertEqual(self.grid["vectors"],104976)
        self.assertEqual(self.grid["balanced"],(3,8,8,8))
        self.assertEqual(self.grid["rank"],(155520,530064,7))
        self.assertEqual(self.grid["frontier"],(656,600,84))
        self.assertEqual(len(self.grid["nominal"]),392)
        with self.assertRaisesRegex(ValueError,"nominal"):
            build_plans(self.grid,self.grid["fixed"])

    def test_valid_but_later_vector_and_worker_swap(self):
        verify_plans(self.grid,self.plans)
        for field in ("shift","vector","survivors","units","history","type"):
            changed = deepcopy(self.plans)
            slot = changed["policies"]["balanced"]
            if field == "shift":
                slot["shifts"][1],slot["shifts"][25] = slot["shifts"][25],slot["shifts"][1]
                self.assertEqual(counts(STAFF,slot["shifts"]),self.grid["balanced"])
            if field == "vector":
                other = self.grid["candidates"][-1]
                slot.update(early_counts=list(other),shifts=list(nearest(STAFF,other)))
                self.assertEqual(slot["coverage_units"],list(self.grid["coverage"][other]))
            if field == "survivors":
                changed["survivors"][2] -= 1
            if field == "units":
                slot["regret_units"][1] += 1
            if field == "history":
                changed["history_units"][0][9] += 1
            if field == "type":
                slot["shifts"][1] = False
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_plans(self.grid,changed)

    def test_one_old_day_independently_and_trace_mutations(self):
        data,u = day_input(2201,0)
        solution = one(self.plans,(0,2201,"fixed"),data,u)
        original,row = solution
        self.assertEqual(row["input_sha256"],"15a7c1dc231ddce8d123c114ce753f97918ae582c19d2af38dfec6c8cf119998")
        self.assertEqual(row["trace_sha256"],"7b2c3a74dfe7610d3a4b2fea027339c643242684f158e202f1348b01800aeded")
        self.assertEqual([row[k] for k in ("on_time","late_completed","backlog","p95_wait_min")],
                         [579,27,144,128.])
        good = {k:str(v) for k,v in row.items()}
        check_one(original,good,solution)
        for key in ("backlog","p95_wait_min","trace_sha256","on_time","late_completed"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_one(original,good|{key:"0"},solution)
        for token in ("queue","rework","order","shift","position"):
            envelope = deepcopy(original)
            trace = envelope["trace"]
            if token in ("queue","rework"):
                trace[token].pop()
            if token == "order":
                trace["rows"][0],trace["rows"][1] = trace["rows"][1],trace["rows"][0]
            if token == "shift":
                envelope["shifts"][0] ^= 1
            if token == "position":
                envelope["delta"] = 1
            with self.subTest(token=token), self.assertRaises(ValueError):
                check_one(envelope,good,solution)

    def test_missing_and_reordered_evidence(self):
        with self.assertRaises(ValueError):
            read_panel(b"seed,policy\n2201,x\n")
        with ZipFile(BytesIO(),"w") as z:
            names = [f"{d}/{s}/{k}.json" for s in DAYS for d in DELTAS for k in POLICIES]
            for name in names[::-1]:
                z.writestr(name,b"{}")
            with self.assertRaises(ValueError):
                check_zip(z)


class Dispatch(unittest.TestCase):
    @staticmethod
    def run_day(jobs,staff,shifts,repeats=(),delay=12,threshold=120):
        data = dict(jobs=[dict(id=i,release=r,due=due,minutes=m,skill=k)
                          for i,(r,due,m,k) in enumerate(jobs)],staff=staff,
                    rework_delay=delay,long_wait=threshold)
        queries = []
        def reveal(i):
            queries.append(i)
            return i in repeats
        trace,stats = replay(data,shifts,reveal)
        return trace,stats,queries

    def test_open_on_first_completion_odd_durations_and_equality(self):
        trace,row,queries = self.run_day([(0,29,11,0)],[3],[0],{0})
        self.assertEqual([(r["start"],r["end"]) for r in trace["rows"]],[(0,11),(23,29)])
        self.assertEqual(queries,[0])
        self.assertEqual([row[k] for k in ("repeat_done","on_time","service_min","p50_wait_min")],
                         [1,1,17,0.])

    def test_rework_after_close_is_backlog_not_late(self):
        trace,row,queries = self.run_day([(569,600,31,0)],[3],[1],{0})
        self.assertEqual(trace["queue"],[0])
        self.assertEqual(queries,[0])
        self.assertEqual([row[k] for k in ("backlog","repeat_done","late_completed","p95_wait_min")],
                         [1,0,0,0.])

    def test_fit_busy_end_and_unstarted_jobs_never_reveal(self):
        trace,row,queries = self.run_day([(350,351,11,0),(350,360,10,0)],[0],[0],{0})
        self.assertEqual(queries,[1])
        self.assertEqual(trace["rows"][0]["end"],360)
        self.assertEqual(row["on_time"],1)
        self.assertEqual(row["p50_wait_min"],125.)
        self.assertEqual(row["long_wait_count"],1)

    def test_wait_threshold_is_strict(self):
        _,stats,_ = self.run_day([(0,120,120,0),(0,130,10,0)],[0],[0])
        self.assertEqual(stats["on_time"],2)
        self.assertEqual(stats["long_wait_count"],0)

    def test_specialist_preferred_and_job_tie_by_id(self):
        trace,_,_ = self.run_day([(0,5,5,0),(0,5,5,0)],[3,0],[0,0])
        self.assertEqual([(r["id"],r["staff"]) for r in trace["rows"]],[(0,1),(1,0)])

    def test_equal_coverage_across_all_shifts_different_edf(self):
        staff = (0,3)
        hist = ((60,0,0,0,0,0,0,60,0,0),(0,)*10,(0,)*10)
        cover = dict(curves(hist,(1,0,0,1),60))
        a,b = (0,1),(1,0)
        self.assertEqual(cover[counts(staff,a)], cover[counts(staff,b)])
        jobs = [(0,30,20,1),(240,260,20,0)]
        self.assertEqual(self.run_day(jobs,staff,a)[1]["on_time"],1)
        self.assertEqual(self.run_day(jobs,staff,b)[1]["on_time"],2)

    def test_later_job_and_its_label_cannot_change_prefix(self):
        first = [(5,45,25,0),(10,24,14,0)]
        a = self.run_day(first,[3],[0])[0]
        b = self.run_day(first+[(60,70,10,0)],[3],[0],{2})[0]
        self.assertEqual(a["rows"],[r for r in b["rows"] if r["start"] < 60])


if __name__ == "__main__":
    unittest.main()
