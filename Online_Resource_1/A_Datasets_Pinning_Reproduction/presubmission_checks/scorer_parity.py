"""Compare the study's scorer with (1) the official function in the pinned RCAEval 1.12.3 wheel and (2) a from-scratch formula, on synthetic traces."""
import sys, ast, importlib.util, json, types
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.preprocessing import StandardScaler, RobustScaler
W = Path(sys.argv[1]); SENS = Path(sys.argv[2]); sys.path.insert(0, str(W))
from RCAEval.io.time_series import preprocess
init = W/'RCAEval/e2e/__init__.py'
fn = next(n for n in ast.parse(init.read_text()).body if isinstance(n, ast.FunctionDef) and n.name == 'nsigma')
env = dict(StandardScaler=StandardScaler, preprocess=preprocess); exec(compile(ast.Module(body=[fn], type_ignores=[]), 'nsigma', 'exec'), env)
sp = importlib.util.spec_from_file_location('ob', W/'RCAEval/e2e/baro.py'); ob = importlib.util.module_from_spec(sp); sp.loader.exec_module(ob)
src = SENS.read_text(); t = ast.parse(src); sc = next(n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == 'score')
ns = dict(np=np, RobustScaler=RobustScaler, StandardScaler=StandardScaler); exec(compile(ast.Module(body=[sc], type_ignores=[]), 'score', 'exec'), ns)
rng = np.random.default_rng(11); res = {'nsigma': [0, 0, 0], 'baro': [0, 0, 0]}
for trial in range(300):
    n, inj, k = 240, 120, int(rng.integers(6, 40)); cols = [f'svc{j//4}{"-db" if j%7==0 else ""}_{["cpu","mem","latency-90","diskio"][j%4]}{j}' for j in range(k)]
    x = rng.normal(rng.uniform(-3, 9, k), rng.uniform(.01, 2, k), (n, k)); x[inj:, rng.integers(0, k)] += rng.uniform(1, 30); x[:, rng.integers(0, k)] = 1.
    x[rng.random((n, k)) < .6] = np.nan; x[0:rng.integers(0, 12), :] = np.nan
    d = pd.DataFrame(x).ffill().fillna(0).to_numpy(); f = pd.DataFrame(d, columns=cols); f.insert(0, 'time', range(n))
    for m, S, off in (('nsigma', StandardScaler, env['nsigma']), ('baro', RobustScaler, ob.baro)):
        a = off(f.copy(), inject_time=inj, dataset='re2-ob')['ranks']; b = ns['score'](d[:inj], d[inj:], cols, S, True)[0]
        A, B = d[:inj], d[inj:]; mine = []
        for j in range(k):
            if A[:, j].min() == A[:, j].max() or B[:, j].min() == B[:, j].max(): continue
            c, s = (A[:, j].mean(), A[:, j].std()) if m == 'nsigma' else (np.median(A[:, j]), np.subtract(*np.percentile(A[:, j], [75, 25])))
            mine.append((cols[j], (B[:, j].max()-c)/(s if s > 1e-14 else 1.)))
        mine = [q for q, _ in sorted(mine, key=lambda z: -z[1])]
        res[m][0] += 1; res[m][1] += a == b; res[m][2] += a == mine
print(json.dumps({m: dict(trials=v[0], study_equals_official=v[1], formula_equals_official=v[2]) for m, v in res.items()}))
