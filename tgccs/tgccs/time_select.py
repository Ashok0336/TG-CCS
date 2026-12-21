"""Measure TG-CCS decision time: wrap selector.select and run the 6-fold CV evaluation on the R2 (3GPP) campaign."""
import sys, time, statistics as st, io, contextlib
sys.argv = ["evaluate", sys.argv[1], "--cv", "6"]  # usage: python -m tgccs.time_select <results.csv>
import tgccs.evaluate as ev
orig = ev.select
times = []
def timed(*a, **k):
    t = time.perf_counter(); r = orig(*a, **k); times.append(time.perf_counter() - t); return r
ev.select = timed
with contextlib.redirect_stdout(io.StringIO()):
    ev.main()
ms = sorted(x * 1e3 for x in times)
print(f"decisions={len(ms)} median={st.median(ms):.3f} ms p95={ms[int(.95*len(ms))]:.3f} ms max={ms[-1]:.3f} ms")
