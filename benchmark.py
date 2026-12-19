"""Times serial and parallel (1,2,4,8 workers), 5 runs each, median.  Input is read
once (not timed); every run times ONLY the processing phase.
usage: python3 benchmark.py input.csv  -> results.json"""
import sys, json, statistics, subprocess, os
import time
from pdc_common import load_input
from serial import process_serial
from parallel import process_parallel

RUNS = 5
data = load_input(sys.argv[1])
N = len(data[0])
res = {"N": N, "runs": RUNS, "cpu": "", "cores": os.cpu_count(), "serial": {}, "parallel": {}}
for line in subprocess.run(["lscpu"], capture_output=True, text=True).stdout.splitlines():
    if line.startswith("Model name"): res["cpu"] = line.split(":", 1)[1].strip()
    if line.startswith("CPU(s):"): res["lscpu_cores"] = int(line.split(":")[1])

def timed(fn, *a):
    ph = {}
    t = time.perf_counter(); r = fn(*a, ph); el = time.perf_counter() - t
    return el, ph, r

process_serial(data)                       # warm-up (not recorded)
ref = None; times = []; phs = []
for _ in range(RUNS):
    el, ph, r = timed(process_serial, data); times.append(el); phs.append(ph); ref = ref or r
res["serial"] = {"times": times, "median": statistics.median(times),
                 "phases": {k: statistics.median(p[k] for p in phs) for k in phs[0]}}
print("serial", res["serial"]["median"], flush=True)
for p in (1, 2, 4, 8):
    times = []; phs = []; same = True
    for _ in range(RUNS):
        el, ph, r = timed(process_parallel, data, p); times.append(el); phs.append(ph)
        same &= (r["gpa"] == ref["gpa"] and r["counts"] == ref["counts"] and
                 all(r["ranked"][c][1:] == ref["ranked"][c][1:] for c in range(1, 21)))
    med = statistics.median(times)
    res["parallel"][str(p)] = {"times": times, "median": med,
        "speedup": res["serial"]["median"] / med, "efficiency": res["serial"]["median"] / med / p,
        "identical_in_memory": bool(same),
        "phases": {k: statistics.median(q[k] for q in phs) for k in phs[0]}}
    print(p, med, res["parallel"][str(p)]["speedup"], same, flush=True)
json.dump(res, open("results.json", "w"), indent=2)
