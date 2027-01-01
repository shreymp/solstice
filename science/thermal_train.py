"""Train the small thermal module classifier used by app/src/lib/thermal.js.
Data: RaptorMaps InfraredSolarModules (MIT), 20,000 labelled 24x40 photos of single modules, unzipped in data/raw/thermal/x.
Run: uv run --no-project --python 3.12 --with numpy==2.2.6 --with scikit-learn==1.7.2 --with pillow python science/thermal_train.py
"""
import hashlib, json, os
os.environ.setdefault("OMP_NUM_THREADS", "2"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from sklearn.metrics import confusion_matrix, f1_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.utils.class_weight import compute_sample_weight

ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / "data/raw/thermal/x/InfraredSolarModules"; OUT = ROOT / "app/data/thermal"
CLASSES = ["normal", "cell", "part", "whole", "surface"]
GROUP = {"No-Anomaly": 0, "Cell": 1, "Cell-Multi": 1, "Hot-Spot": 1, "Hot-Spot-Multi": 1, "Diode": 2, "Diode-Multi": 2, "Offline-Module": 3, "Shadowing": 4, "Vegetation": 4, "Soiling": 4, "Cracking": 4}
W, H, SEED = 24, 40, 7

def load():
    meta = json.loads((SRC / "module_metadata.json").read_text()); X, y, g = [], [], []
    for m in meta.values():
        a = np.asarray(Image.open(SRC / m["image_filepath"]).convert("L").resize((W, H)) , dtype=np.uint8)
        X.append(a.ravel()); y.append(GROUP[m["anomaly_class"]]); g.append(hashlib.sha256(a.tobytes()).hexdigest())
    return np.array(X), np.array(y), np.array(g)

def scale(X, how):
    X = X.astype(np.float64)
    if how == "raw": return X / 255 - 0.5
    return (X - X.mean(1, keepdims=True)) / np.maximum(X.std(1, keepdims=True), 4)     # floor: a flat module stays flat

def flips(X, y):
    a = X.reshape(-1, H, W); return np.concatenate([a, a[:, ::-1], a[:, :, ::-1], a[:, ::-1, ::-1]]).reshape(-1, W * H), np.tile(y, 4)

def fit(job):
    how, X, y = job; X, y = flips(X, y)
    return how, MLPClassifier((32,), alpha=1e-2, batch_size=256, learning_rate_init=1e-3, max_iter=20, random_state=SEED).fit(scale(X, how), y, sample_weight=compute_sample_weight("balanced", y) ** 0.5)

def proba(net, Z):
    z = np.maximum(0, Z @ net["w1"] + net["b1"]) @ net["w2"] + net["b2"]; e = np.exp(z - z.max(1, keepdims=True)); return e / e.sum(1, keepdims=True)

def main():
    X, y, g = load(); _, first, inv = np.unique(g, return_index=True, return_inverse=True); ids = np.arange(len(first))
    tr, rest = train_test_split(ids, test_size=0.3, random_state=SEED, stratify=y[first]); va, te = train_test_split(rest, test_size=0.5, random_state=SEED, stratify=y[first][rest])
    tr, va, te = (np.flatnonzero(np.isin(inv, s)) for s in (tr, va, te)); print("photos", len(X), "distinct", len(first), "split", len(tr), len(va), len(te))
    with ThreadPoolExecutor(2) as ex: fits = dict(ex.map(fit, [(h, X[tr], y[tr]) for h in ("raw", "each")]))
    val = {h: f1_score(y[va], m.predict(scale(X[va], h)), average="macro") for h, m in fits.items()}; how = max(val, key=val.get); m = fits[how]; print("validation macro F1", val)
    net = {"w1": np.round(m.coefs_[0], 3), "b1": np.round(m.intercepts_[0], 3), "w2": np.round(m.coefs_[1], 3), "b2": np.round(m.intercepts_[1], 3)}
    p = proba(net, scale(X[te], how)); hat = p.argmax(1); t = y[te]     # the rounded weights are what ships, so they are what is scored
    test = {"photos": len(te), "accuracy": round(float((hat == t).mean()), 3), "macro_f1": round(float(f1_score(t, hat, average="macro")), 3), "recall": dict(zip(CLASSES, np.round(recall_score(t, hat, average=None), 3).tolist())),
            "anomaly_found": round(float((hat[t > 0] > 0).mean()), 3), "false_alarm": round(float((hat[t == 0] > 0).mean()), 3), "confusion": confusion_matrix(t, hat).tolist()}
    print(json.dumps(test)); OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.json").write_text(json.dumps({"classes": CLASSES, "w": W, "h": H, "scale": how, "validation_macro_f1": {k: round(float(v), 3) for k, v in val.items()}, "test": test, "source": "RaptorMaps InfraredSolarModules, MIT License, Copyright (c) 2020 Raptor Maps, Inc.", **{k: v.tolist() for k, v in net.items()}}, separators=(",", ":")))
    for name, k in (("val", va), ("test", te)):      # for tools/thermal_check.mjs: one label byte, then the pixels
        (ROOT / f"data/work/thermal_{name}.bin").write_bytes(np.column_stack([y[k].astype(np.uint8), X[k]]).tobytes())
    rng = np.random.default_rng(SEED); ref = rng.choice(len(te), 10, replace=False)
    (ROOT / "tests/thermal_fixture.json").write_text(json.dumps([{"pixels": X[te][i].tolist(), "p": np.round(p[i], 4).tolist()} for i in ref], separators=(",", ":")))
    # Demo grid: held-out photos drawn at random by class, not chosen for being right.
    want = [0, 0, 1, 0, 0, 2, 0, 0, 0, 3, 0, 4]; tiles = [X[te][rng.choice(np.flatnonzero(t == c))].reshape(H, W) for c in want]
    grid = np.vstack([np.hstack(tiles[r * 4:r * 4 + 4]) for r in range(3)]); Image.fromarray(grid).resize((4 * W * 5, 3 * H * 5), Image.NEAREST).save(OUT / "sample.png")

if __name__ == "__main__": main()
