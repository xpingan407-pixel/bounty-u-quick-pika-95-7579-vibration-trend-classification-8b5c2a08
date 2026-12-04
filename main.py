"""Classify vibration trends from timestamped readings."""
import glob
import json
import math
import os
import sys


def median(a):
    a = sorted(a)
    if not a:
        return 0.0
    m = len(a) // 2
    return a[m] if len(a) % 2 else (a[m - 1] + a[m]) / 2


def classify(data):
    t, values = data["timestamps"], data["values"]
    if len(t) != len(values) or not values:
        raise ValueError("bad arrays")
    logs = [math.log(max(float(v), 1e-9)) for v in values]
    top = sorted(logs)[max(0, math.ceil(.7 * len(logs)) - 1):]
    upper = median(top)
    keep = [i for i, x in enumerate(logs) if x >= upper - 2.5]
    vals = [logs[i] for i in keep]
    ordered = sorted(vals)
    c1, c2 = sorted([ordered[int(.25 * (len(ordered) - 1))], ordered[int(.75 * (len(ordered) - 1))]]) if ordered else (0, 0)
    groups = [0] * len(vals)
    for _ in range(25):
        groups = [0 if abs(x - c1) <= abs(x - c2) else 1 for x in vals]
        a = [x for x, g in zip(vals, groups) if g == 0]
        b = [x for x, g in zip(vals, groups) if g == 1]
        if not a or not b:
            break
        c1, c2 = median(a), median(b)
    groups = [0 if abs(x - c1) <= abs(x - c2) else 1 for x in vals]
    low, high = (0, 1) if c1 <= c2 else (1, 0)
    low_indices = [keep[j] for j, g in enumerate(groups) if g == low]
    high_indices = [keep[j] for j, g in enumerate(groups) if g == high]
    low_median = median([logs[i] for i in low_indices])
    high_median = median([logs[i] for i in high_indices])
    if (high_median - low_median >= 1.5 and len(low_indices) >= .10 * len(keep)
            and sum(i > min(high_indices) for i in low_indices) >= 5):
        keep = high_indices
    active = []
    for p, i in enumerate(keep):
        lo, hi = max(0, p - 3), min(len(keep), p + 4)
        neigh = [logs[keep[q]] for q in range(lo, hi) if q != p]
        med = median(neigh)
        glitch = False
        if p + 1 < len(keep):
            nxt = logs[keep[p + 1]]
            x = logs[i]
            glitch = (x > med + 1.0 and nxt < med + .5) or (x < med - 1.0 and nxt > med - .5)
        if not glitch:
            active.append(i)
    kt, kv = [float(t[i]) for i in active], [logs[i] for i in active]
    n = len(kv)
    if n < 15 or kt[-1] - kt[0] < 14:
        return {"label": "insufficient_data", "onset_time": None}, n
    best = None
    for k in range(4, n - 1):
        if k < 6 or kt[k - 1] - kt[0] < 10 or n - k < 7 or kt[-1] - kt[k] < 14:
            continue
        pre = median(kv[max(0, k - 8):k])
        shift = median(kv[k:]) - pre
        if best is None or shift > best[0]:
            best = (shift, k, pre)
    if best is None or best[0] <= 0:
        return {"label": "no_change", "onset_time": None}, n
    shift, k, pre = best
    sigma = max(.02, 1.4826 * median([abs(kv[i] - kv[i - 1]) for i in range(1, n)]) / math.sqrt(2))
    threshold = pre + max(4 * sigma, .15)
    e1 = next((i for i, x in enumerate(kv) if x > threshold), None)
    if e1 is not None and 2 <= n - e1 <= 5 and kt[-1] - (kt[e1 - 1] + kt[e1]) / 2 < 7:
        return {"label": "insufficient_data", "onset_time": None}, n
    late = median(kv[-max(3, n // 5):])
    label = "no_change"
    if abs(late - pre) <= max(2.5 * sigma, .5 * shift):
        cut = pre + max(2 * sigma, .35 * shift)
        run = []
        for i, x in enumerate(kv):
            if x > cut:
                run.append(i)
                if len(run) >= 3 and kt[i] - kt[run[0]] >= 2:
                    label = "spike_recovery"
                    break
            else:
                run = []
    if label != "spike_recovery" and late > pre + max(3 * sigma, .5 * shift):
        fifth = max(1, n // 5)
        middle = median(kv[max(k, n // 3):max(k + 1, 2 * n // 3)])
        slope = kv[-1] > kv[0]
        band = sum(pre + .2 * shift <= x <= pre + .8 * shift for x in kv[k:])
        if median(kv[-fifth:]) >= middle - sigma and slope and band >= .25 * (n - k):
            label = "sustained_rise"
    if label == "no_change" and shift > max(3 * sigma, .12):
        label = "step_stable"
    if label == "no_change":
        return {"label": label, "onset_time": None}, n
    onset = None
    cutoff = pre + .3 * shift
    for j in range(max(0, k - 2), n):
        end = min(n, j + 5)
        if any(all(kv[q] > cutoff for q in range(s, s + 3)) for s in range(j, end - 2)):
            onset = kt[j]
            break
    if onset is None:
        onset = kt[k]
    return {"label": label, "onset_time": round(onset, 4)}, n


def main():
    inp = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    for path in sorted(glob.glob(os.path.join(inp, "*.in"))):
        try:
            with open(path, encoding="utf-8") as f:
                result, _ = classify(json.load(f))
        except Exception:
            result = {"label": "insufficient_data", "onset_time": None}
        dest = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + ".out")
        try:
            with open(dest, "w", encoding="utf-8") as f:
                f.write(json.dumps(result, separators=(",", ":")) + "\n")
        except Exception:
            pass


if __name__ == "__main__":
    main()
