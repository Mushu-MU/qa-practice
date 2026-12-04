# -*- coding: utf-8 -*-
"""用例表自检：编号唯一 / 执行结果非空 / 截图引用与编号一一对应 / 预期结果无模糊词。
同时打印每个 sheet 的用例数与截图数（数字一律从这里取，不凭记忆）。
"""
import hashlib, os, re, sys
import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(BASE, "测试用例-电商V1.xlsx")
SHOT_DIR = os.path.join(BASE, "screenshots")
SHEETS = ["测试用例", "saucedemo", "petstore"]
DEF_SHEET = "saucedemo-DEF"
FUZZY = ["显示正常", "无异常", "一切正常", "正常显示"]
ID_RE = re.compile(r"^(TC|SW)-[A-Z]+-\d+$")
SHOT_RE = re.compile(r"^((?:TC|SW)-[A-Z]+-\d+)(?:-?[a-z]+)*\.png$")
ALLOWED_DEF = ("预设注入缺陷", "观测项")

errors, stats, all_ids = [], {}, set()

def check_sheet(ws, name):
    st = stats.setdefault(name, {"total": 0, "pass": 0, "fail": 0, "block": 0, "ids": set()})
    ids = {}
    for r in range(2, ws.max_row + 1):
        cid = (ws.cell(r, 1).value or "").strip()
        if not cid:
            continue
        st["total"] += 1
        all_ids.add(cid)
        st["ids"].add(cid)
        if not ID_RE.match(cid):
            errors.append("[%s]第%d行 编号格式不规范：%s" % (name, r, cid))
        if cid in ids:
            errors.append("[%s]第%d行 编号重复：%s（首见第%d行）" % (name, r, cid, ids[cid]))
        ids[cid] = r
        res = (ws.cell(r, 9).value or "").strip()
        exp = (ws.cell(r, 7).value or "")
        if not res:
            errors.append("[%s]第%d行 %s：执行结果为空" % (name, r, cid))
            continue
        for w in FUZZY:
            if w in exp:
                errors.append("[%s]第%d行 %s：预期结果出现模糊词「%s」" % (name, r, cid, w))
        if res.startswith("通过"):
            st["pass"] += 1
        elif res.startswith("失败"):
            st["fail"] += 1
            if "：" not in res and ":" not in res:
                errors.append("[%s]第%d行 %s：失败未写具体现象" % (name, r, cid))
        elif res.startswith("阻塞"):
            st["block"] += 1
            if len(res) < 8:
                errors.append("[%s]第%d行 %s：阻塞原因过于笼统" % (name, r, cid))
        else:
            errors.append("[%s]第%d行 %s：执行结果既非通过/失败/阻塞：%s" % (name, r, cid, res[:20]))
        for ref in re.findall(r"(?:TC|SW)-[A-Z]+-\d+", res):
            if ref != cid:
                errors.append("[%s]第%d行 %s：执行结果引用了别人的编号 %s（错位）" % (name, r, cid, ref))
        for evf in re.findall(r"证据/[^\s；，。]+?\.json", res):
            if not os.path.exists(os.path.join(BASE, evf)):
                errors.append("[%s]第%d行 %s：证据文件缺失 %s" % (name, r, cid, evf))
        for shot in re.findall(r"((?:TC|SW)-[A-Z]+-\d+[a-z]?)\.png", res):
            if not os.path.exists(os.path.join(SHOT_DIR, shot + ".png")):
                errors.append("[%s]第%d行 %s：截图缺失 %s.png" % (name, r, cid, shot))

