"""SERIAL reference version: one process, one thread."""
import sys, time
from pdc_common import *


def process_serial(data, phases=None):
    t0 = time.perf_counter()
    S = num_students(data)
    N = len(data[0])
    packed, counts = accumulate(data, 0, N, S)           # step 1: per-record
    t1 = time.perf_counter()
    gpa, by_class = decode_range([packed[1:]], 1)        # step 2: per-student GPA
    t2 = time.perf_counter()
    ranked = {}
    for cl in range(1, NCLASSES + 1):                    # step 3: rank per class
        s, g = by_class[cl]
        ranked[cl] = rank_class(cl, s, g)
    t3 = time.perf_counter()
    if phases is not None:
        phases.update(accumulate=t1 - t0, gpa=t2 - t1, rank=t3 - t2)
    return {"gpa": gpa, "ranked": ranked, "counts": counts}


if __name__ == "__main__":
    inp, out = sys.argv[1], sys.argv[2]
    data = load_input(inp)
    t = time.perf_counter()                 # timer starts AFTER input is in memory
    res = process_serial(data)
    el = time.perf_counter() - t            # timer stops BEFORE writing files
    print("PROCESS_TIME=%.4f" % el)
    write_outputs(res, out)
