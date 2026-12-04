# -*- coding: utf-8 -*-
"""把 _w3d1_expectations.json 的预期与 证据/pytest/PETSTORE-0xx.json 的实测合并，写入 xlsx 的 petstore sheet（9 列）。
预期列只来自执行前落盘的 expectations，执行结果只来自证据 JSON，避免两边数字漂移。"""
import json, os, sys
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(BASE, "测试用例-电商V1.xlsx")
EXPS = [os.path.join(BASE, "_w3d1_expectations.json"), os.path.join(BASE, "_w3d2_expectations.json")]
EVID = os.path.join(BASE, "证据", "pytest")
SHEET = "petstore"
HEADERS = ["用例编号", "模块", "功能点", "用例标题", "前置条件", "操作步骤", "预期结果", "优先级", "执行结果"]
WIDTHS = [16, 14, 12, 34, 30, 52, 52, 10, 34]


def main():
    cases = []
    for path in EXPS:
        with open(path, encoding="utf-8") as f:
            cases.extend(json.load(f)["cases"])
    wb = openpyxl.load_workbook(XLSX)
    if SHEET in wb.sheetnames:
        del wb[SHEET]
    ws = wb.create_sheet(SHEET)
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for i, h in enumerate(HEADERS, 1):
        c = ws.cell(1, i, h)
        c.font = Font(bold=True, color="FFFFFF", size=11)
        c.fill = PatternFill("solid", fgColor="2F5597")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
        ws.column_dimensions[get_column_letter(i)].width = WIDTHS[i - 1]
    ws.row_dimensions[1].height = 24
    ws.freeze_panes = "A2"
    for idx, case in enumerate(cases, 2):
        cid = case["id"]
        ev_path = os.path.join(EVID, "PETSTORE-" + cid.split("-")[-1] + ".json")
        with open(ev_path, encoding="utf-8") as f:
            ev = json.load(f)
        verdict = ev["verdict"]
        result = verdict + "；主证据：证据/pytest/PETSTORE-" + cid.split("-")[-1] + ".json"
        row = [cid, case["module"], case["feature"], case["title"], case["precondition"],
               case["steps"], case["expected"], case["priority"], result]
        for i, v in enumerate(row, 1):
            c = ws.cell(idx, i, v)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = border
            c.font = Font(size=11)
        ws.row_dimensions[idx].height = 110
    wb.save(XLSX)
    print("写入", SHEET, "行数", ws.max_row, "列数", ws.max_column)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()