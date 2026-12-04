#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""扫描 结果/report-*/statistics.json，汇总成表并写 结果/汇总-全量.json。

报告里的每个数字都从 statistics.json 读取，不手抄、不手算；两次复测的差值与噪声底也由本脚本给出。
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, '结果')
OUT = os.path.join(RES, '汇总-全量.json')


def load_runs():
    runs = []
    for name in sorted(os.listdir(RES)):
        if not name.startswith('report-'):
            continue
        path = os.path.join(RES, name, 'statistics.json')
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        total = data['Total']
        label = name[len('report-'):]
        m = re.search(r'(\d+)(?:-([a-z]))?$', label)
        threads = int(m.group(1)) if m else None
        rep = m.group(2) if m and m.group(2) else ''
        runs.append({
            'label': label,
            'threads': threads,
            'repeat': rep,
            'samples': total['sampleCount'],
            'errors': total['errorCount'],
            'error_pct': round(total['errorPct'], 3),
            'mean_ms': round(total['meanResTime'], 2),
            'p90_ms': round(total['pct1ResTime'], 1),
            'p95_ms': round(total['pct2ResTime'], 1),
            'p99_ms': round(total['pct3ResTime'], 1),
            'max_ms': total['maxResTime'],
            'throughput': round(total['throughput'], 1),
            'little_inflight': round(total['throughput'] * total['meanResTime'] / 1000.0, 1),
        })
    return runs


def main():
    runs = load_runs()
    if not runs:
        print('没有找到 结果/report-*/statistics.json')
        return 1
    runs.sort(key=lambda r: (r['threads'] or 0, r['repeat']))
    print('| 标签 | 并发 | 样本数 | 平均 RT(ms) | P95(ms) | P99(ms) | 错误率 | 吞吐(req/s) | Little 在途 |')
    print('|---|---|---|---|---|---|---|---|---|')
    for r in runs:
        print('| %s | %s | %d | %.2f | %.1f | %.1f | %.3f%% | %.1f | %.1f |' % (
            r['label'], r['threads'], r['samples'], r['mean_ms'], r['p95_ms'], r['p99_ms'],
            r['error_pct'], r['throughput'], r['little_inflight']))

    pairs = {}
    for r in runs:
        if r['repeat']:
            pairs.setdefault(r['threads'], {})[r['repeat']] = r
    noise = []
    print('')
    print('| 并发 | 吞吐 a | 吞吐 b | 差 % | P95 a | P95 b | 差 % |')
    print('|---|---|---|---|---|---|---|')
    for threads, d in sorted(pairs.items()):
        a, b = d.get('a'), d.get('b')
        if not a or not b:
            continue
        dt = (a['throughput'] - b['throughput']) / a['throughput'] * 100.0
        dp = (a['p95_ms'] - b['p95_ms']) / a['p95_ms'] * 100.0 if a['p95_ms'] else 0.0
        noise.append({'threads': threads, 'throughput_diff_pct': round(dt, 2), 'p95_diff_pct': round(dp, 2)})
        print('| %d | %.1f | %.1f | %+.2f%% | %.1f | %.1f | %+.2f%% |' % (
            threads, a['throughput'], b['throughput'], dt, a['p95_ms'], b['p95_ms'], dp))

    payload = {'runs': runs, 'repeat_pairs': noise}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('')
    print('已写 %s（%d 轮）' % (OUT, len(runs)))
    return 0


if __name__ == '__main__':
    sys.exit(main())