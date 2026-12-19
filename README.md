# PDC CCP - Parallel Result Processing (Reg# 235115, d = 5)
Python 3.10+, Ubuntu, >= 4 cores. `pip install psutil matplotlib python-docx`

## Run (exact commands)
```
python3 find_n.py                                   # size rule -> final N (input.csv generated)
python3 generate.py $(cat final_n.txt) input.csv    # regenerate input (seed 235115)
python3 serial.py input.csv out_serial              # prints PROCESS_TIME
python3 parallel.py input.csv out_p4 4              # workers: 1 2 4 8
for f in gpa ranks distribution; do diff out_serial/$f.csv out_p4/$f.csv; done   # no output = identical
python3 verify_reference.py input.csv out_ref       # independent Decimal check, then diff
python3 benchmark.py input.csv                      # 5 runs x (serial,1,2,4,8) -> results.json
python3 mem_measure.py input.csv                    # peak memory -> memory.json
python3 counter_experiment.py input.csv             # lock vs private counters -> counters.json
python3 profile_serial.py input.csv                 # cProfile -> profile.txt
python3 make_report.py                              # builds PDC_CCP_Report_235115.docx
lscpu                                               # CPU model / cores for the report
```
Files: pdc_common.py (kernels), serial.py, parallel.py, generate.py, benchmark tools above.
Do NOT upload input.csv.
