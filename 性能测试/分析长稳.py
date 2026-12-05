#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""长稳测试分析：把 .jtl 按分钟分桶算 P95/P99/吞吐，把采样 CSV 汇总成 RSS/线程/CPU 序列。

用法：python 性能测试/分析长稳.py 结果/w4d3-long.jtl 结果/长稳-采样.csv [输出.csv]
输出：结果/长稳-窗口统计.csv（每分钟一行）+ 控制台摘要（首窗/末窗对比、RSS 首尾与峰值、线程数范围、CPU 中位数）。
不猜：缺文件就报错退出，不生成空结论。
"""
import csv, os, statistics, sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, '结果')
OUT = os.path.join(RES, '长稳-窗口统计.csv')


def pct(sorted_vals, p):
    if not sorted_vals:
        return 0.0
    k = max(0, min(len(sorted_vals) - 1, int(round((p / 100.0) * len(sorted_vals) + 0.5)) - 1))
    return float(sorted_vals[k])


def analyze_jtl(path):
    buckets = {}
    t0 = None
    with open(path, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        for row in rd:
            ts = int(row['timeStamp'])
            if t0 is None:
                t0 = ts
            minute = (ts - t0) // 60000
            b = buckets.setdefault(minute, {'elapsed': [], 'errors': 0, 'n': 0, 'end': ts})
            b['elapsed'].append(int(row['elapsed']))
            b['n'] += 1
            if str(row.get('success', 'true')).lower() != 'true':
                b['errors'] += 1
            b['end'] = max(b['end'], ts)
    rows = []
    for minute in sorted(buckets):
        b = buckets[minute]
        vals = sorted(b['elapsed'])
        span = max(1.0, (b['end'] - (t0 + minute * 60000)) / 1000.0)
        rows.append({
            'minute': minute + 1,
            'samples': b['n'],
            'errors': b['errors'],
            'mean_ms': round(sum(vals) / len(vals), 2),
            'p95_ms': pct(vals, 95),
            'p99_ms': pct(vals, 99),
            'max_ms': vals[-1],
            'throughput': round(b['n'] / span, 1),
        })
    return rows


def analyze_sample(path):
    rows = []
    with open(path, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return rows


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    jtl, samp = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else OUT
    for p in (jtl, samp):
        if not os.path.exists(p):
            print('缺文件：%s' % p)
            return 1
    wins = analyze_jtl(jtl)
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['minute', 'samples', 'errors', 'mean_ms', 'p95_ms', 'p99_ms', 'max_ms', 'throughput'])
        w.writeheader()
        w.writerows(wins)
    print('| 分钟 | 样本 | 错误 | 平均 RT | P95 | P99 | 最大 | 吞吐 |')
    print('|---|---|---|---|---|---|---|---|')
    for r in wins:
        print('| %d | %d | %d | %.2f | %.0f | %.0f | %d | %.1f |' % (
            r['minute'], r['samples'], r['errors'], r['mean_ms'], r['p95_ms'], r['p99_ms'], r['max_ms'], r['throughput']))
    if wins:
        first, last = wins[0], wins[-1]
        print('')
        print('首窗 P95=%.0f / 末窗 P95=%.0f（差 %+.1f%%）' % (first['p95_ms'], last['p95_ms'], (last['p95_ms'] - first['p95_ms']) / first['p95_ms'] * 100))

    srows = analyze_sample(samp)
    rss = [fnum(r.get('py_rss_mb')) for r in srows if fnum(r.get('py_rss_mb')) is not None]
    thr = [fnum(r.get('py_threads')) for r in srows if fnum(r.get('py_threads')) is not None]
    cpu = [fnum(r.get('py_cpu_pct')) for r in srows if fnum(r.get('py_cpu_pct')) is not None]
    jrss = [fnum(r.get('java_rss_mb')) for r in srows if fnum(r.get('java_rss_mb')) is not None]
    jthr = [fnum(r.get('java_threads')) for r in srows if fnum(r.get('java_threads')) is not None]
    jcpu = [fnum(r.get('java_cpu_pct')) for r in srows if fnum(r.get('java_cpu_pct')) is not None]
    print('')
    print('采样 %d 行（每 %s 秒一次）' % (len(srows), srows[1]['elapsed_s'] if len(srows) > 1 else '?'))
    if rss:
        print('python RSS: 首 %.1f MB / 末 %.1f MB / 峰 %.1f MB / 谷 %.1f MB（首→末 %+.1f MB）' % (
            rss[0], rss[-1], max(rss), min(rss), rss[-1] - rss[0]))
        print('python 线程数: min %.0f / max %.0f' % (min(thr), max(thr)))
        cnt = Counter(int(x) for x in thr)
        print('线程数分布: ' + ' / '.join('%d×%d' % (k, v) for k, v in cnt.most_common()) + '（共 %d 个采样点）' % len(thr))
        print('python CPU%% 中位数 %.1f%%（单核=100%%）' % statistics.median(cpu))
    if jrss:
        print('java RSS: 首 %.1f MB / 末 %.1f MB / 峰 %.1f MB（首→末 %+.1f MB）' % (
            jrss[0], jrss[-1], max(jrss), jrss[-1] - jrss[0]))
        print('java 线程数: min %.0f / max %.0f' % (min(jthr), max(jthr)))
        print('java CPU%% 中位数 %.1f%%' % statistics.median(jcpu))
    else:
        print('java 采样为空：JMeter 进程没被识别（检查 java 命令行是否含 ApacheJMeter）')
    print('已写 %s（%d 行）' % (out, len(wins)))
    return 0


if __name__ == '__main__':
    sys.exit(main())