# -*- coding: utf-8 -*-
import json, os, sys, time, hashlib
sys.path.insert(0, r"D:\qa-practice")
from _cdp import S

OUT = r"D:\qa-practice\证据\SW-CHECKOUT-evidence.json"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

def cents(s):
    return int(round(float(s.replace("$", "").replace(",", "").strip()) * 100))

def money(s):
    g = lambda sel: (s.js("(document.querySelector(%r)||{}).textContent||''" % sel) or "").strip()
    sub, tax, tot = g("[data-test=subtotal-label]"), g("[data-test=tax-label]"), g("[data-test=total-label]")
    d = {"subtotal_text": sub, "tax_text": tax, "total_text": tot}
    for k, v in (("subtotal_c", sub), ("tax_c", tax), ("total_c", tot)):
        d[k] = cents(v.split("$")[-1]) if "$" in v else None
    return d

def add_one(s):
    s.js("document.querySelectorAll('.btn_inventory')[0].click()"); time.sleep(0.8)

def add_rest(s):
    s.js("[...document.querySelectorAll('.btn_inventory')].filter(b=>b.textContent.trim()==='Add to cart').forEach(b=>b.click())"); time.sleep(0.9)

s = S()
res = {"collected_at": time.strftime("%Y-%m-%d %H:%M:%S"), "chrome": s.js("navigator.userAgent"),
       "note": "D3 复核采集：同一套 CDP 脚本重放，输出脚本判据；截图只证发生过，判据在这里",
       "cases": {}}
C = res["cases"]

s.nav("https://www.saucedemo.com/", 2.0)
s.js("localStorage.clear(); sessionStorage.clear();")
s.nav("https://www.saucedemo.com/", 2.0)
s.fill("#user-name", "standard_user"); s.fill("#password", "secret_sauce")
s.js("document.querySelector('#login-button').click()"); time.sleep(1.2)
add_one(s)

s.nav("https://www.saucedemo.com/cart.html", 1.5)
s.js("document.querySelector('#checkout').click()"); time.sleep(1.2)
C["SW-CHECKOUT-001"] = {"path": s.js("location.pathname"), "doc_title": s.js("document.title"),
                        "h2": (s.js("(document.querySelector('.title')||{}).textContent||''") or "").strip(),
                        "input_ids": s.j("[...document.querySelectorAll('input')].map(e=>e.id)"),
                        "has_continue": bool(s.js("!!document.querySelector('#continue')"))}

def clear_all():
    for sel in ["#first-name", "#last-name", "#postal-code"]:
        s.fill(sel, "")

def err_state():
    return {"path": s.js("location.pathname"),
            "error_count": s.js("document.querySelectorAll('[data-test=error]').length"),
            "error_text": (s.js("(document.querySelector('[data-test=error]')||{}).textContent||''") or "").strip()}

clear_all(); s.fill("#last-name", "San"); s.fill("#postal-code", "100000")
s.js("document.querySelector('#continue').click()"); time.sleep(1.0)
C["SW-CHECKOUT-002"] = err_state()
clear_all(); s.fill("#first-name", "Zhang"); s.fill("#postal-code", "100000")
s.js("document.querySelector('#continue').click()"); time.sleep(1.0)
C["SW-CHECKOUT-003"] = err_state()
clear_all(); s.fill("#first-name", "Zhang"); s.fill("#last-name", "San")
s.js("document.querySelector('#continue').click()"); time.sleep(1.0)
C["SW-CHECKOUT-004"] = err_state()
clear_all(); s.js("document.querySelector('#continue').click()"); time.sleep(1.0)
C["SW-CHECKOUT-005"] = err_state()

s.fill("#first-name", "Zhang"); s.fill("#last-name", "San"); s.fill("#postal-code", "100000")
s.js("document.querySelector('#continue').click()"); time.sleep(1.2)
C["SW-CHECKOUT-006"] = {"path": s.js("location.pathname")}

prices = s.j("[...document.querySelectorAll('.cart_item .inventory_item_price')].map(e=>Math.round(parseFloat(e.textContent.replace('$',''))*100))") or []
m7 = money(s)
m7.update({"item_count": len(prices), "unit_prices_c": prices, "sum_unit_price_c": sum(prices)})
m7["diff_sum_vs_subtotal"] = m7["sum_unit_price_c"] - m7["subtotal_c"]
m7["diff_subtotal_tax_total"] = m7["subtotal_c"] + m7["tax_c"] - m7["total_c"]
m7["rate_tax_over_subtotal"] = round(m7["tax_c"] / m7["subtotal_c"], 6) if m7["subtotal_c"] else None
C["SW-CHECKOUT-007"] = m7

before = {"path": s.js("location.pathname"), "subtotal": m7["subtotal_text"], "tax": m7["tax_text"], "total": m7["total_text"],
          "summary_html_sha1": hashlib.sha1(str(s.js("document.querySelector('.summary_info').outerHTML")).encode()).hexdigest()}
s.cmd("Page.reload"); time.sleep(2.0)
m2 = money(s)
after = {"path": s.js("location.pathname"), "subtotal": m2["subtotal_text"], "tax": m2["tax_text"], "total": m2["total_text"],
         "summary_html_sha1": hashlib.sha1(str(s.js("document.querySelector('.summary_info').outerHTML")).encode()).hexdigest()}
