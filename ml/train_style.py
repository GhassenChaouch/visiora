"""Learn the modern style from ml/data/human and ml/data/ai. Run: python ml/train_style.py

Run it again whenever you add or remove posters, then restart Visioora.
Posters already read are remembered in data/.measured.json, so only new ones take time.
"""
import hashlib
import inspect
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent))
from app import poster, reader, style  # noqa: E402


def read(path: Path):
    try:
        picture = poster.clean_copy(poster.open_image(path.read_bytes()))
    except poster.FetchError:
        return None
    lines = reader.read(picture)
    return None if lines is None else style.measure(picture, lines)


def one_thread():
    """Several readers that each use every core slow each other down."""
    import cv2
    cv2.setNumThreads(1)
    reader.THREADS = 1


def read_all(paths, memory: Path) -> list:
    """Measure every poster, reading only the ones not seen before by the current code."""
    code = Path(reader.__file__).read_text(encoding="utf-8") + inspect.getsource(poster.clean_copy) + inspect.getsource(style.measure)
    keys = [hashlib.sha256(code.encode() + p.read_bytes()).hexdigest() for p in paths]
    try:
        known = json.loads(memory.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        known = {}
    known = {k: known[k] for k in keys if k in known}
    todo = {k: p for k, p in zip(keys, paths) if k not in known}
    print(f"{len(paths)} posters: {len(paths) - len(todo)} already read, {len(todo)} to read.", flush=True)
    if todo:
        with ProcessPoolExecutor(min(3, len(todo)), initializer=one_thread) as pool:
            jobs = {pool.submit(read, p): k for k, p in todo.items()}
            for done, job in enumerate(as_completed(jobs), 1):
                if job.result():
                    known[jobs[job]] = job.result()
                    memory.write_text(json.dumps(known), encoding="utf-8")  # saved each time, so stopping loses nothing
                print(f"  {done}/{len(todo)}  {todo[jobs[job]].name[:50]}", flush=True)
    return [known.get(k) for k in keys]


def fit(x, y, strength=1.0):
    """Logistic regression with a penalty that keeps the weights small, since there are few posters."""
    mean, spread = x.mean(axis=0), x.std(axis=0) + 1e-6
    z = np.column_stack([np.clip((x - mean) / spread, -2.5, 2.5), np.ones(len(x))])
    balance = np.where(y, 0.5 / y.mean(), 0.5 / (1 - y.mean()))
    penalty = np.diag([strength] * x.shape[1] + [0])
    w = np.zeros(z.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-z @ w))
        w -= np.linalg.solve((z.T * (balance * p * (1 - p))) @ z + penalty, z.T @ (balance * (p - y)) + penalty @ w)
    return {"mean": mean.tolist(), "spread": spread.tolist(), "weights": w[:-1].tolist(), "bias": float(w[-1])}


def main():
    paths = [(p, good) for folder, good in (("human", True), ("ai", False))
             for p in sorted((ROOT / "data" / folder).iterdir()) if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    found = read_all([p for p, _ in paths], ROOT / "data" / ".measured.json")
    kept = [(p, good, v) for (p, good), v in zip(paths, found) if v]
    for (p, _), v in zip(paths, found):
        if not v:
            print("Skipped, cannot be read:", p.name)
    y = np.array([good for _, good, _ in kept])
    if min(y.sum(), (~y).sum()) < 10:
        raise SystemExit("Put at least 10 posters in each folder.")
    x = np.array([style.vector(v) for *_, v in kept])

    # Honest test: each poster is scored by a model that has never seen it.
    unseen = [style.percent(v, fit(np.delete(x, i, 0), np.delete(y, i))) for i, (*_, v) in enumerate(kept)]
    right = sum((s >= 50) == good for s, good in zip(unseen, y))
    print(f"{right} of {len(y)} unseen posters land on the right side.")
    for (p, good, v), s in sorted(zip(kept, unseen), key=lambda k: k[1]):
        print(f"{s:3} %  {'human' if good else 'ai   '}  {p.name[:40]:40}  {v}{'' if (s >= 50) == good else '   <-- wrong side'}")

    model = fit(x, y)
    model["examples"] = {}
    for name in style.FEATURES:
        good, bad = (np.array([v[name] for _, g, v in kept if g == side]) for side in (True, False))
        limit = np.percentile(good, 20 if name == "calm" else 80)
        model["examples"][name] = {"good": round(float(np.median(good)), 3), "limit": round(float(limit), 3), "bad": round(float(np.median(bad)), 3)}
    model["trained_on"] = {"human": int(y.sum()), "ai": int((~y).sum()), "right_side_unseen": int(right)}
    # Shown on the page /projet.
    model["unseen"] = {name: sorted(int(s) for s, good in zip(unseen, y) if good == side) for name, side in (("human", True), ("ai", False))}
    style.MODEL.write_text(json.dumps(model, indent=1), encoding="utf-8")
    print("Weights:", {n: round(w, 2) for n, w in zip(style.FEATURES, model["weights"])}, "\nExamples:", model["examples"], "\nDone. Restart Visioora to use it.")


if __name__ == "__main__":
    main()
