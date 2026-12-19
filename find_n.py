"""Applies the SIZE RULE: start N=(d+1)*200000 (d=5 -> 1,200,000); while serial
processing time < 2 s, N += 1,000,000.  Prints the final N."""
import subprocess, sys, statistics
N = 1_200_000
while True:
    subprocess.run([sys.executable, "generate.py", str(N), "input.csv"], check=True, stdout=subprocess.DEVNULL)
    ts = []
    for _ in range(3):
        o = subprocess.run([sys.executable, "serial.py", "input.csv", "out_serial"], capture_output=True, text=True, check=True).stdout
        ts.append(float(o.split("PROCESS_TIME=")[1].split()[0]))
    t = statistics.median(ts)
    print("N=%d serial=%.3fs" % (N, t), flush=True)
    if t >= 2.0:
        break
    N += 1_000_000
print("FINAL_N=%d" % N)
open("final_n.txt", "w").write(str(N))
