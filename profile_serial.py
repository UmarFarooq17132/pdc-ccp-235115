import cProfile, pstats, sys, io
from pdc_common import load_input
from serial import process_serial
d = load_input(sys.argv[1])
pr = cProfile.Profile(); pr.enable(); process_serial(d); pr.disable()
s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(8)
open("profile.txt", "w").write(s.getvalue()); print(s.getvalue())
