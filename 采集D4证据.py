# -*- coding: utf-8 -*-
import io, json, os, sys, time
sys.path.insert(0, r"D:\qa-practice")
from _cdp import S

BASE = r"D:\qa-practice"
SHOT = os.path.join(BASE, "screenshots")
OUT = os.path.join(BASE, "证据", "SW-DEF-evidence.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
URL = "https://www.saucedemo.com/"

s = S()
res = {"collected_at": time.strftime("%Y-%m-%d %H:%M:%S"),
       "chrome": s.js("navigator.userAgent"),
       "control_account": "standard_user",
       "cases": {}}

def login(acct):
    s.nav(URL, 2.0)
    s.js("localStorage.clear(); sessionStorage.clear();")
    s.nav(URL, 1.8)
    s.fill("#user-name", acct); s.fill("#password", "secret_sauce")
    s.js("document.querySelector('#login-button').click()")
    time.sleep(1.2)

def clean_cart():
    s.nav(URL + "inventory.html", 1.2)
    s.js("localStorage.removeItem('cart-contents')")
    s.cmd("Page.reload"); time.sleep(1.2)

def shot(name):
    return s.shot(os.path.join(SHOT, name))

def c001():
    clean_cart()
    return {"srcs": s.j("[...document.querySelectorAll('.inventory_item_img img')].map(e=>e.getAttribute('src').split('/').pop())"),
            "unique_src_count": s.js("new Set([...document.querySelectorAll('.inventory_item_img img')].map(e=>e.getAttribute('src'))).size"),
            "widths": s.j("[...document.querySelectorAll('.inventory_item_img img')].map(e=>e.naturalWidth)"),
            "names": s.j("[...document.querySelectorAll('.inventory_item_name')].map(e=>e.textContent.trim())")}

def c002():
    clean_cart()
    s.js("(function(){var el=document.querySelector('.product_sort_container');"
         "var d=Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype,'value');"
         "d.set.call(el,'za');el.dispatchEvent(new Event('change',{bubbles:true}));})()")
    time.sleep(0.6)
    return {"sort_value": s.js("document.querySelector('.product_sort_container').value"),
            "names": s.j("[...document.querySelectorAll('.inventory_item_name')].map(e=>e.textContent.trim())")}

def c003():
    clean_cart()
    s.js("document.querySelectorAll('.btn_inventory')[0].click()"); time.sleep(0.6)
    return {"btn_texts": s.j("[...document.querySelectorAll('.btn_inventory')].map(e=>e.textContent.trim())"),
            "badge": s.js("(document.querySelector('.shopping_cart_badge')||{}).textContent||null")}

def c004():
    clean_cart()
    s.js("document.querySelectorAll('.btn_inventory')[0].click()"); time.sleep(0.5)
    s.nav(URL + "cart.html", 1.2)
    s.js("document.querySelector('#checkout').click()"); time.sleep(1.2)
    s.fill("#first-name", "Zhang"); s.fill("#postal-code", "100000"); s.fill("#last-name", "")
    s.js("document.querySelector('#continue').click()"); time.sleep(1.2)
    return {"path": s.js("location.pathname"),
            "error_count": s.js("document.querySelectorAll('[data-test=error]').length"),
            "error_text": (s.js("(document.querySelector('[data-test=error]')||{}).textContent||''") or "").strip()}

def c005():
    clean_cart()
    s.js("document.querySelectorAll('.btn_inventory')[0].click()"); time.sleep(0.5)
    s.nav(URL + "cart.html", 1.2)
    s.js("document.querySelector('#checkout').click()"); time.sleep(1.2)
    s.fill("#first-name", "Zhang"); s.fill("#last-name", "San"); s.fill("#postal-code", "100000")
    s.js("document.querySelector('#continue').click()"); time.sleep(1.2)
    path2 = s.js("location.pathname")
    s.js("document.querySelector('#finish').click()"); time.sleep(1.6)
    return {"step_two_path": path2, "path": s.js("location.pathname"),
            "h2": (s.js("(document.querySelector('.complete-header')||{}).textContent||''") or "").strip()}

def c006():
    clean_cart()
    r = s.j("(function(){var e=document.querySelector('.shopping_cart_link');var r=e.getBoundingClientRect();"
           "return {x:r.x,y:r.y,w:r.width,h:r.height};})()")
    vw = s.js("window.innerWidth")
    return {"rect": r, "inner_width": vw}

def c007():
    clean_cart()
    return {"img_rects": s.j("[...document.querySelectorAll('.inventory_item_img img')].map(e=>{var r=e.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)];})"),
            "imgs": s.j("[...document.querySelectorAll('.inventory_item_img img')].map(e=>e.getAttribute('src').split('/').pop())")}

def c008():
    s.nav(URL, 1.5)
    s.js("localStorage.clear(); sessionStorage.clear();")
    s.nav(URL, 1.5)
    s.fill("#user-name", "performance_glitch_user"); s.fill("#password", "secret_sauce")
    t0 = time.time()
    s.js("document.querySelector('#login-button').click()")
    path_switch = None
    roundtrips = []
    deadline = time.time() + 25
    while time.time() < deadline:
        rt0 = time.time()
        p = s.js("location.pathname")
        dt = time.time() - rt0
        roundtrips.append(round(dt, 3))
        if p == "/inventory.html" and path_switch is None:
            path_switch = round(time.time() - t0, 3)
            break
    # 路径变到 inventory 之后的第一次 JS 往返（页面已渲染但可能主线程仍忙）
    rt0 = time.time(); s.js("document.querySelectorAll('.inventory_item').length"); post = round(time.time() - rt0, 3)
    items = s.js("document.querySelectorAll('.inventory_item').length")
    return {"path_switch_s": path_switch, "first_js_roundtrips_s": roundtrips[:8],
            "post_load_roundtrip_s": post, "items": items}

def c009():
    clean_cart()
    s.js("[...document.querySelectorAll('.btn_inventory')].slice(0,2).forEach(b=>b.click())"); time.sleep(0.6)
    badge = s.js("(document.querySelector('.shopping_cart_badge')||{}).textContent||null")
    s.nav(URL + "cart.html", 1.4)
    return {"badge": badge,
            "cart_rows": s.js("document.querySelectorAll('.cart_item').length"),
            "rows": s.j("[...document.querySelectorAll('.cart_item')].map(r=>({name:(r.querySelector('.inventory_item_name')||{}).textContent||'',price:(r.querySelector('.inventory_item_price')||{}).textContent||''}))")}

CASES = {"SW-DEF-001": c001, "SW-DEF-002": c002, "SW-DEF-003": c003, "SW-DEF-004": c004,
         "SW-DEF-005": c005, "SW-DEF-006": c006, "SW-DEF-007": c007, "SW-DEF-009": c009}

def run_control():
    login("standard_user")
    for cid, fn in CASES.items():
        d = fn()
        d["screenshot"] = shot(cid + "-a.png")
        res["cases"].setdefault(cid, {})["control"] = d
    # 008 需要重新登录计时
    for cid, acct in (("SW-DEF-008", "standard_user"),):
        d = c008_for(acct)
        d["screenshot"] = shot(cid + "-a.png")
        res["cases"].setdefault(cid, {})["control"] = d

def c008_for(acct):
    # 复用 c008 但换账号
    s.nav(URL, 1.5)
    s.js("localStorage.clear(); sessionStorage.clear();")
    s.nav(URL, 1.5)
    s.fill("#user-name", acct); s.fill("#password", "secret_sauce")
    t0 = time.time()
    s.js("document.querySelector('#login-button').click()")
    path_switch = None; roundtrips = []
    deadline = time.time() + 40
    while time.time() < deadline:
        rt0 = time.time(); p = s.js("location.pathname"); dt = time.time() - rt0
        roundtrips.append(round(dt, 3))
        if p == "/inventory.html" and path_switch is None:
            path_switch = round(time.time() - t0, 3); break
    rt0 = time.time(); s.js("document.querySelectorAll('.inventory_item').length"); post = round(time.time() - rt0, 3)
    return {"path_switch_s": path_switch, "first_js_roundtrips_s": roundtrips[:8],
            "post_load_roundtrip_s": post, "items": s.js("document.querySelectorAll('.inventory_item').length")}

run_control()

EXPERIMENTS = {
  "problem_user": ["SW-DEF-001", "SW-DEF-002", "SW-DEF-003", "SW-DEF-009"],
  "error_user": ["SW-DEF-004", "SW-DEF-005"],
  "visual_user": ["SW-DEF-006", "SW-DEF-007"],
}
for acct, ids in EXPERIMENTS.items():
    login(acct)
    for cid in ids:
        d = CASES[cid]()
        d["screenshot"] = shot(cid + "-b.png")
        res["cases"].setdefault(cid, {})["experiment"] = d
        res["cases"][cid]["exp_account"] = acct

d = c008_for("performance_glitch_user")
d["screenshot"] = shot("SW-DEF-008-b.png")
res["cases"].setdefault("SW-DEF-008", {})["experiment"] = d
res["cases"]["SW-DEF-008"]["exp_account"] = "performance_glitch_user"
res["cases"]["SW-DEF-008"]["control"]["account"] = "standard_user"

s.close()
io.open(OUT, "w", encoding="utf-8", newline="\n").write(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
print("WROTE", OUT)
print(json.dumps({k: {"exp": v.get("experiment", {}).get("path") or v.get("experiment", {}).get("path_switch_s"),
                      "ctrl": v.get("control", {}).get("path") or v.get("control", {}).get("path_switch_s")} for k, v in res["cases"].items()}, ensure_ascii=False)[:600])
