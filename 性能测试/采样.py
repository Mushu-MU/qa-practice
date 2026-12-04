#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""长稳压测的进程采样：每 N 秒记一次被测服务与 JMeter 的 RSS / 线程数 / CPU。

用法（长稳测试开始时启动，和 jmeter 并行）：
  python 性能测试/采样.py --port 8080 --seconds 900 --interval 5 --out 结果/长稳-采样.csv

输出列：ts, elapsed_s, python_pid, py_rss_mb, py_threads, py_cpu_pct, java_pid, java_rss_mb, java_threads, java_cpu_pct
其中 java 进程按命令行含 ApacheJMeter 识别；某个进程找不到时对应列为空，不猜测。
"""
import argparse, csv, sys, time

import psutil


def find_by_port(port):
    for c in psutil.net_connections(kind='tcp'):
        if c.status == 'LISTEN' and c.laddr and c.laddr.port == port:
            return c.pid
    return None


def find_jmeter():
    for p in psutil.process_iter(['name', 'cmdline']):
        name = (p.info.get('name') or '').lower()
        if 'java' not in name:
            continue
        cmd = ' '.join(p.info.get('cmdline') or [])
        if 'ApacheJMeter' in cmd:
            return p.pid
    return None


def sample(pid, state, label):
    """返回 'rss_mb,threads,cpu_pct'；cpu 需要同一个 Process 对象两次调用之间才有值。"""
    if not pid:
        return ''
    try:
        p = state.get(label)
        fresh = p is None or p.pid != pid
        if fresh:
            p = psutil.Process(pid)
            p.cpu_percent(None)  # 建立基线，本次返回值无意义
            state[label] = p
        with p.oneshot():
            rss = p.memory_info().rss / 1024.0 / 1024.0
            nthr = p.num_threads()
            cpu = p.cpu_percent(None)
        return '%.1f,%.0f,%s' % (rss, nthr, '' if fresh else '%.1f' % cpu)
    except psutil.NoSuchProcess:
        state.pop(label, None)
        return ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8080)
    ap.add_argument('--seconds', type=float, default=900)
    ap.add_argument('--interval', type=float, default=5)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    py_pid = find_by_port(args.port)
    if not py_pid:
        print('端口 %d 上没有 LISTEN 的进程，先起 mock 服务' % args.port)
        return 1
    print('被测服务 pid=%d（端口 %d）' % (py_pid, args.port))
    py_proc = psutil.Process(py_pid)
    py_proc.cpu_percent(None)  # 第一次调用只是建立基线

    t0 = time.time()
    rows = []
    state = {}
    with open(args.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ts', 'elapsed_s', 'python_pid', 'py_rss_mb', 'py_threads', 'py_cpu_pct',
                    'java_pid', 'java_rss_mb', 'java_threads', 'java_cpu_pct'])
        while time.time() - t0 < args.seconds:
            jpid = find_jmeter()
            pys = sample(py_pid, state, 'python')
            js = sample(jpid, state, 'java')
            ts = time.strftime('%Y-%m-%d %H:%M:%S')
            row = [ts, '%.1f' % (time.time() - t0), py_pid] + (pys.split(',') if pys else ['', '', '']) + \
                  [jpid or '', ] + (js.split(',') if js else ['', '', ''])
            w.writerow(row)
            f.flush()
            rows.append(row)
            print(' '.join(str(x) for x in row))
            time.sleep(args.interval)
    print('采样结束：%d 行 → %s' % (len(rows), args.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())