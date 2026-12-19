"""Train the matcher: small decision trees on the features from tools/features.ts, written as JSON for the browser.

npx tsx tools/features.ts /tmp/features.json && python tools/train.py /tmp/features.json"""
import json
import sys

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import f1_score

rows = json.load(open(sys.argv[1]))
SETS = sorted({r["set"] for r in rows})


def part(name, sets):
    chosen = [r for r in rows if r["part"] == name and r["set"] in sets]
    return np.array([r["x"] for r in chosen]), np.array([r["same"] for r in chosen], dtype=int)


def best_cut(p, y):
    return max((f1_score(y, p >= c), c) for c in np.arange(0.1, 0.9, 0.02))


def fit(sets):
    best = None
    for depth in (2, 3, 4):
        for trees in (60, 120, 200):
            model = GradientBoostingClassifier(n_estimators=trees, max_depth=depth, learning_rate=0.08, subsample=0.7, min_samples_leaf=15, random_state=0).fit(*part("train", sets))
            x, y = part("valid", sets)
            score, cut = best_cut(model.predict_proba(x)[:, 1], y)
            if best is None or score > best[0]:
                best = (score, cut, depth, trees, model)
    return best


def export(model, cut):
    trees = []
    for t in model.estimators_[:, 0]:
        t = t.tree_
        trees.append([[int(f), round(float(v), 4), int(a), int(b)] if f >= 0 else [-1, round(float(w[0][0]) * model.learning_rate, 4)] for f, v, a, b, w in zip(t.feature, t.threshold, t.children_left, t.children_right, t.value)])
    prior = model.init_.class_prior_[1]
    return {"start": round(float(np.log(prior / (1 - prior))), 4), "cut": round(float(cut), 2), "trees": trees}


out = {}
for left in [None, *SETS]:
    sets = [s for s in SETS if s != left]
    score, cut, depth, trees, model = fit(sets)
    print(f"without {left}: validation F1 {score:.3f}, cut {cut:.2f}, depth {depth}, {trees} trees", {s: round(f1_score(part('valid', [s])[1], model.predict_proba(part('valid', [s])[0])[:, 1] >= cut), 3) for s in SETS})
    out[left or "all"] = export(model, cut)
json.dump(out.pop("all"), open("src/model.json", "w"), separators=(",", ":"))
json.dump(out, open("bench/transfer.json", "w"), separators=(",", ":"))
