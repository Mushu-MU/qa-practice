# -*- coding: utf-8 -*-
'''CI 门禁：允许已登记缺陷失败，其它任何失败、或已登记缺陷不再失败，都要红。'''
import sys
import xml.etree.ElementTree as ET

# 已登记失败（每一条都必须写明用例编号与理由；新增之前先确认它是真实差异，不是把断言改绿）：
#   test_010_visual_user_layout_matches_standard  -> SW-LOGIN-010（visual_user 购物车图标偏移，预设视觉缺陷）
#   test_011_back_after_logout_shows_no_error      -> SW-LOGIN-011（登出后后退出现 Epic sadface 报错，与 W2 手工一致）
#   test_010_cart_not_shared_across_sessions       -> SW-CART-010（同 profile 删 Cookie 后角标仍为 3，
#                                                     cart-contents 存在 localStorage；与 W2 手工结论一致，
#                                                     全新 profile 为 0。不改断言凑绿）
#   test_010_empty_cart_checkout_is_blocked        -> SW-CHECKOUT-010 / DEF-S1-02（空车可直接进结算并 0 元下单，W2 手工同为失败）
#   test_013_problem_user_full_chain               -> SW-CHECKOUT-011 附加 / DEF-S1-03（problem_user 结算表单写入不全：
#                                                     First Name 只剩最后一个字符、Last Name 为空，链路在 step-one 断掉；
#                                                     属站点预设注入，不计个人发现，但必须显式登记才允许它失败）
KNOWN = {
    'test_010_visual_user_layout_matches_standard',
    'test_011_back_after_logout_shows_no_error',
    'test_010_cart_not_shared_across_sessions',
    'test_010_empty_cart_checkout_is_blocked',
    'test_013_problem_user_full_chain',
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
    print('仅剩已登记缺陷 SW-LOGIN-010 / SW-LOGIN-011 / SW-CART-010 / SW-CHECKOUT-010(DEF-S1-02) / DEF-S1-03 失败，门禁通过')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))