# -*- coding: utf-8 -*-
'''比较多轮 junit 的逐条判定，输出证据/W5D2/ 下的对照 JSON（只读 junit，不改任何证据）。'''
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '证据' / 'W5D2'


def verdicts(path):
    root = ET.parse(path).getroot()
    suite = root if root.tag == 'testsuite' else root.find('testsuite')
    out = {}
    for c in suite.iter('testcase'):
        bad = c.find('failure') is not None or c.find('error') is not None
        skip = c.find('skipped') is not None
        out[c.get('name')] = 'skipped' if skip else ('failed' if bad else 'passed')
    return out, float(suite.get('time')), len(list(suite.iter('testcase')))


def main(paths):
    runs = []
    for p in paths:
        v, t, n = verdicts(p)
        runs.append({'file': Path(p).name, 'tests': n, 'time_s': round(t, 2), 'verdicts': v})
    names = list(runs[0]['verdicts'])
    diff = []
    for name in names:
        vals = [r['verdicts'].get(name) for r in runs]
        if len(set(vals)) > 1:
            diff.append({'test': name, 'verdicts': vals})
    failed = sorted(n for n, v in runs[0]['verdicts'].items() if v == 'failed')
    data = {
        'runs': runs,
        'tests_per_run': [r['tests'] for r in runs],
        'times_s': [r['time_s'] for r in runs],
        'verdicts_identical': not diff,
        'diff': diff,
        'failed_in_all_runs': failed,
    }
    # 输出与输入同一目录：跑的是哪一轮证据，对照表就落在那一轮旁边，别落到别的周目录去。
    label = '-'.join(Path(x).stem.replace('run-', '') for x in paths)  # 例如 p-q
    target = Path(paths[0]).parent / ('compare-' + label + '.json')
    data['target'] = target.name
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print('runs=%d tests=%s times=%s' % (len(runs), data['tests_per_run'], data['times_s']))
    print('verdicts_identical=%s diff=%d' % (data['verdicts_identical'], len(diff)))
    print('failed:', failed)
    print('written:', target)


if __name__ == '__main__':
    main(sys.argv[1:])