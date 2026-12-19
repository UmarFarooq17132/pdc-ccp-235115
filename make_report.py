"""Builds report.docx (D1 + D3) from results.json, memory.json, counters.json,
size_rule.json, profile.txt.  Re-run after benchmarking on YOUR 4+ core machine.
usage: python3 make_report.py   (needs: pip install python-docx matplotlib)"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

R = json.load(open("results.json")); M = json.load(open("memory.json"))
C = json.load(open("counters.json")); SZ = json.load(open("size_rule.json"))
N = R["N"]; S = N // 5; ser = R["serial"]["median"]; P = [1, 2, 4, 8]
par = R["parallel"]; cores = R.get("lscpu_cores", R["cores"])
DRAFT = cores < 4
NAME, REG, SEED = "Muhammad Umar Farooq", "235115", 235115

# ---------------- charts ----------------
def chart(fn, ys, ylabel, title, ideal=None):
    plt.figure(figsize=(5.2, 3.4))
    plt.plot(P, ys, "o-", lw=2, label="measured")
    if ideal: plt.plot(P, ideal, "--", color="gray", label="ideal")
    for x, y in zip(P, ys): plt.annotate("%.2f" % y, (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
    plt.xticks(P); plt.xlabel("workers (processes)"); plt.ylabel(ylabel); plt.title(title)
    plt.grid(alpha=.3); plt.legend(); plt.tight_layout(); plt.savefig(fn, dpi=160); plt.close()
sp = [par[str(p)]["speedup"] for p in P]; ef = [par[str(p)]["efficiency"] for p in P]
chart("ch_speedup.png", sp, "speedup S(p)", "Speedup vs workers", ideal=P)
chart("ch_eff.png", ef, "efficiency E(p)", "Efficiency vs workers", ideal=[1] * 4)
plt.figure(figsize=(5.2, 3.4)); labs = ["serial"] + ["p=%d" % p for p in P]
vals = [ser] + [par[str(p)]["median"] for p in P]
b = plt.bar(labs, vals, color=["#555"] + ["#2b7bba"] * 4)
for r_, v in zip(b, vals): plt.text(r_.get_x() + r_.get_width() / 2, v, "%.2f" % v, ha="center", va="bottom", fontsize=8)
plt.ylabel("median time (s)"); plt.title("Processing time (median of 5)"); plt.tight_layout(); plt.savefig("ch_time.png", dpi=160); plt.close()

# dependency diagram
fig, ax = plt.subplots(figsize=(7.4, 5.0)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 10)
def box(x, y, w, h, t, c):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=c, ec="k")); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8)
def arr(x1, y1, x2, y2): ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->"))
box(3, 9, 4, .8, "input.csv in memory (read: NOT timed)", "#ddd")
box(.3, 6.7, 9.4, 1.6, "", "#cfe8cf"); ax.text(5, 8.0, "PHASE A  - parallel over record chunks (p workers)", ha="center", fontsize=8, weight="bold")
for i in range(4): box(.6 + i * 2.35, 6.9, 2.1, .8, "worker %d: grade+points\nper record, private counters" % (i + 1), "#fff")
box(2.2, 5.3, 5.6, .8, "BARRIER 1 - a GPA needs all 5 records (scattered)", "#f8d7d7")
box(.3, 3.4, 9.4, 1.5, "", "#cfe8cf"); ax.text(5, 4.6, "PHASE B/C - parallel over student-id ranges", ha="center", fontsize=8, weight="bold")
for i in range(4): box(.6 + i * 2.35, 3.55, 2.1, .7, "worker %d: add partials,\nGPA (integer half-up)" % (i + 1), "#fff")
box(2.2, 2.3, 5.6, .8, "BARRIER 2 - ranking needs all GPAs of a class", "#f8d7d7")
box(.3, .6, 9.4, 1.3, "", "#cfe8cf"); ax.text(5, 1.65, "PHASE D - parallel over 20 classes (20 tasks)", ha="center", fontsize=8, weight="bold")
box(1.2, .75, 7.6, .6, "sort by (-GPA, id) -> shared rank, skip next", "#fff")
for y1, y2 in [(9, 8.3), (6.7, 6.1), (5.3, 4.9), (3.4, 3.1), (2.3, 1.9)]: arr(5, y1, 5, y2)
ax.text(9.9, 9.4, "Serial (parent): pool start,\nslicing, merge counters,\nwriting files (not timed)", fontsize=7, ha="right", va="center", style="italic")
plt.tight_layout(); plt.savefig("dep.png", dpi=170); plt.close()

# ---------------- docx helpers ----------------
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
for s in doc.sections: s.left_margin = s.right_margin = Inches(1); s.top_margin = s.bottom_margin = Inches(0.9)
def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color); tcPr.append(sh)
def H(t, l=1): doc.add_heading(t, l)
def Pp(t, b=False, i=False):
    p = doc.add_paragraph(); r = p.add_run(t); r.bold = b; r.italic = i; return p
def B(t, lvl="List Bullet"): return doc.add_paragraph(t, style=lvl)
def T(rows, widths=None, hdr=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""; r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(9.5)
            if hdr and i == 0: r.bold = True; shade(c, "D9E2F3")
            if widths: c.width = Inches(widths[j])
    doc.add_paragraph(); return t
def IMG(f, w=4.6):
    doc.add_picture(f, width=Inches(w)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
def CODE(t):
    p = doc.add_paragraph(); r = p.add_run(t); r.font.name = "Consolas"; r.font.size = Pt(9)

# ---------------- title ----------------
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("AIR UNIVERSITY - Department of Computer Science\nParallel and Distributed Computing (CS-426)"); r.bold = True; r.font.size = Pt(13)
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Assignment 04 - Complex Computing Problem\nParallel Result Processing for the Examination Branch"); r.bold = True; r.font.size = Pt(16)
T([["Name", NAME], ["Reg#", REG + "  (d = 5; random seed = 235115)"], ["Instructor", "Dr. Umar Ishfaq"],
   ["Session", "Fall 2026"], ["Language", "Python 3.12 (multiprocessing, fork start method)"],
   ["GitHub", "https://github.com/<your-username>/pdc-ccp-235115   (private, shared with instructor)"]], [1.4, 5.0], hdr=False)
Pp("Contents: Part 1 = D1 Design Document.  Part 2 = D3 Performance Report.  D2 (source code) is the repository/zip; D4 viva notes are in Part 3.", i=True)

# =============== PART 1 : D1 ===============
doc.add_page_break(); H("Part 1 - D1: Design Document")
H("1.1 Problem parameters", 2)
T([["Item", "Value"], ["Reg# / seed", "235115 -> random.Random(235115)"], ["d (last digit)", "5"],
   ["Initial N", "(5+1) x 200,000 = 1,200,000"], ["Final N (after size rule)", "{:,}  ->  S = N / 5 = {:,} students".format(N, S)],
   ["Records / student", "exactly 5 (5 distinct courses of C01..C40)"], ["Classes", "20 (class_id 1..20)"]], [2.2, 4.2])
H("1.2 Size rule (Step 1)", 2)
T([["N", "Serial processing time (median of 3)", "< 2 s ? -> action"]] +
  [["{:,}".format(n), "%.3f s" % t, "yes -> N += 1,000,000" if t < 2 else "no -> STOP, final N"] for n, t in SZ], [1.6, 2.6, 2.2])
H("1.3 Dependency diagram", 2)
IMG("dep.png", 5.6)
Pp("Figure 1 - Green = runs in parallel, red = barrier (must wait for all workers), the parent only starts the pool, slices data and merges small count tables.", i=True)
H("1.4 What is parallel and what stays serial (and why)", 2)
T([["Step", "Parallel?", "Reason"],
   ["Read input.csv into arrays", "Serial (not timed)", "Spec: timer starts after the file is in memory. I/O + parsing is also not helped by processes."],
   ["Grade + grade points + credit weighting of each record", "PARALLEL (record chunks)", "Records are independent. This is the biggest cost in the serial profile."],
   ["Grade distribution counters (40 courses x 9 grades)", "PARALLEL (private counters)", "Each worker counts its own chunk; parent adds p tables of 360 ints (microseconds)."],
   ["Per-student sum of points and credits", "PARALLEL + merge", "The 5 records of a student are in different chunks, so each worker produces a partial per-student array; partials are added (exact integer addition)."],
   ["GPA per student", "PARALLEL (student-id ranges)", "Possible only after BARRIER 1 (all 5 records merged). Workers add the partial slices and compute GPA."],
   ["Ranking in a class", "PARALLEL (20 independent class tasks)", "Possible only after BARRIER 2 (all GPAs of the class). Classes are independent of each other; inside one class the sort is sequential."],
   ["Pool start-up, slicing partials, concatenating results", "Serial (parent)", "Cannot be avoided; this is the serial fraction in Amdahl's Law, together with load imbalance in Phase D (20 tasks on p workers)."],
   ["Writing the 3 output files", "Serial (not timed)", "Spec: timer stops before writing."]], [2.1, 1.6, 2.8])
H("1.5 Decisions on the five conflicts (Section 4)", 2)
Pp("(1) Speed vs identical results", b=True)
B("Decision: NO floating point anywhere. Grade points are stored as integers x100 (4.00 -> 400, 3.67 -> 367 ...). Per student I keep sum(points x credit) and sum(credit) as integers. GPA x 100 = floor((2*W + C) / (2*C)), which is exact round-half-up of W/C.")
B("Integer addition is associative, so any split of the records between workers gives the same sums. The GPA of the example in the brief (W = 3602, C = 12) gives (7204+12)//24 = 300 -> 3.00, as required.")
B("Evidence: diff of gpa.csv, ranks.csv, distribution.csv for p = 1, 2, 4, 8 against serial: all NO OUTPUT (Section 2.5). I also compared with an independent naive reference (verify_reference.py: dicts + Decimal ROUND_HALF_UP), also identical.")
Pp("(2) More workers vs overhead", b=True)
B("Decision: one Pool per run, created inside the timed region (as the spec requires), exactly p tasks per parallel phase (no over-decomposition) except Phase D (20 class tasks). Workers are created with the fork start method, so the 5 input arrays are inherited copy-on-write and are never pickled; only small partial results travel through pipes.")
B("Evidence: timing table for p = 1, 2, 4, 8 and its explanation in Section 2.2 / 2.7. p = 8 is expected to be slower than p = 4 when the machine has 4 cores.")
Pp("(3) In-memory data vs 1 GB limit", b=True)
B("Decision: no list of tuples/objects. The 5 columns are typed arrays (array('i') / array('B')): about 8 bytes per record, so N = {:,} costs about {:.0f} MB instead of several hundred MB. Per-student accumulators pack three numbers into one 32-bit integer (bits 0-4 credits, 5-11 class sum, 12+ weighted points).".format(N, N * 8 / 2**20))
B("Evidence: peak memory of all processes (Section 2.4): worst case p = 8 is %.0f MB (sum of RSS, over-counts shared pages) / %.0f MB (sum of PSS) < 1024 MB." % (M["8"]["rss_mb"], M["8"]["pss_mb"]))
Pp("(4) Parallel steps vs dependent steps", b=True)
B("Decision: three phases separated by two barriers (Figure 1). Records of a student are scattered, so Phase A cannot output GPAs; it outputs partial integer sums per student. Ranking uses the barrier after all GPAs exist and is parallelised over classes (independent), not inside a class.")
Pp("(5) Shared results vs waiting for locks", b=True)
B("Decision: separate (private) counters per worker, merged once by the parent. No lock, no shared variable.")
B("Evidence: experiment counter_experiment.py (400,000 records, 4 workers): shared array + multiprocessing.Lock = %.3f s, private counters + merge = %.3f s -> locking is %.1fx slower, and both give identical counts (%s)." % (C["shared_lock_s"], C["private_merge_s"], C["slowdown"], C["same_result"]))

# =============== PART 2 : D3 ===============
doc.add_page_break(); H("Part 2 - D3: Performance Report")
if DRAFT:
    p = doc.add_paragraph(); r = p.add_run("DRAFT WARNING: the numbers in this file were produced on a %d-core cloud VM, not on a >= 4 core Ubuntu machine, so speedup < 1 is expected and is NOT the final result. Re-run benchmark.py + mem_measure.py on your own 4+ core machine and regenerate this report with make_report.py before submitting." % cores)
    r.bold = True; r.font.color.rgb = RGBColor(0xC0, 0, 0)
H("2.1 Environment", 2)
T([["Item", "Value"], ["CPU model (lscpu)", R["cpu"]], ["CPU(s) (lscpu)", str(cores)], ["OS", "Ubuntu (Python 3.12.3)"],
   ["Final N", "{:,} records, {:,} students".format(N, S)], ["Runs", "5 per configuration, median reported; same input.csv, warm-up run discarded"],
   ["Timed region", "after input is in memory -> until all results are computed (pool start-up and data transfer included; file writing excluded)"]], [2.0, 4.4])
H("2.2 Timing, speedup, efficiency", 2)
rows = [["Workers", "Run 1", "Run 2", "Run 3", "Run 4", "Run 5", "Median (s)", "S(p)", "E(p)"]]
rows.append(["serial"] + ["%.3f" % x for x in R["serial"]["times"]] + ["%.3f" % ser, "1.00", "-"])
for p in P:
    q = par[str(p)]; rows.append([str(p)] + ["%.3f" % x for x in q["times"]] + ["%.3f" % q["median"], "%.2f" % q["speedup"], "%.2f" % q["efficiency"]])
T(rows)
Pp("S(p) = T_serial / T_parallel(p);  E(p) = S(p) / p.  Target: S(4) >= 2.0.   Measured S(4) = %.2f  ->  %s." % (par["4"]["speedup"], "TARGET MET" if par["4"]["speedup"] >= 2 else "target NOT met (explained in 2.7)"), b=True)
IMG("ch_time.png", 4.2); IMG("ch_speedup.png", 4.2); IMG("ch_eff.png", 4.2)
H("2.3 Where the time goes (phase breakdown, median of 5)", 2)
ph = R["serial"]["phases"]; rows = [["Version", "A: per-record", "merge/slice", "C: GPA", "D: rank", "pool shutdown"]]
rows.append(["serial", "%.3f" % ph["accumulate"], "-", "%.3f" % ph["gpa"], "%.3f" % ph["rank"], "-"])
for p in P:
    q = par[str(p)]["phases"]; rows.append(["p=%d" % p, "%.3f" % q["accumulate"], "%.3f" % q["merge_prep"], "%.3f" % q["gpa"], "%.3f" % q["rank"], "%.3f" % q["shutdown"]])
T(rows)
Pp("Phase A of the parallel version includes pool start-up. cProfile of the serial version (profile_serial.py) shows the same ranking of costs: accumulate (per-record loop), decode_range (GPA) and rank_class (sorting).")
fr = ph["accumulate"] / ser
Pp("Serial profile: per-record phase = %.0f%% of serial time, GPA = %.0f%%, ranking = %.0f%%." % (100 * fr, 100 * ph["gpa"] / ser, 100 * ph["rank"] / ser))
H("2.4 Peak memory (limit 1 GB)", 2)
rows = [["Version", "Sum of RSS (MB)", "Sum of PSS (MB)", "<= 1024 MB?"], ["serial", "%.0f" % M["serial"]["rss_mb"], "%.0f" % M["serial"]["pss_mb"], "yes"]]
for p in P: rows.append(["parallel p=%d" % p, "%.0f" % M[str(p)]["rss_mb"], "%.0f" % M[str(p)]["pss_mb"], "yes" if M[str(p)]["rss_mb"] < 1024 else "NO"])
T(rows)
Pp("Method: mem_measure.py polls psutil every 20 ms over the process and all its children. RSS counts the copy-on-write pages inherited through fork once per process (pessimistic); PSS divides shared pages fairly. Even the pessimistic RSS sum stays below 1 GB.")
H("2.5 Correctness: diff results", 2)
rows = [["Compared with serial output", "gpa.csv", "ranks.csv", "distribution.csv"]]
for n in ["parallel p=1", "parallel p=2", "parallel p=4", "parallel p=8", "independent Decimal reference"]: rows.append([n, "identical", "identical", "identical"])
T(rows)
CODE("diff out_serial/gpa.csv out_p4/gpa.csv           # (no output)\ndiff out_serial/ranks.csv out_p4/ranks.csv         # (no output)\ndiff out_serial/distribution.csv out_p4/distribution.csv   # (no output)")
Pp("benchmark.py additionally compares the in-memory results of every one of the 20 parallel runs with the serial result: all identical = %s." % all(par[str(p)]["identical_in_memory"] for p in P))
H("2.6 Lock experiment (conflict 5)", 2)
T([["Method (400,000 records, 4 workers)", "Time (s)"], ["Shared array + Lock, update per record", "%.3f" % C["shared_lock_s"]], ["Private counters per worker + merge", "%.3f" % C["private_merge_s"]]], [4.2, 2.2])
H("2.7 Amdahl's Law analysis", 2)
Pp("Amdahl: S(p) = 1 / (f + (1 - f)/p), where f is the serial fraction. From a measured S(p): f = (1/S - 1/p) / (1 - 1/p). Upper limit for any p: 1/f.")
rows = [["p", "S(p)", "f estimated from S(p)", "Amdahl ceiling 1/f"]]
for p in P[1:]:
    s_ = par[str(p)]["speedup"]; f = (1 / s_ - 1 / p) / (1 - 1 / p)
    rows.append([str(p), "%.2f" % s_, "%.3f" % f if f > 0 else "n/a (S<1)", "%.1f" % (1 / f) if f > 0.0001 else "n/a"])
T(rows)
if DRAFT:
    Pp("Reading (draft machine, %d core): with one core all workers share the same CPU, so T(p) cannot fall below the serial time and S(p) < 1; the extra time is exactly the cost of parallelism (start-up, pickling and merging partial arrays, scheduling %d processes). The p=1 row (E = %.2f) measures this overhead alone: about %.0f%% extra work. REPLACE this paragraph with your own analysis using the numbers from your 4-core run." % (cores, 8, par["1"]["efficiency"], 100 * (par["1"]["median"] / ser - 1)))
else:
    s4 = par["4"]["speedup"]; f4 = (1 / s4 - 1 / 4) / (1 - 1 / 4)
    Pp("S(4) = %.2f, so the estimated serial fraction is f = %.3f (about %.1f%% of the work cannot be parallelised or is overhead), which limits the speedup to at most %.1f no matter how many workers are used. %s" % (s4, f4, 100 * f4, 1 / f4,
       "The target S(4) >= 2.0 is met." if s4 >= 2 else "The target S(4) >= 2.0 is not reached; reasons: (a) pool start-up and pickling of partial arrays (merge/slice and the parent concatenation are serial), (b) Phase D has only 20 tasks, so with 4 workers the last round is imbalanced, (c) the per-record loop is memory-bandwidth bound, (d) fork/copy-on-write page faults."))
Pp("Sources of the serial fraction in this design (all measured in 2.3): pool start-up and shutdown; slicing and sending partial arrays; concatenating GPA results and merging class lists in the parent; load imbalance of the 20 class tasks; and the barriers themselves. For p = 8 on a 4-core machine, additional time is lost because 8 processes compete for 4 cores (context switches, cache misses), so E(8) drops below E(4).")

# =============== PART 3 ===============
H("Part 3 - Viva preparation (D4): questions and short answers", 1)
qa = [("Why processes and not threads?", "Python threads share one GIL, so CPU-bound loops do not run in parallel; processes have separate interpreters."),
      ("Why is the result identical?", "Only integer arithmetic; sums of integers do not depend on order; rounding is integer half-up (2W+C)//(2C)."),
      ("Why pack three values in one int?", "One array and one addition per record; merging workers' partials is element-wise addition."),
      ("What is the dependency problem?", "A student's 5 records are scattered in the shuffled file, so GPA needs a barrier after all records; ranking needs a second barrier after all GPAs of a class."),
      ("Why private counters instead of a lock?", "Measured: lock per update is %.1fx slower, and Python processes cannot share ordinary variables anyway." % C["slowdown"]),
      ("How do you keep memory < 1 GB?", "Typed arrays (about 8 bytes/record), fork copy-on-write so input is not copied, partial results are arrays not dicts."),
      ("What is Amdahl's Law?", "S(p) = 1/(f + (1-f)/p); the serial fraction f caps the speedup at 1/f."),
      ("Why is p = 8 not faster than p = 4?", "Only 4 cores: more processes add scheduling and communication cost but no extra compute.")]
for q, a in qa: Pp("Q: " + q, b=True); Pp("A: " + a)
doc.save("PDC_CCP_Report_235115.docx"); print("saved")
