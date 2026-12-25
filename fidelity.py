"""Edit fidelity: agreement of each final edited net with the ideal edit of its own
base net (Large/XL only). Separates editor error from the base net's own error."""
import glob
import json
import os
import numpy as np
import lab
from tasks import TASKS

# ROUND=1: round-1 runs; ROUND=2: sandboxed rerun, as in analyze.py. Only non-text arms were
# rerun (rep 2); text arms keep every rep in both. Unset: every chain under runs/.
ROUND = os.environ.get("ROUND")

out = {}
for t in ("large", "xl"):
    T = TASKS[t]
    K = len(T.corrections)
    ideal_by_seed = {}   # the ideal edit depends only on the base net and test set of a seed
    for f in sorted(glob.glob(f"runs/{t}/seed*/*-r*/step{K}/model_out.json")):
        sd = f.split("/")[2]
        key, rep = f.split("/")[3].rsplit("-r", 1)
        if ROUND and "-" in key and int(rep) != {"1": 0, "2": 2}[ROUND]:
            continue
        if sd not in ideal_by_seed:
            base = lab.load(f"runs/{t}/{sd}/base.json")
            tp = f"runs/{t}/{sd}/test.npy"
            if not os.path.exists(tp):   # *.npy is gitignored; rebuild it as harness.py does
                np.save(tp, T.sample(50000, np.random.default_rng(10_000 + int(sd[4:]))))
            X = np.load(tp)
            ideal = T.oracle(lambda Z: lab.predict(base, Z), X, K)
            ideal_by_seed[sd] = (X, ideal, float((ideal == T.target(X, K)).mean()))
        X, ideal, ideal_acc = ideal_by_seed[sd]
        fid = float((lab.predict(lab.load(f), X) == ideal).mean())
        out.setdefault(t, {}).setdefault(key, []).append({"seed": sd, "fidelity": fid, "ideal_acc": ideal_acc})
for t, d in out.items():
    for k, v in d.items():
        fs = [x["fidelity"] for x in v]
        print(t, k, "n", len(v), "fidelity mean", round(np.mean(fs), 5), "min", round(min(fs), 5),
              "| ideal-edit acc", round(np.mean([x["ideal_acc"] for x in v]), 4))
json.dump(out, open("results/fidelity.json", "w"), indent=1)
