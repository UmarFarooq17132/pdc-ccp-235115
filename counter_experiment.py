"""Conflict 'shared results vs locks': compare (a) one SHARED counter array guarded
by a multiprocessing.Lock (update per record) with (b) PRIVATE per-worker counters
merged at the end (what parallel.py does).  Same 400,000 records, p=4 workers."""
import sys, time, json, multiprocessing as mp
from pdc_common import *
from parallel import _bounds
M = 400_000; P = 4
data = load_input(sys.argv[1]); _D = data
shared = None; lock = None
def init(a, l):
    global shared, lock; shared, lock = a, l
def locked(a):
    lo, hi = a; sid, cls, crs, cr, mk = _D
    for c, m in zip(crs[lo:hi], mk[lo:hi]):
        with lock: shared[c * 9 + GI[m]] += 1
def private(a):
    lo, hi = a; sid, cls, crs, cr, mk = _D
    cnt = [0] * 360
    for c, m in zip(crs[lo:hi], mk[lo:hi]): cnt[c * 9 + GI[m]] += 1
    return cnt
ctx = mp.get_context("fork"); r = {}
arr = ctx.Array('q', 360, lock=False); lk = ctx.Lock()
t = time.perf_counter()
with ctx.Pool(P, initializer=init, initargs=(arr, lk)) as pool: pool.map(locked, _bounds(M, P), chunksize=1)
r["shared_lock_s"] = time.perf_counter() - t
t = time.perf_counter()
with ctx.Pool(P) as pool:
    parts = pool.map(private, _bounds(M, P), chunksize=1)
tot = [sum(x) for x in zip(*parts)]
r["private_merge_s"] = time.perf_counter() - t
r["same_result"] = list(arr) == tot
r["slowdown"] = r["shared_lock_s"] / r["private_merge_s"]
print(r); json.dump(r, open("counters.json", "w"), indent=2)
