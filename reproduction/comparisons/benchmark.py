"""Paired offline checks for five independently versioned research tools."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import platform
import statistics
import sys
import tempfile
import time
from datetime import timedelta
from pathlib import Path

# Check every imported source before writing to a fresh module directory.
REVISIONS = {
    "channel-income-os": "153a5987ae8a59488b5b7de4185862f1c739e338",
    "AlberTito-MasterMind": "919772cf036bfc3f24971f658b3348859117f46f",
    "atlas-quant": "5ffb6e4656083c393011177d815bef0781e337f7",
    "evtalbert": "d2b78ad361e6227e1ba2d80b3711919f23361d65",
    "bert-chan-sustained-listening": "b6d61b8d9ebad1b6ab9550bc4c06500b1930897f",
}
FILES = {
    "channel-income-os/src/channel_income_os/models.py":
        ("income/models.py", "8eba7dde3a8954d39e88cf057e0c9100d0f1e92f45be76a79f9f86e7135d044f"),
    "channel-income-os/src/channel_income_os/ingest.py":
        ("income/ingest.py", "e3f77e67d01dcc1be9e9419dece0f24d72cba79ad5e4a50c46f1224f3b916d81"),
    "channel-income-os/src/channel_income_os/utils.py":
        ("income/utils.py", "1eead2a87a89fce14a7d15a81eff02e638544e854f05acdbd3cfbd0169d75a91"),
    "AlberTito-MasterMind/rif-project/src/rif/rif.py":
        ("rif.py", "a45f222bdb6b0464fe1f050eb91630e577786b27e9b5168dfbc7b1be22e85e46"),
    "atlas-quant/src/atlas_quant/quant.py":
        ("quant.py", "a72bbeae306d662d978b2fcdbe3c72d94b8ce7543a1c377f61e97ce46cff9408"),
    "evtalbert/src/evtalbert/storage.py":
        ("evt/storage.py", "f7fca0de3834701e43149659ef1190ff87ae2501316b7bec676e0d31c577eb5d"),
    "evtalbert/src/evtalbert/analytics.py":
        ("evt/analytics.py", "77a4fb4f7574a29c0c5f081de2583e4d475eef1773454a795a6220d76c4ddd68"),
    "bert-chan-sustained-listening/replication/replicate.py":
        ("calendar_study.py", "c1d0942d9614144f34978c6849c0e5eeab068cffad3c32d00b112f674117799b"),
}
SEED = 20270102
TOLERANCE = 1e-12
PAIRS = 24


def checked_source(path: Path, digest: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Revision mismatch in {path}. Use the source manifest.")
    return data


def modules(sources: Path):
    """Load only the reviewed files. Do not import a checkout's startup code."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "_paired_study"
        (root / "evt").mkdir(parents=True)
        (root / "income").mkdir()
        for path in [root / "__init__.py", root / "evt" / "__init__.py", root / "income" / "__init__.py"]:
            path.write_text("", encoding="utf-8")
        for relative, (destination, digest) in FILES.items():
            (root / destination).write_bytes(checked_source(sources / relative, digest))
        sys.path.insert(0, folder)
        try:
            return tuple(importlib.import_module("_paired_study." + name)
                         for name in ("rif", "quant", "evt.analytics", "calendar_study", "income.ingest"))
        finally:
            sys.path.remove(folder)
            for name in list(sys.modules):
                if name == "_paired_study" or name.startswith("_paired_study."):
                    del sys.modules[name]


