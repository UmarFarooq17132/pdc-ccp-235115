"""Shared kernels for the serial and parallel versions (Reg# 235115).

All arithmetic is WHOLE-NUMBER arithmetic, so the order in which partial sums
are added can never change a GPA digit (addition of ints is exact+associative).

Packed per-student accumulator (one 32-bit int per student):
    bits  0-4  : sum of credit hours            (max 20  < 32)
    bits  5-11 : sum of class_id over 5 records (max 100 < 128) -> class = sum // 5
    bits 12+   : sum of (grade_points*100 * credit_hours)  (max 8000)
Adding two packed values adds all three fields at once -> merging partial
results from different workers is a plain element-wise addition.
"""
import array

GRADES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]
NCOURSES = 40
NCLASSES = 20


def _grade(m):
    if m >= 85: return 0, 400
    if m >= 80: return 1, 367
    if m >= 75: return 2, 333
    if m >= 70: return 3, 300
    if m >= 65: return 4, 267
    if m >= 60: return 5, 233
    if m >= 55: return 6, 200
    if m >= 50: return 7, 167
    return 8, 0


GI = [_grade(m)[0] for m in range(101)]   # marks -> grade index 0..8
GP = [_grade(m)[1] for m in range(101)]   # marks -> grade points x100


def load_input(path):
    """Read input.csv into compact typed arrays (NOT timed)."""
    sid = array.array('i'); cls = array.array('B'); crs = array.array('B')
    cr = array.array('B'); mk = array.array('B')
    with open(path) as f:
        next(f)
        for line in f:
            a, b, c, d, e = line.split(',')
            sid.append(int(a)); cls.append(int(b)); crs.append(int(c[1:]) - 1)
            cr.append(int(d)); mk.append(int(e))
    return (sid, cls, crs, cr, mk)


def num_students(data):
    return len(data[0]) // 5


# ---------------- kernel 1: per-record work (parallel over record chunks) -----
def accumulate(data, lo, hi, S):
    sid, cls, crs, cr, mk = data
    packed = array.array('i', bytes(4 * (S + 1)))
    counts = [0] * (NCOURSES * 9)
    gp, gi = GP, GI
    for s, cl, c, h, m in zip(sid[lo:hi], cls[lo:hi], crs[lo:hi], cr[lo:hi], mk[lo:hi]):
        packed[s] += ((gp[m] * h) << 12) + (cl << 5) + h
        counts[c * 9 + gi[m]] += 1
    return packed, counts


# ---------------- kernel 2: per-student GPA (needs ALL 5 records merged) ------
def decode_range(slices, lo):
    """slices: list of array('i') covering student ids lo..lo+len-1 (one per
    partial result).  Returns (gpa_hundredths array, {class: (sids, gpas)})."""
    gpa = array.array('H')
    by_class = {}
    sid = lo
    for t in zip(*slices):
        v = sum(t)
        w = v >> 12
        cs = v & 31
        cl = ((v >> 5) & 127) // 5
        g = (2 * w + cs) // (2 * cs)          # round-half-up of w/cs (GPA*100)
        gpa.append(g)
        d = by_class.get(cl)
        if d is None:
            d = by_class[cl] = (array.array('i'), array.array('H'))
        d[0].append(sid); d[1].append(g)
        sid += 1
    return gpa, by_class


# ---------------- kernel 3: ranking inside one class --------------------------
def rank_class(cl, sids, gpas):
    order = sorted(range(len(sids)), key=lambda i: (-gpas[i], sids[i]))
    o_s = array.array('i'); o_g = array.array('H'); o_r = array.array('i')
    prev_g = -1; prev_r = 0
    for pos, i in enumerate(order, 1):
        g = gpas[i]
        r = prev_r if g == prev_g else pos     # ties share rank, next skipped
        o_s.append(sids[i]); o_g.append(g); o_r.append(r)
        prev_g, prev_r = g, r
    return cl, o_s, o_g, o_r


def merge_classes(master, by_class):
    for cl, (s, g) in by_class.items():
        m = master.get(cl)
        if m is None:
            m = master[cl] = (array.array('i'), array.array('H'))
        m[0].extend(s); m[1].extend(g)


def fmt_gpa(g):
    return "%d.%02d" % (g // 100, g % 100)


def write_outputs(res, outdir):
    import os
    os.makedirs(outdir, exist_ok=True)
    gpa, ranked, counts = res["gpa"], res["ranked"], res["counts"]
    with open(os.path.join(outdir, "gpa.csv"), "w") as f:
        f.write("student_id,gpa\n")
        f.write("".join("%d,%s\n" % (i + 1, fmt_gpa(g)) for i, g in enumerate(gpa)))
    with open(os.path.join(outdir, "ranks.csv"), "w") as f:
        f.write("class_id,student_id,gpa,rank\n")
        for cl in range(1, NCLASSES + 1):
            _, s, g, r = ranked[cl]
            f.write("".join("%d,%d,%s,%d\n" % (cl, a, fmt_gpa(b), c) for a, b, c in zip(s, g, r)))
    with open(os.path.join(outdir, "distribution.csv"), "w") as f:
        f.write("course_code,grade,count\n")
        for c in range(NCOURSES):
            for gi, gr in enumerate(GRADES):
                f.write("C%02d,%s,%d\n" % (c + 1, gr, counts[c * 9 + gi]))
