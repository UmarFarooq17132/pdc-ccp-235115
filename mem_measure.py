"""Peak memory of the WHOLE program (all processes). Polls psutil every 20 ms.
Reports sum of RSS (over-counts shared fork pages) and sum of PSS (fair share).
usage: python3 mem_measure.py input.csv   -> memory.json"""
import subprocess, sys, time, json, psutil
def run(cmd):
    pr = subprocess.Popen(cmd, stdout=subprocess.DEVNULL); ps = psutil.Process(pr.pid)
    peak_rss = peak_pss = 0
    while pr.poll() is None:
        rss = pss = 0
        for q in [ps] + ps.children(recursive=True):
            try:
                rss += q.memory_info().rss; pss += q.memory_full_info().pss
            except (psutil.NoSuchProcess, psutil.AccessDenied): pass
        peak_rss = max(peak_rss, rss); peak_pss = max(peak_pss, pss); time.sleep(0.02)
    return peak_rss / 2**20, peak_pss / 2**20
out = {}
inp = sys.argv[1]
out["serial"] = run([sys.executable, "serial.py", inp, "/tmp/m_s"])
for p in (1, 2, 4, 8):
    out[str(p)] = run([sys.executable, "parallel.py", inp, "/tmp/m_p%d" % p, str(p)])
    print(p, out[str(p)], flush=True)
print("serial", out["serial"])
json.dump({k: {"rss_mb": v[0], "pss_mb": v[1]} for k, v in out.items()}, open("memory.json", "w"), indent=2)
