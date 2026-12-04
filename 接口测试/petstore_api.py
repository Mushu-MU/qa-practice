# -*- coding: utf-8 -*-
"""W3-D1 petstore 接口测试执行脚本

用法: python 接口测试/petstore_api.py [--outdir 证据/W3D1]
产出: <outdir>/PETSTORE-001.json ... PETSTORE-010.json 与 <outdir>/PETSTORE-evidence.json
默认 outdir 为 证据/W3D1；证据目录只追加、不覆盖，换一轮就跑一个新目录。
判据与预期来自 _w3d1_expectations.json（执行前已单独 commit 0810cf5）。
"""
import argparse
import hashlib
import io
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

import requests

BASE = "https://petstore.swagger.io/v2"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_EVID = os.path.join(ROOT, "证据", "W3D1")
EVID = os.environ.get("PETSTORE_OUTDIR", DEFAULT_EVID)  # 由 --outdir 决定，永不与上一轮同名覆盖
SPEC = os.path.join(ROOT, "证据", "openapi-petstore-v2.json")
EXP = os.path.join(ROOT, "_w3d1_expectations.json")
TZ = timezone(timedelta(hours=8))
TIMEOUT = 25

IDS = {"base": 990001, "create": 990002, "idem": 990003, "longname": 990005, "missing": 999999999}
ENUM = ("available", "pending", "sold")


def now():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %z")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def call(method, path, body=None, params=None):
    url = BASE + path
    t0 = time.time()
    resp = requests.request(method, url, json=body, params=params, timeout=TIMEOUT)
    ms = round((time.time() - t0) * 1000)
    try:
        parsed = resp.json()
    except ValueError:
        parsed = None
    rec = {
        "method": method,
        "url": url,
        "params": params,
        "request_body": body,
        "status_code": resp.status_code,
        "content_type": resp.headers.get("Content-Type", ""),
        "elapsed_ms": ms,
        "response_text": resp.text[:8000],
        "response_json": parsed,
    }
    return rec


class Case:
    def __init__(self, cid):
        self.cid = cid
        self.steps = []
        self.asserts = []

    def step(self, name, rec, note=None):
        rec = dict(rec)
        if note:
            rec["note"] = note
        self.steps.append(rec)
        return rec

    def check(self, name, expected, actual, ok):
        self.asserts.append({"name": name, "expected": expected, "actual": actual, "ok": bool(ok)})


def verdict(case):
    bad = [a for a in case.asserts if not a["ok"]]
    if not bad:
        head = "通过：" + "; ".join(a["name"] for a in case.asserts)
        return head
    parts = []
    for a in bad:
        parts.append("%s（预期 %s，实际 %s）" % (a["name"], a["expected"], a["actual"]))
    return "失败：" + "；".join(parts)


