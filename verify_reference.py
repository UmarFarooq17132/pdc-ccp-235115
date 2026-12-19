"""INDEPENDENT naive reference (dicts + decimal ROUND_HALF_UP) used only to
cross-check the optimised serial code.  usage: python3 verify_reference.py input.csv outdir"""
import csv, sys, os
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict
T = [(85, "A", "4.00"), (80, "A-", "3.67"), (75, "B+", "3.33"), (70, "B", "3.00"),
     (65, "B-", "2.67"), (60, "C+", "2.33"), (55, "C", "2.00"), (50, "C-", "1.67"), (0, "F", "0.00")]
G = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]
def grade(m):
    for lo, g, p in T:
        if m >= lo: return g, Decimal(p)
pts = defaultdict(Decimal); crd = defaultdict(int); cls = {}; dist = defaultdict(int)
with open(sys.argv[1]) as f:
    for r in csv.DictReader(f):
        m = int(r["marks"]); h = int(r["credit_hours"]); g, p = grade(m); s = int(r["student_id"])
        pts[s] += p * h; crd[s] += h; cls[s] = int(r["class_id"]); dist[(r["course_code"], g)] += 1
gpa = {s: (pts[s] / crd[s]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for s in pts}
os.makedirs(sys.argv[2], exist_ok=True)
with open(os.path.join(sys.argv[2], "gpa.csv"), "w") as f:
    f.write("student_id,gpa\n")
    for s in sorted(gpa): f.write("%d,%s\n" % (s, gpa[s]))
rows = []
by = defaultdict(list)
for s in gpa: by[cls[s]].append(s)
for c, ss in by.items():
    ss.sort(key=lambda s: (-gpa[s], s))
    for i, s in enumerate(ss):
        rank = (i + 1) if (i == 0 or gpa[s] != gpa[ss[i-1]]) else rows[-1][3]
        rows.append((c, s, gpa[s], rank))
rows.sort(key=lambda r: (r[0], r[3], r[1]))
with open(os.path.join(sys.argv[2], "ranks.csv"), "w") as f:
    f.write("class_id,student_id,gpa,rank\n")
    for r in rows: f.write("%d,%d,%s,%d\n" % r)
with open(os.path.join(sys.argv[2], "distribution.csv"), "w") as f:
    f.write("course_code,grade,count\n")
    for k in range(1, 41):
        for g in G: f.write("C%02d,%s,%d\n" % (k, g, dist[("C%02d" % k, g)]))