def check_def_sheet(ws, name):
    st = stats.setdefault(name, {"total": 0, "pass": 0, "fail": 0, "block": 0, "ids": set()})
    ids = {}
    for r in range(2, ws.max_row + 1):
        cid = (ws.cell(r, 1).value or "").strip()
        if not cid:
            continue
        st["total"] += 1
        all_ids.add(cid)
        st["ids"].add(cid)
        if not ID_RE.match(cid):
            errors.append("[%s]第%d行 编号格式不规范：%s" % (name, r, cid))
        if cid in ids:
            errors.append("[%s]第%d行 编号重复：%s（首见第%d行）" % (name, r, cid, ids[cid]))
        ids[cid] = r
        title, acct, steps, exp, actual, ctrl, kind, shots = [
            (ws.cell(r, c).value or "").strip() for c in range(2, 10)]
        if kind.startswith("预设注入缺陷"):
            st["preset"] = st.get("preset", 0) + 1
        else:
            st["obs"] = st.get("obs", 0) + 1
        if not title:
            errors.append("[%s]第%d行 %s：缺陷标题为空" % (name, r, cid))
        if not acct:
            errors.append("[%s]第%d行 %s：账号列为空（必须写明实验组与对照组）" % (name, r, cid))
        if "对照" not in acct:
            errors.append("[%s]第%d行 %s：账号列未标明对照组" % (name, r, cid))
        if len(steps) < 10:
            errors.append("[%s]第%d行 %s：操作步骤过短，无法照着重现" % (name, r, cid))
        if not exp:
            errors.append("[%s]第%d行 %s：预期为空" % (name, r, cid))
        for w in FUZZY:
            if w in exp:
                errors.append("[%s]第%d行 %s：预期出现模糊词「%s」" % (name, r, cid, w))
        if not actual:
            errors.append("[%s]第%d行 %s：实际为空" % (name, r, cid))
        if not ctrl:
            errors.append("[%s]第%d行 %s：对照组结果为空（没有对照就无法归因）" % (name, r, cid))
        if not kind.startswith(ALLOWED_DEF):
            errors.append("[%s]第%d行 %s：归类必须是「预设注入缺陷」或「观测项」，实为 %s" % (name, r, cid, kind))
        if "无差异" not in actual and "不成立" not in title and not kind.startswith("预设注入缺陷"):
            errors.append("[%s]第%d行 %s：非预设注入条目必须在标题或实际里说明无差异" % (name, r, cid))
        for shot in re.findall(r"((?:TC|SW)-[A-Z]+-\d+(?:-?[a-z])?)\.png", shots):
            if not os.path.exists(os.path.join(SHOT_DIR, shot + ".png")):
                errors.append("[%s]第%d行 %s：截图缺失 %s.png" % (name, r, cid, shot))

def res_of(ws, r):
    return ""

wb = openpyxl.load_workbook(XLSX)
for name in SHEETS:
    if name not in wb.sheetnames:
        errors.append("缺少 sheet：%s" % name)
        continue
    check_sheet(wb[name], name)
if DEF_SHEET in wb.sheetnames:
    check_def_sheet(wb[DEF_SHEET], DEF_SHEET)
else:
    errors.append("缺少 sheet：%s" % DEF_SHEET)

files = {}
for fn in sorted(os.listdir(SHOT_DIR)):
    m = SHOT_RE.match(fn)
    if not m:
        continue
    base_id = m.group(1)
    files.setdefault(base_id, []).append(fn)
    if base_id not in all_ids:
        errors.append("孤儿截图：%s 找不到对应用例" % fn)

def distinct_pictures(names):
    seen = set()
    for fn in names:
        with open(os.path.join(SHOT_DIR, fn), "rb") as fh:
            seen.add(hashlib.sha256(fh.read()).hexdigest())
    return len(seen)

for name in list(stats.keys()):
    st = stats.get(name)
    if not st:
        continue
    own = [f for k, v in files.items() for f in v if k in st["ids"]]
    extra = [f for f in own if re.sub(r"(?:-?[a-z]+)*\.png$", "", f) not in st["ids"]]
    if name == DEF_SHEET:
        print("[%s] 条目 %d｜预设注入 %d｜观测项 %d｜截图 %d 个文件（去重后 %d 个不同画面）%s" % (
            name, st["total"], st.get("preset", 0), st.get("obs", 0), len(own), distinct_pictures(own),
            ("（多出一图：%s）" % "、".join(extra)) if extra else ""))
        continue
    print("[%s] 用例 %d｜通过 %d｜失败 %d｜阻塞 %d｜截图 %d 个文件（去重后 %d 个不同画面）%s" % (
        name, st["total"], st["pass"], st["fail"], st["block"], len(own), distinct_pictures(own),
        ("（多出一图：%s）" % "、".join(extra)) if extra else ""))

if errors:
    print("发现 %d 个问题：" % len(errors))
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("自检通过：编号唯一且格式规范、执行结果全填、截图引用与编号一一对应、预期结果无模糊词、对照组结果齐全")
print("提醒：截图按「个文件 / 不同画面」两个数一起报，不把文件数当证据数")
