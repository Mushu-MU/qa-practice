# -*- coding: utf-8 -*-
"""把 JMeter 生成的 statistics.json 汇总成 W4-D1 结果表。数字全部从这里读，不手算。"""
import io
import json
import os
import sys

RUNS = [
    ("10", "report-10", "delay-0", 10),
    ("50", "report-50", "delay-0", 50),
    ("100", "report-100", "delay-0", 100),
    ("d50", "report-d50", "delay-50", 50),
]

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(ROOT), "结果")


def load(report):
    p = os.path.join(RES, report, "statistics.json")
    if not os.path.exists(p):
        return None
    return json.load(io.open(p, encoding="utf-8"))


def row(name, d):
    t = d["Total"]
    n = t["sampleCount"]
    mean = t["meanResTime"]
    thr = t["throughput"]
    return {
        "run": name,
        "samples": n,
        "errors": t["errorCount"],
        "error_pct": round(t["errorPct"], 4),
        "mean_ms": round(mean, 2),
        "median_ms": round(t["medianResTime"], 1),
        "p90_ms": round(t["pct1ResTime"], 1),
        "p95_ms": round(t["pct2ResTime"], 1),
        "p99_ms": round(t["pct3ResTime"], 1),
        "max_ms": round(t["maxResTime"], 1),
        "throughput_rps": round(thr, 1),
        "little_law_inflight": round(thr * mean / 1000.0, 1),
    }


def main():
    out = {"source": "JMeter statistics.json (report-<并发>/statistics.json)", "runs": [], "samplers": {}}
    print("| 并发 | 条件 | 样本数 | 平均 RT(ms) | P95(ms) | P99(ms) | 错误率 | 吞吐(req/s) | Little 在途 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name, report, cond, threads in RUNS:
        d = load(report)
        if d is None:
            print("MISSING", report)
            continue
        r = row(name, d)
        r["condition"] = cond
        r["threads"] = threads
        out["runs"].append(r)
        print("| %d | %s | %d | %.2f | %.1f | %.1f | %.2f%% | %.1f | %.1f |" % (
            threads, cond, r["samples"], r["mean_ms"], r["p95_ms"], r["p99_ms"],
            r["error_pct"], r["throughput_rps"], r["little_law_inflight"]))
        out["samplers"][name] = {}
        for k in ("GET findByStatus", "GET pet 1", "POST pet"):
            s = d[k]
            out["samplers"][name][k] = {"samples": s["sampleCount"], "mean_ms": round(s["meanResTime"], 2),
                                        "p95_ms": round(s["pct2ResTime"], 1), "p99_ms": round(s["pct3ResTime"], 1),
                                        "max_ms": round(s["maxResTime"], 1), "errors": s["errorCount"]}
            print("    %-22s n=%-7d mean=%6.2f  p95=%6.1f  p99=%6.1f  max=%6.1f  err=%d" % (
                k, s["sampleCount"], s["meanResTime"], s["pct2ResTime"], s["pct3ResTime"], s["maxResTime"], s["errorCount"]))
    p = os.path.join(RES, "汇总.json")
    with io.open(p, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=2))
    print("\nwritten", p)


if __name__ == "__main__":
    main()