def paired_times(project, reference, direct):
    """Balance six call orders and exclude warm-ups from the time series."""
    from itertools import permutations
    calls = (project, reference, direct)
    for method in calls:
        method()
    samples = [[], [], []]
    for order in list(permutations(range(3))) * (PAIRS // 6):
        for which in order:
            method = calls[which]
            start = time.perf_counter_ns()
            result = method()
            elapsed = time.perf_counter_ns() - start
            del result
            samples[which].append(elapsed)
    medians = [statistics.median(row) for row in samples]
    return {"project_ns": samples[0], "reference_ns": samples[1], "numpy_ns": samples[2],
            "project_median_ns": medians[0], "reference_median_ns": medians[1],
            "numpy_median_ns": medians[2],
            "reference_over_project": round(medians[1] / medians[0], 3),
            "numpy_over_project": round(medians[2] / medians[0], 3)}


def discrepancy(actual, reference):
    import numpy as np
    a, b = np.asarray(actual), np.asarray(reference)
    if a.shape != b.shape or not a.size or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Expected two finite non-empty arrays of equal shape")
    worst = float(np.max(np.abs(a - b)))
    if worst > TOLERANCE:
        raise AssertionError(f"Absolute difference {worst} exceeds {TOLERANCE}")
    return worst


def phases(rif):
    import numpy as np
    from scipy.stats import circvar
    rng = np.random.default_rng(SEED)
    results = []
    for rows, width in [(8, 16), (1024, 128)]:
        values = rng.uniform(-math.pi, math.pi, (rows, width))
        def project():
            return rif.rif_coherence(values, axis=1)
        def reference():
            return 1 - circvar(values, axis=1)
        def direct():
            return np.hypot(np.cos(values).mean(axis=1), np.sin(values).mean(axis=1))
        result = {"numpy_max_error": discrepancy(project(), direct()), "shape": list(values.shape), "max_error": discrepancy(project(), reference()),
                  "timing": paired_times(project, reference, direct)}
        results.append(result)
    dimensions = []
    for axis in (0, 1, 2, -1):
        x = rng.uniform(-math.pi, math.pi, (3, 5, 7))
        weights = np.arange(1, 1 + x.shape[axis])
        expected = 1 - circvar(np.repeat(x, weights, axis=axis), axis=axis)
        error = max(discrepancy(rif.rif_coherence(x, weights * scale, axis=axis), expected)
                    for scale in (1e-300, 1.0, 1e300))
        dimensions.append({"axis": axis, "max_error": error})
    cancellation = []
    for x in [[0, math.pi], [0, math.pi / 2, math.pi, 3 * math.pi / 2], [0, 0, 0]]:
        oracle = math.hypot(math.fsum(map(math.sin, x)), math.fsum(map(math.cos, x))) / len(x)
        cancellation.append(discrepancy(rif.rif_coherence(x), oracle))
    return {"unweighted": results, "weighted": dimensions,
            "cancellation_and_unison_max_error": max(cancellation)}


def prices(quant):
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(SEED)
    results = []
    for size in (32, 131072):
        values = rng.uniform(10, 200, size)
        series = pd.Series(values, copy=False)
        def project():
            return quant.simple_returns(values)
        def reference():
            return series.pct_change(fill_method=None).to_numpy()[1:]
        def direct():
            return np.diff(values) / values[:-1]
        results.append({"numpy_max_error": discrepancy(project(), direct()), "prices": size, "max_error": discrepancy(project(), reference()),
                        "timing": paired_times(project, reference, direct)})
    # Relative wealth is 2 ** (-k) after k halvings. It eventually recovers.
    steps = 1200
    changes = np.repeat([-0.5, 1.0], steps)
    exact = np.array([math.ldexp(1.0, abs(steps - k) - steps) - 1
                      for k in range(2 * steps + 1)])
    absolute = pd.Series(np.r_[1.0, 1 + changes]).cumprod()
    naive = absolute / absolute.cummax() - 1
    logs = pd.Series(np.r_[0.0, np.log1p(changes)]).cumsum()
    stable = np.expm1(logs - logs.cummax())
    draw = quant.drawdown(changes)
    stress = {"steps": len(changes), "expected_final": float(exact[-1]),
              "ordinary_cumprod_final": float(naive.iloc[-1]),
              "pandas_log_final": float(stable.iloc[-1]), "project_final": float(draw[-1]),
              "pandas_log_max_error": discrepancy(stable, exact),
              "project_max_error": discrepancy(draw, exact)}
    return {"adjacent_changes": results, "underflow_then_recovery": stress}


def sessions(analytics):
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(SEED)
    names = ("purposefulness", "persistence", "self_control", "decisiveness")
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "data/logs/logs.jsonl"
        path.parent.mkdir(parents=True)
        for n in (1, 6, 7, 8, 8192):
            scores = rng.integers(1, 6, size=(n, 4)).tolist()
            times = [None if i % 4 == 0 else i % 31 for i in range(n)]
            rows = [{"sec_to_target": t, "volition": dict(zip(names, score))}
                    for score, t in zip(scores, times)]
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            report = analytics.compute_metrics(Path(tmp))
            expected = pd.DataFrame(scores).mean(axis=1).rolling(7, min_periods=1).mean()
            observed = pd.Series(times, dtype=float).dropna()
            mean = None if observed.empty else float(observed.mean())
            if report["total_sessions"] != n or report["avg_sec_to_target"] != mean:
                raise AssertionError("Edited or missing time treated inconsistently")
            results.append({"sessions": n, "observed_times": len(observed),
                            "time_average": mean, "rolling_max_error":
                            discrepancy(report["vi_series"], expected)})
    return results


def calendar_checks(study):
    import pandas as pd
    # pandas constructs local civil midnights independently of the study code.
    dates = pd.date_range("2024-01-01", "2028-12-31", freq="D")
    boundaries = pd.date_range("2023-11-01", "2029-03-01", freq="D",
                               tz="America/Los_Angeles")
    hours = {stamp.date(): int(stamp.timestamp() // 3600) for stamp in boundaries}
    reviews = pd.date_range("2023-11-03 09:30", "2029-03-30 09:30",
                            freq="W-FRI", tz="Asia/Singapore")
    counts = {"anchors": len(dates), "window_pairs": 0, "review_dates": 0,
              "short_windows": 0, "long_windows": 0}
    for stamp in dates:
        anchor = stamp.date()
        if study.first_review(anchor) != reviews[reviews.searchsorted(
                pd.Timestamp(hours[anchor + timedelta(days=1)], unit="h", tz="UTC"))]:
            raise AssertionError(f"Friday mismatch on {anchor}")
        counts["review_dates"] += 1
        for horizon in (7, 14, 28):
            edges = study.periods(anchor, horizon)
            expected = tuple((stamp + pd.Timedelta(days=k)).date()
                             for k in (-horizon, -1, 1, horizon))
            if edges != expected:
                raise AssertionError(f"Window mismatch on {anchor}")
            for start, end in (edges[:2], edges[2:]):
                duration = hours[end + timedelta(days=1)] - hours[start]
                if study.elapsed_hours(start, end) != duration:
                    raise AssertionError(f"Elapsed hours mismatch on {anchor}")
                counts["short_windows"] += int(duration < 24 * horizon)
                counts["long_windows"] += int(duration > 24 * horizon)
            counts["window_pairs"] += 1
    return counts


def income_cases(ingest):
    import pandas as pd
    scenarios = {"missing": ["", ""], "zero": ["0", "0"],
                 "partial": ["", "3.50"], "complete": ["2.75", "3.50"]}
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "synthetic.csv"
        for label, amounts in scenarios.items():
            body = "Video ID,Views,Estimated revenue\n"
            for i, value in enumerate(amounts):
                body += f"sample{i},100,{value}\n"
            path.write_text(body, encoding="utf-8")
            videos = ingest.load_videos(path)
            summary, _ = ingest.load_summary(None, videos, "USD")
            expected = pd.read_csv(path)["Estimated revenue"].sum(min_count=1)
            observed = None if pd.isna(expected) else float(expected)
            legacy = summary.estimated_revenue
            results[label] = {"legacy_numeric_field": legacy, "observed_total": observed,
                              "agrees": legacy == observed}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True, help="Parent directory of pinned checkouts")
    args = parser.parse_args()
    import numpy
    import scipy
    import pandas
    rif, quant, analytics, study, ingest = modules(args.sources)
    report = {"revisions": REVISIONS, "absolute_tolerance": TOLERANCE, "seed": SEED,
              "environment": {"python": platform.python_version(), "numpy": numpy.__version__,
                              "scipy": scipy.__version__, "pandas": pandas.__version__,
                              "architecture": platform.machine(), "system": platform.system()},
              "AlberTito-MasterMind": phases(rif), "atlas-quant": prices(quant),
              "evtalbert": sessions(analytics), "channel-income-os": income_cases(ingest),
              "bert-chan-sustained-listening": calendar_checks(study)}
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
