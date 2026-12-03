# -*- coding: utf-8 -*-
import io, json, os, sys, time
sys.path.insert(0, r"D:\qa-practice")
from _cdp import S
BASE = r"D:\qa-practice"; SHOT = os.path.join(BASE, "screenshots")
OUT = os.path.join(BASE, "证据", "SW-DEF-supplement.json")
URL = "https://www.saucedemo.com/"
s = S(); out = {"collected_at": time.strftime("%Y-%m-%d %H:%M:%S")}

def login(acct):
    s.nav(URL, 1.5); s.js("localStorage.clear(); sessionStorage.clear();")
    s.nav(URL, 1.2); s.fill("#user-name", acct); s.fill("#password", "secret_sauce")
    s.js("document.querySelector('#login-button').click()"); time.sleep(1.2)

def to_step_two(first, last, zipc, acct):
    login(acct)
    s.nav(URL + "inventory.html", 1.0); time.sleep(0.4)
    s.js("document.querySelectorAll('.btn_inventory')[0].click()"); time.sleep(0.5)
    s.nav(URL + "cart.html", 1.0); s.js("document.querySelector('#checkout').click()"); time.sleep(1.2)
    s.fill("#first-name", first); s.fill("#last-name", last); s.fill("#postal-code", zipc)
    s.js("document.querySelector('#continue').click()"); time.sleep(1.2)
    return s.js("location.pathname")

# A. error_user：Last Name 留空，能否一路下单成功
p1 = to_step_two("Zhang", "", "100000", "error_user")
out["error_user_empty_last_name_step2"] = {"path_after_continue": p1}
if p1.endswith("step-two.html"):
    s.js("document.querySelector('#finish').click()"); time.sleep(1.8)
    out["error_user_empty_last_name_step2"]["path_after_finish"] = s.js("location.pathname")
    out["error_user_empty_last_name_step2"]["h2"] = (s.js("(document.querySelector('.complete-header')||{}).textContent||''") or "").strip()
    out["error_user_empty_last_name_step2"]["screenshot"] = s.shot(os.path.join(SHOT, "SW-DEF-004-c.png"))

# B. error_user：字段齐全时点 Finish 的报错原文
for i in range(2):
    p2 = to_step_two("Zhang", "San", "100000", "error_user")
    out.setdefault("error_user_finish", {}).setdefault("attempts", []).append({"step_two_path": p2})
    s.js("document.querySelector('#finish').click()"); time.sleep(2.0)
    a = out["error_user_finish"]["attempts"][i]
    a["path_after_finish"] = s.js("location.pathname")
    a["error_nodes"] = s.js("document.querySelectorAll('[data-test=error]').length")
    a["error_text"] = (s.js("(document.querySelector('[data-test=error]')||{}).textContent||''") or "").strip()
    a["h2"] = (s.js("(document.querySelector('.complete-header')||{}).textContent||''") or "").strip()
    if i == 0:
        a["screenshot"] = s.shot(os.path.join(SHOT, "SW-DEF-005-c.png"))

# C. 对照：standard_user 同样字段齐全
p3 = to_step_two("Zhang", "San", "100000", "standard_user")
out.setdefault("control_finish", {}).update({"step_two_path": p3})
s.js("document.querySelector('#finish').click()"); time.sleep(1.8)
out["control_finish"]["path_after_finish"] = s.js("location.pathname")
out["control_finish"]["h2"] = (s.js("(document.querySelector('.complete-header')||{}).textContent||''") or "").strip()

s.close()
io.open(OUT, "w", encoding="utf-8", newline="\n").write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(out, ensure_ascii=False, indent=2))