C["SW-CHECKOUT-012"] = {"before": before, "after": after,
                        "all_strings_equal": all(before[k] == after[k] for k in ["path", "subtotal", "tax", "total", "summary_html_sha1"])}

badge_before = s.js("(document.querySelector('.shopping_cart_badge')||{}).textContent||null")
s.js("document.querySelector('#cancel').click()"); time.sleep(1.4)
C["SW-CHECKOUT-009"] = {"path_after": s.js("location.pathname"), "badge_before": badge_before,
                        "badge_after": s.js("(document.querySelector('.shopping_cart_badge')||{}).textContent||null"),
                        "cart_contents": s.js("localStorage.getItem('cart-contents')")}

add_rest(s)
s.nav("https://www.saucedemo.com/cart.html", 1.5)
s.js("document.querySelector('#checkout').click()"); time.sleep(1.2)
s.fill("#first-name", "Zhang"); s.fill("#last-name", "San"); s.fill("#postal-code", "100000")
s.js("document.querySelector('#continue').click()"); time.sleep(1.2)
prices8 = s.j("[...document.querySelectorAll('.cart_item .inventory_item_price')].map(e=>Math.round(parseFloat(e.textContent.replace('$',''))*100))") or []
m8 = money(s)
m8.update({"item_count": len(prices8), "unit_prices_c": prices8, "sum_unit_price_c": sum(prices8)})
m8["diff_sum_vs_subtotal"] = m8["sum_unit_price_c"] - m8["subtotal_c"]
m8["diff_subtotal_tax_total"] = m8["subtotal_c"] + m8["tax_c"] - m8["total_c"]
m8["rate_tax_over_subtotal"] = round(m8["tax_c"] / m8["subtotal_c"], 6) if m8["subtotal_c"] else None
m8["tax_at_8pct_c"] = int(round(m8["subtotal_c"] * 0.08))
m8["diff_tax_vs_8pct"] = m8["tax_at_8pct_c"] - m8["tax_c"]
C["SW-CHECKOUT-008"] = m8

s.js("document.querySelector('#finish').click()"); time.sleep(1.6)
n = {"path": s.js("location.pathname"),
     "h2": (s.js("(document.querySelector('.complete-header')||{}).textContent||''") or "").strip(),
     "text": (s.js("(document.querySelector('.complete-text')||{}).textContent||''") or "").strip(),
     "innerText_len": len(str(s.js("document.body.innerText"))),
     "innerText_sha256": hashlib.sha256(str(s.js("document.body.innerText")).encode()).hexdigest()}
s.js("document.querySelector('#back-to-products').click()"); time.sleep(1.6)
n.update({"path_after_back": s.js("location.pathname"),
          "badge_after_back": s.js("(document.querySelector('.shopping_cart_badge')||{}).textContent||null"),
          "remove_after_back": s.js("document.querySelectorAll('.btn_inventory').length"),
          "cart_contents_after_back": s.js("localStorage.getItem('cart-contents')")})
C["SW-CHECKOUT-011"] = n

s.js("localStorage.removeItem('cart-contents'); location.href='https://www.saucedemo.com/inventory.html'"); time.sleep(1.6)
st = {"cart_contents_cleared": s.js("localStorage.getItem('cart-contents')")}
s.nav("https://www.saucedemo.com/checkout-step-one.html", 1.6)
st["path"] = s.js("location.pathname")
st["form_rendered"] = bool(s.js("!!document.querySelector('#first-name')"))
s.fill("#first-name", "Zhang"); s.fill("#last-name", "San"); s.fill("#postal-code", "100000")
s.js("document.querySelector('#continue').click()"); time.sleep(1.3)
st["path_after_continue"] = s.js("location.pathname")
st["money"] = money(s)
s.js("document.querySelector('#finish').click()"); time.sleep(1.6)
e = {"path": s.js("location.pathname"),
     "h2": (s.js("(document.querySelector('.complete-header')||{}).textContent||''") or "").strip(),
     "innerText_len": len(str(s.js("document.body.innerText"))),
     "innerText_sha256": hashlib.sha256(str(s.js("document.body.innerText")).encode()).hexdigest()}
st["complete"] = e
st["complete_identical_to_normal"] = (e["innerText_sha256"] == n["innerText_sha256"])
st["complete_text_head"] = str(s.js("document.body.innerText"))[:300]
C["SW-CHECKOUT-010"] = st

s.close()
res["summary"] = {
  "replayed_all": True,
  "007": {"item_count": m7["item_count"], "diff_sum_vs_subtotal": m7["diff_sum_vs_subtotal"],
          "diff_subtotal_tax_total": m7["diff_subtotal_tax_total"], "rate": m7["rate_tax_over_subtotal"]},
  "008": {"item_count": m8["item_count"], "diff_sum_vs_subtotal": m8["diff_sum_vs_subtotal"],
          "diff_subtotal_tax_total": m8["diff_subtotal_tax_total"], "diff_tax_vs_8pct": m8["diff_tax_vs_8pct"],
          "rate": m8["rate_tax_over_subtotal"]},
  "012_refresh_identical": C["SW-CHECKOUT-012"]["all_strings_equal"],
  "010_complete_page_identical_to_normal": st["complete_identical_to_normal"],
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res["summary"], ensure_ascii=False))
print("WROTE", OUT)
