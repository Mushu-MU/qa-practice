# -*- coding: utf-8 -*-
"""用例表自检：编号唯一 / 执行结果非空 / 截图引用与编号一致 / 预期结果不出现模糊词。
用法：python 校验用例表.py   退出码 0 = 全部通过
"""
import os, re, sys
import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(BASE, "测试用例-电商V1.xlsx")
SHOT_DIR = os.path.join(BASE, "screenshots")
FUZZY = ["显示正常", "无异常", "一切正常", "正常显示"]

ws = openpyxl.load_workbook(XLSX)["测试用例"]
errors, stats = [], {"total": 0, "pass": 0, "fail": 0, "block": 0}
ids = {}

for r in range(2, ws.max_row + 1):
    cid = (ws.cell(r, 1).value or "").strip()
    if not cid:
        continue
    stats["total"] += 1
    if cid in ids:
        errors.append("第%d行 编号重复：%s（首见第%d行）" % (r, cid, ids[cid]))
    ids[cid] = r
    res = (ws.cell(r, 9).value or "").strip()
    exp = (ws.cell(r, 7).value or "")
    if not res:
        errors.append("第%d行 %s：执行结果为空" % (r, cid))
        continue
    for w in FUZZY:
        if w in exp:
            errors.append("第%d行 %s：预期结果出现模糊词「%s」" % (r, cid, w))
    if res.startswith("通过"):
        stats["pass"] += 1
    elif res.startswith("失败"):
        stats["fail"] += 1
        if "：" not in res and ":" not in res:
            errors.append("第%d行 %s：失败未写具体现象" % (r, cid))
    elif res.startswith("阻塞"):
        stats["block"] += 1
        if len(res) < 8:
            errors.append("第%d行 %s：阻塞原因过于笼统" % (r, cid))
    else:
        errors.append("第%d行 %s：执行结果既非通过/失败/阻塞：%s" % (r, cid, res[:20]))
    for ref in re.findall(r"TC-[A-Z]+-\d+", res):
        if ref != re.match(r"(TC-[A-Z]+-\d+)", cid).group(1):
            errors.append("第%d行 %s：执行结果引用了别人的编号 %s（错位）" % (r, cid, ref))
    for shot in re.findall(r"(TC-[A-Z]+-\d+[a-z]?)\.png", res):
        if not os.path.exists(os.path.join(SHOT_DIR, shot + ".png")):
            errors.append("第%d行 %s：截图缺失 %s.png" % (r, cid, shot))

for name in sorted(os.listdir(SHOT_DIR)):
    m = re.match(r"^(TC-[A-Z]+-\d+)[a-z]?\.png$", name)
    if m and m.group(1) not in ids:
        errors.append("孤儿截图：%s 找不到对应用例" % name)

print("用例总数 %(total)d｜通过 %(pass)d｜失败 %(fail)d｜阻塞 %(block)d" % stats)
if errors:
    print("发现 %d 个问题：" % len(errors))
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("自检通过：编号唯一、执行结果全填、截图引用与编号一一对应、预期结果无模糊词")