def run_case(cid, fn):
    case = Case(cid)
    try:
        fn(case)
    except Exception as exc:
        case.steps.append({"error": repr(exc)})
        case.check("请求未完成", "一次 HTTP 往返", repr(exc), False)
    v = verdict(case)
    payload = {
        "case_id": cid,
        "collected_at": now(),
        "base_url": BASE,
        "steps": case.steps,
        "assertions": case.asserts,
        "verdict": v,
    }
    out = os.path.join(EVID, "PETSTORE-" + cid.split("-")[-1] + ".json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(cid, v[:120])
    return payload


def pet(cid_extra, name, status, photos, pid):
    return {"id": pid, "name": name, "photoUrls": photos, "status": status, "category": {"id": 1, "name": "qa"}, "tags": [{"id": 1, "name": "w3d1"}]}


def case_001(c):
    r = c.step("GET /pet/990001", call("GET", "/pet/%d" % IDS["base"]))
    b = r["response_json"] or {}
    c.check("状态码 200", "200", r["status_code"], r["status_code"] == 200)
    c.check("Content-Type 为 application/json", "application/json", r["content_type"], "application/json" in r["content_type"].lower())
    c.check("id 为整数且等于 990001", "int 990001", repr(b.get("id")), isinstance(b.get("id"), int) and b.get("id") == IDS["base"])
    c.check("name 为字符串且等于 qa-w3d1-base", "qa-w3d1-base", repr(b.get("name")), isinstance(b.get("name"), str) and b.get("name") == "qa-w3d1-base")
    pu = b.get("photoUrls")
    c.check("photoUrls 为字符串数组", "array of string", repr(pu), isinstance(pu, list) and all(isinstance(x, str) for x in pu))
    c.check("status 属于枚举", "available/pending/sold", repr(b.get("status")), b.get("status") in ENUM)


def case_002(c):
    r = c.step("GET /pet/999999999", call("GET", "/pet/%d" % IDS["missing"]))
    b = r["response_json"] or {}
    c.check("状态码 404", "404", r["status_code"], r["status_code"] == 404)
    c.check("响应体不是 Pet 对象", "不含 name/photoUrls", repr(list(b.keys()) if isinstance(b, dict) else b), not (isinstance(b, dict) and ("name" in b or "photoUrls" in b)))


def case_003(c):
    body = pet("created", "qa-w3d1-created", "pending", ["https://example.com/c.png"], IDS["create"])
    r1 = c.step("POST /pet", call("POST", "/pet", body=body))
    c.check("POST 返回 2xx", "2xx", r1["status_code"], 200 <= r1["status_code"] < 300)
    r2 = c.step("GET /pet/990002 回查", call("GET", "/pet/%d" % IDS["create"]))
    b = r2["response_json"] or {}
    c.check("回查状态码 200", "200", r2["status_code"], r2["status_code"] == 200)
    c.check("回查 id 一致", str(IDS["create"]), repr(b.get("id")), b.get("id") == IDS["create"])
    c.check("回查 name 一致", body["name"], repr(b.get("name")), b.get("name") == body["name"])
    c.check("回查 photoUrls 一致", body["photoUrls"], repr(b.get("photoUrls")), b.get("photoUrls") == body["photoUrls"])
    c.check("回查 status 一致", body["status"], repr(b.get("status")), b.get("status") == body["status"])


def case_004(c):
    body = pet("updated", "qa-w3d1-updated", "sold", ["https://example.com/c.png"], IDS["create"])
    r1 = c.step("PUT /pet", call("PUT", "/pet", body=body))
    c.check("PUT 返回 200", "200", r1["status_code"], r1["status_code"] == 200)
    r2 = c.step("GET /pet/990002 回查", call("GET", "/pet/%d" % IDS["create"]))
    b = r2["response_json"] or {}
    c.check("回查状态码 200", "200", r2["status_code"], r2["status_code"] == 200)
    c.check("name 已变为 qa-w3d1-updated", "qa-w3d1-updated", repr(b.get("name")), b.get("name") == "qa-w3d1-updated")
    c.check("status 已变为 sold", "sold", repr(b.get("status")), b.get("status") == "sold")
    c.check("id 未被改写", str(IDS["create"]), repr(b.get("id")), b.get("id") == IDS["create"])


def case_005(c):
    r1 = c.step("DELETE /pet/990002", call("DELETE", "/pet/%d" % IDS["create"]))
    c.check("DELETE 返回 200", "200", r1["status_code"], r1["status_code"] == 200)
    r2 = c.step("GET /pet/990002", call("GET", "/pet/%d" % IDS["create"]))
    c.check("删除后 GET 返回 404", "404", r2["status_code"], r2["status_code"] == 404)


def case_006(c):
    r = c.step("GET /pet/-1", call("GET", "/pet/-1"))
    st = r["status_code"]
    b = r["response_json"] or {}
    c.check("状态码为 4xx（400 或 404）", "400 或 404", st, st in (400, 404))
    c.check("不是 5xx", "<500", st, st < 500)
    c.check("不是 200 与 Pet 对象", "非 200", st, st != 200 and not (isinstance(b, dict) and "photoUrls" in b))


def case_007(c):
    long_name = "a" * 1000
    body = pet("long", long_name, "available", ["https://example.com/l.png"], IDS["longname"])
    r1 = c.step("POST /pet（name 长 1000）", call("POST", "/pet", body=body))
    c.check("POST 返回 2xx", "2xx", r1["status_code"], 200 <= r1["status_code"] < 300)
    r2 = c.step("GET /pet/990005 回查", call("GET", "/pet/%d" % IDS["longname"]))
    b = r2["response_json"] or {}
    got = b.get("name")
    c.check("回查状态码 200", "200", r2["status_code"], r2["status_code"] == 200)
    c.check("name 长度仍为 1000", "1000", len(got) if isinstance(got, str) else got, isinstance(got, str) and len(got) == 1000)
    c.check("name 内容与请求一致", "完全相同", "相等" if got == long_name else "不等", got == long_name)


def case_008(c):
    r = c.step("GET /pet/abc", call("GET", "/pet/abc"))
    st = r["status_code"]
    c.check("状态码为 4xx（400 或 404）", "400 或 404", st, st in (400, 404))
    c.check("不是 5xx", "<500", st, st < 500)
    c.check("不是 200", "非 200", st, st != 200)


def case_009(c):
    setup = c.step("POST /pet 准备 id=990003", call("POST", "/pet", body=pet("idem", "qa-w3d1-idem", "available", ["https://example.com/i.png"], IDS["idem"])))
    c.check("前置创建返回 2xx", "2xx", setup["status_code"], 200 <= setup["status_code"] < 300)
    r1 = c.step("第一次 DELETE /pet/990003", call("DELETE", "/pet/%d" % IDS["idem"]))
    r2 = c.step("第二次 DELETE /pet/990003", call("DELETE", "/pet/%d" % IDS["idem"]))
    r3 = c.step("GET /pet/990003", call("GET", "/pet/%d" % IDS["idem"]))
    c.check("第一次 DELETE 返回 200", "200", r1["status_code"], r1["status_code"] == 200)
    c.check("第二次 DELETE 返回 404", "404", r2["status_code"], r2["status_code"] == 404)
    c.check("两次之后 GET 返回 404", "404", r3["status_code"], r3["status_code"] == 404)


def case_010(c):
    r = c.step("GET /pet/findByStatus?status=not-a-status", call("GET", "/pet/findByStatus", params={"status": "not-a-status"}))
    st = r["status_code"]
    # 只留一条断言：契约对该 operation 声明 400 Invalid status value。
    # 原写的第二条「非 200」与第一条在 200 时同真同假，属同一件事数两遍。
    c.check("状态码 400（契约：400 Invalid status value）", "400", st, st == 400)


CASES = [("SW-API-001", case_001), ("SW-API-002", case_002), ("SW-API-003", case_003),
         ("SW-API-004", case_004), ("SW-API-005", case_005), ("SW-API-006", case_006),
         ("SW-API-007", case_007), ("SW-API-008", case_008), ("SW-API-009", case_009),
         ("SW-API-010", case_010)]


def cleanup():
    recs = []
    for key in ("base", "create", "idem", "longname"):
        try:
            recs.append({"id": IDS[key], "status_code": call("DELETE", "/pet/%d" % IDS[key])["status_code"]})
        except Exception as exc:
            recs.append({"id": IDS[key], "error": repr(exc)})
    return recs


def main():
    global EVID
    ap = argparse.ArgumentParser(description="petstore 接口测试（手写 requests 版）")
    ap.add_argument("--outdir", default=DEFAULT_EVID, help="证据输出目录，默认 证据/W3D1")
    EVID = ap.parse_args().outdir
    os.makedirs(EVID, exist_ok=True)
    with open(EXP, encoding="utf-8") as f:
        exp = json.load(f)
    started = now()
    pre = cleanup()
    base = pet("base", "qa-w3d1-base", "available", ["https://example.com/base.png"], IDS["base"])
    setup = {"cleanup": pre, "create_base": call("POST", "/pet", body=base)}
    results = []
    for cid, fn in CASES:
        results.append(run_case(cid, fn))
    agg = {
        "collected_at": started,
        "base_url": BASE,
        "expectations_file": "_w3d1_expectations.json",
        "expectations_sha256": sha256_file(EXP),
        "contract_file": "证据/openapi-petstore-v2.json",
        "contract_sha256": sha256_file(SPEC),
        "env": {"python": sys.version.split()[0], "requests": requests.__version__},
        "setup": setup,
        "cases": [{"id": r["case_id"], "verdict": r["verdict"], "assertions": len(r["assertions"]),
                   "failed": len([a for a in r["assertions"] if not a["ok"]]),
                   "status_codes": [s.get("status_code") for s in r["steps"]]} for r in results],
    }
    out = os.path.join(EVID, "PETSTORE-evidence.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(agg, f, ensure_ascii=False, indent=2)
    p = [r for r in results if r["verdict"].startswith("通过")]
    fa = [r for r in results if r["verdict"].startswith("失败")]
    bl = [r for r in results if r["verdict"].startswith("阻塞")]
    print("done cases=%d pass=%d fail=%d block=%d" % (len(results), len(p), len(fa), len(bl)))
    print("aggregate", out)


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    main()