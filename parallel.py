"""PARALLEL version: Python multiprocessing (processes, because of the GIL).

Pipeline (barriers between phases = the dependencies):
  A  per-record work, p record-chunks in parallel  -> partial packed arrays + counts
     ---- barrier: a GPA needs all 5 records of a student ----
  B  parent: sum the p small count tables, slice partial arrays by student range
  C  per-student GPA, p student-ranges in parallel (workers also add the partials)
     ---- barrier: ranking needs every GPA of a class ----
  D  rank each of the 20 classes (20 independent tasks)
"""
import sys, time
import multiprocessing as mp
from pdc_common import *

_DATA = None   # inherited by forked workers (copy-on-write, no pickling of input)


def _acc_task(a):
    lo, hi, S = a
    return accumulate(_DATA, lo, hi, S)


def _gpa_task(a):
    lo, slices = a
    return decode_range(slices, lo)


def _rank_task(a):
    return rank_class(*a)


def _bounds(n, p, base=0):
    step, extra, out, pos = n // p, n % p, [], base
    for i in range(p):
        e = pos + step + (1 if i < extra else 0)
        out.append((pos, e)); pos = e
    return out


def process_parallel(data, p, phases=None):
    global _DATA
    _DATA = data
    t0 = time.perf_counter()
    S = num_students(data); N = len(data[0])
    pool = mp.get_context("fork").Pool(p)                  # start-up counted
    try:
        parts = pool.map(_acc_task, [(lo, hi, S) for lo, hi in _bounds(N, p)], chunksize=1)
        t1 = time.perf_counter()
        counts = [0] * (NCOURSES * 9)
        for _, c in parts:
            counts = list(map(int.__add__, counts, c))
        pk = [x[0] for x in parts]
        tasks = [(lo, [a[lo:hi] for a in pk]) for lo, hi in _bounds(S, p, 1)]
        t2 = time.perf_counter()
        outs = pool.map(_gpa_task, tasks, chunksize=1)
        gpa = array.array('H'); master = {}
        for g, byc in outs:
            gpa.extend(g); merge_classes(master, byc)
        t3 = time.perf_counter()
        ranked_l = pool.map(_rank_task, [(cl, *master[cl]) for cl in range(1, NCLASSES + 1)],
                            chunksize=1)
        ranked = {r[0]: r for r in ranked_l}
        t4 = time.perf_counter()
    finally:
        pool.close(); pool.join()
    t5 = time.perf_counter()
    if phases is not None:
        phases.update(accumulate=t1 - t0, merge_prep=t2 - t1, gpa=t3 - t2,
                      rank=t4 - t3, shutdown=t5 - t4)
    return {"gpa": gpa, "ranked": ranked, "counts": counts}


if __name__ == "__main__":
    inp, out, p = sys.argv[1], sys.argv[2], int(sys.argv[3])
    data = load_input(inp)
    t = time.perf_counter()
    res = process_parallel(data, p)
    el = time.perf_counter() - t
    print("PROCESS_TIME=%.4f" % el)
    write_outputs(res, out)
