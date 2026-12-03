# -*- coding: utf-8 -*-
import json, os, re, sys, time, hashlib
sys.path.insert(0, r"D:\qa-practice")
from _cdp import S

OUT = r"D:\qa-practice\证据\SW-CHECKOUT-complete-page-dom.json"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

NORM_JS = """(function(){
  var h = document.documentElement.outerHTML;
  h = h.replace(/\\sdata-reactroot(="[^"]*")?/g, '');
  return h;
})()"""

def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

s = S()
res = {"collected_at": time.strftime("%Y-%m-%d %H:%M:%S"),
       "chrome": s.js("navigator.userAgent"),
       "normalization": "取 document.documentElement.outerHTML，仅移除 React 注入的 data-reactroot 属性，其余原样（不改空白、不改 id）",
       "pages": {}}

s.nav("https://www.saucedemo.com/", 2.0)
s.js("localStorage.clear(); sessionStorage.clear(); location.reload()"); time.sleep(2.0)
s.fill("#user-name", "standard_user"); s.fill("#password", "secret_sauce")
s.js("document.querySelector('#login-button').click()"); time.sleep(1.3)

def to_complete(n_items):
    s.nav("https://www.saucedemo.com/inventory.html", 1.5)
    s.js("[...document.querySelectorAll('.btn_inventory')].slice(0,%d).forEach(b=>b.click())" % n_items); time.sleep(0.9)
    s.nav("https://www.saucedemo.com/cart.html", 1.5)
    s.js("document.querySelector('#checkout').click()"); time.sleep(1.2)
    s.fill("#first-name", "Zhang"); s.fill("#last-name", "San"); s.fill("#postal-code", "100000")
    s.js("document.querySelector('#continue').click()"); time.sleep(1.2)
    s.js("document.querySelector('#finish').click()"); time.sleep(1.6)
    return {"path": s.js("location.pathname"),
            "h2": (s.js("(document.querySelector('.complete-header')||{}).textContent||''") or "").strip(),
            "innerText": str(s.js("document.body.innerText")),
            "raw_html": str(s.js("document.documentElement.outerHTML")),
            "norm_html": str(s.js(NORM_JS))}

norm1 = to_complete(1)
s.js("localStorage.removeItem('cart-contents'); location.href='https://www.saucedemo.com/inventory.html'"); time.sleep(1.6)
norm0 = to_complete(0)

for name, d in (("normal_1_item", norm1), ("empty_cart", norm0)):
    res["pages"][name] = {
        "path": d["path"], "h2": d["h2"],
        "innerText_len": len(d["innerText"]), "innerText_sha256": sha(d["innerText"]),
        "raw_html_len": len(d["raw_html"]), "raw_html_sha256": sha(d["raw_html"]),
        "norm_html_len": len(d["norm_html"]), "norm_html_sha256": sha(d["norm_html"]),
        "norm_html_head": d["norm_html"][:300],
    }

res["comparison"] = {
  "innerText_equal": res["pages"]["normal_1_item"]["innerText_sha256"] == res["pages"]["empty_cart"]["innerText_sha256"],
  "raw_html_equal": res["pages"]["normal_1_item"]["raw_html_sha256"] == res["pages"]["empty_cart"]["raw_html_sha256"],
  "norm_html_equal": res["pages"]["normal_1_item"]["norm_html_sha256"] == res["pages"]["empty_cart"]["norm_html_sha256"],
  "raw_html_len": [res["pages"]["normal_1_item"]["raw_html_len"], res["pages"]["empty_cart"]["raw_html_len"]],
  "norm_html_len": [res["pages"]["normal_1_item"]["norm_html_len"], res["pages"]["empty_cart"]["norm_html_len"]],
}
s.close()

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res["comparison"], ensure_ascii=False))
print("norm sha1", res["pages"]["normal_1_item"]["norm_html_sha256"][:16], "sha0", res["pages"]["empty_cart"]["norm_html_sha256"][:16])
print("WROTE", OUT)
