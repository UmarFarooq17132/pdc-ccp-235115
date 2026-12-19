"""Generator.  usage: python3 generate.py N input.csv   (seed = Reg# 235115)"""
import random, sys
REG = "235115"
N = int(sys.argv[1]); out = sys.argv[2]
assert N % 5 == 0
rng = random.Random(int(REG))
S = N // 5
lines = []
for sid in range(1, S + 1):
    cl = rng.randint(1, 20)
    for k in rng.sample(range(1, 41), 5):
        lines.append("%d,%d,C%02d,%d,%d" % (sid, cl, k, (k % 4) + 1, rng.randint(0, 100)))
rng.shuffle(lines)
with open(out, "w") as f:
    f.write("student_id,class_id,course_code,credit_hours,marks\n")
    f.write("\n".join(lines)); f.write("\n")
print("wrote", N, "records for", S, "students ->", out)
