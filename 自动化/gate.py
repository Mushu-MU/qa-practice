# -*- coding: utf-8 -*-
'''CI 门禁：允许已登记缺陷失败，其它任何失败、或已登记缺陷不再失败，都要红。'''
import sys
import xml.etree.ElementTree as ET

KNOWN = {
    'test_010_visual_user_layout_matches_standard',
    'test_011_back_after_logout_shows_no_error',
}


def main(path):
    cases = list(ET.parse(path).getroot().iter('testcase'))
    failed = {c.get('name') for c in cases if c.find('failure') is not None or c.find('error') is not None}
    print('tests=%d failed=%d' % (len(cases), len(failed)))
    print('failed:', sorted(failed))
    unexpected = failed - KNOWN
    missing = KNOWN - failed
    if unexpected:
        print('未登记的失败（必须修或显式登记）:', sorted(unexpected))
        return 1
    if missing:
        print('已登记缺陷不再失败，可能已修好：更新 KNOWN 与文档后再放行:', sorted(missing))
        return 1
    print('仅剩已登记缺陷 SW-LOGIN-010 / SW-LOGIN-011 失败，门禁通过')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))