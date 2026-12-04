# -*- coding: utf-8 -*-
"""W3-D2：petstore v2 接口用例 pytest 版（SW-API-001..012）。

预期来自 证据/openapi-petstore-v2.json 与 _w3d1_expectations.json / _w3d2_expectations.json，
两份 expectations 均在执行前落盘并单独 commit。每个 test 只判一条现象，assert 直接写，不用自造 check 框架。
运行：pytest 接口测试/test_petstore.py --outdir=证据/W3D2 --junitxml=证据/W3D2/pytest-w3d2.xml -v
（--outdir 由同目录 conftest.py 注册；默认 证据/W3D2。证据目录只追加、不覆盖。）
"""
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone

import pytest
import requests

BASE = "https://petstore.swagger.io/v2"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_EVID = os.path.join(ROOT, "证据", "W3D2")
EVID = os.environ.get("PETSTORE_OUTDIR", DEFAULT_EVID)  # 由 --outdir 决定，不覆盖手写脚本证据
TZ = timezone(timedelta(hours=8))
IDS = {"base": 990001, "create": 990002, "idem": 990003, "longname": 990005, "contract": 990006, "missing": 999999999}
CLEAN_IDS = ("base", "create", "idem", "longname", "contract")
EXPS = [os.path.join(ROOT, "_w3d1_expectations.json"), os.path.join(ROOT, "_w3d2_expectations.json")]


def now():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %z")


def call(case_steps, method, path, **kw):
    url = BASE + path
    r = requests.request(method, url, timeout=30, **kw)
    step = {
        "method": method,
        "url": url,
        "params": kw.get("params"),
        "request_body": kw.get("json"),
        "status_code": r.status_code,
        "content_type": r.headers.get("Content-Type"),
        "elapsed_ms": int(r.elapsed.total_seconds() * 1000),
        "response_text": r.text[:4000],
    }
    try:
        step["response_json"] = r.json()
    except Exception:
        step["response_json"] = None
    case_steps.append(step)
    return r


def pet(pid, name, status, photos):
    return {"id": pid, "name": name, "photoUrls": photos, "status": status}


def chk(name, expected, actual, ok):
    return {"name": name, "expected": expected, "actual": actual, "ok": bool(ok)}


def save(case_id, steps, checks):
    failed = [c for c in checks if not c["ok"]]
    if failed:
        verdict = "失败：" + "; ".join("%s（预期 %s，实际 %s）" % (c["name"], c["expected"], c["actual"]) for c in failed)
    else:
        verdict = "通过：" + "; ".join(c["name"] for c in checks)
    data = {
        "case_id": case_id,
        "collected_at": now(),
        "base_url": BASE,
        "steps": steps,
        "assertions": checks,
        "assertions_total": len(checks),
        "failed": len(failed),
        "verdict": verdict,
    }
    os.makedirs(EVID, exist_ok=True)
    path = os.path.join(EVID, "PETSTORE-" + case_id.split("-")[-1] + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return verdict


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def write_aggregate(pre, created, post):
    cases = []
    for n in range(1, 13):
        path = os.path.join(EVID, "PETSTORE-%03d.json" % n)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        cases.append({"id": d["case_id"], "verdict": d["verdict"], "assertions": d["assertions_total"], "failed": d["failed"], "status_codes": [s["status_code"] for s in d["steps"]]})
    agg = {
        "collected_at": now(),
        "runner": "pytest 接口测试/test_petstore.py（junit 报告：<outdir>/pytest-w3d2.xml）",
        "base_url": BASE,
        "expectations": [{"file": os.path.basename(p), "sha256": sha256_of(p)} for p in EXPS],
        "contract": {"file": "证据/openapi-petstore-v2.json", "sha256": sha256_of(os.path.join(ROOT, "证据", "openapi-petstore-v2.json"))},
        "setup": {"pre_cleanup": pre, "create_base": created, "post_cleanup": post},
        "cases": cases,
    }
    with open(os.path.join(EVID, "PETSTORE-evidence.json"), "w", encoding="utf-8") as f:
        json.dump(agg, f, ensure_ascii=False, indent=2)


@pytest.fixture(scope="module", autouse=True)
def env():
    """前置清理 + 建基线（990001）；后置清理；前后置都落盘。"""
    pre = []
    for key in CLEAN_IDS:
        try:
            pre.append({"id": IDS[key], "status_code": call([], "DELETE", "/pet/%d" % IDS[key]).status_code})
        except Exception as exc:
            pre.append({"id": IDS[key], "error": repr(exc)})
    created = []
    r = call(created, "POST", "/pet", json=pet(IDS["base"], "qa-w3d1-base", "available", ["https://example.com/base.png"]))
    assert r.status_code == 200, "前置创建 id=990001 失败：%d" % r.status_code
    yield
    post = []
    for key in CLEAN_IDS:
        try:
            post.append({"id": IDS[key], "status_code": call([], "DELETE", "/pet/%d" % IDS[key]).status_code})
        except Exception as exc:
            post.append({"id": IDS[key], "error": repr(exc)})
    with open(os.path.join(EVID, "pytest-w3d2-fixtures.json"), "w", encoding="utf-8") as f:
        json.dump({"pre_cleanup": pre, "create_base": created, "post_cleanup": post}, f, ensure_ascii=False, indent=2)
    write_aggregate(pre, created, post)


def test_001_get_existing_pet():
    steps = []
    r = call(steps, "GET", "/pet/%d" % IDS["base"])
    body = r.json() if r.status_code == 200 else {}
    checks = [
        chk("状态码 200", "200", r.status_code, r.status_code == 200),
        chk("Content-Type 为 application/json", "application/json", r.headers.get("Content-Type"), "application/json" in (r.headers.get("Content-Type") or "")),
        chk("id 为整数且等于 990001", "990001", body.get("id"), isinstance(body.get("id"), int) and body.get("id") == IDS["base"]),
        chk("name 等于 qa-w3d1-base", "qa-w3d1-base", body.get("name"), body.get("name") == "qa-w3d1-base"),
        chk("photoUrls 为字符串数组", "list of str", body.get("photoUrls"), isinstance(body.get("photoUrls"), list) and all(isinstance(x, str) for x in body.get("photoUrls"))),
        chk("status 属于枚举", "available/pending/sold", body.get("status"), body.get("status") in ("available", "pending", "sold")),
    ]
    save("SW-API-001", steps, checks)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


def test_002_get_missing_pet():
    steps = []
    r = call(steps, "GET", "/pet/%d" % IDS["missing"])
    try:
        body = r.json()
    except Exception:
        body = {}
    keys = sorted(body.keys()) if isinstance(body, dict) else body
    checks = [
        chk("状态码 404", "404", r.status_code, r.status_code == 404),
        chk("响应体不是 Pet 对象", "无 photoUrls", keys, not (isinstance(body, dict) and "photoUrls" in body)),
    ]
    save("SW-API-002", steps, checks)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


def test_003_post_then_read_back():
    steps = []
    body = pet(IDS["create"], "qa-w3d1-created", "pending", ["https://example.com/c.png"])
    r1 = call(steps, "POST", "/pet", json=body)
    r2 = call(steps, "GET", "/pet/%d" % IDS["create"])
    got = r2.json() if r2.status_code == 200 else {}
    checks = [
        chk("POST 返回 2xx", "2xx", r1.status_code, 200 <= r1.status_code < 300),
        chk("回查状态码 200", "200", r2.status_code, r2.status_code == 200),
        chk("回查 id 一致", IDS["create"], got.get("id"), got.get("id") == IDS["create"]),
        chk("回查 name 一致", "qa-w3d1-created", got.get("name"), got.get("name") == "qa-w3d1-created"),
        chk("回查 photoUrls 一致", body["photoUrls"], got.get("photoUrls"), got.get("photoUrls") == body["photoUrls"]),
        chk("回查 status 一致", "pending", got.get("status"), got.get("status") == "pending"),
    ]
    save("SW-API-003", steps, checks)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


def test_004_put_then_read_back():
    steps = []
    body = pet(IDS["create"], "qa-w3d1-updated", "sold", ["https://example.com/c.png"])
    r1 = call(steps, "PUT", "/pet", json=body)
    r2 = call(steps, "GET", "/pet/%d" % IDS["create"])
    got = r2.json() if r2.status_code == 200 else {}
    checks = [
        chk("PUT 返回 200", "200", r1.status_code, r1.status_code == 200),
        chk("回查状态码 200", "200", r2.status_code, r2.status_code == 200),
        chk("name 已变为 qa-w3d1-updated", "qa-w3d1-updated", got.get("name"), got.get("name") == "qa-w3d1-updated"),
        chk("status 已变为 sold", "sold", got.get("status"), got.get("status") == "sold"),
        chk("id 未被改写", IDS["create"], got.get("id"), got.get("id") == IDS["create"]),
    ]
    save("SW-API-004", steps, checks)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


def test_005_delete_then_read_back():
    steps = []
    r1 = call(steps, "DELETE", "/pet/%d" % IDS["create"])
    r2 = call(steps, "GET", "/pet/%d" % IDS["create"])
    checks = [
        chk("DELETE 返回 200", "200", r1.status_code, r1.status_code == 200),
        chk("删除后 GET 返回 404", "404", r2.status_code, r2.status_code == 404),
    ]
    save("SW-API-005", steps, checks)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


@pytest.mark.parametrize("case_id,path,label", [("SW-API-006", "-1", "负数 id"), ("SW-API-008", "abc", "非数字 id")])
def test_invalid_id(case_id, path, label):
    steps = []
    r = call(steps, "GET", "/pet/" + path)
    in_4xx = 400 <= r.status_code < 500
    checks = [
        chk("状态码为 4xx（" + label + "）", "4xx", r.status_code, in_4xx),
        chk("不是 5xx（" + label + "）", "非 5xx", r.status_code, r.status_code < 500),
        chk("不是 200 与 Pet 对象（" + label + "）", "非 200", r.status_code, r.status_code != 200),
    ]
    save(case_id, steps, checks)
    assert in_4xx, "预期 4xx，实际 %d" % r.status_code
    assert r.status_code < 500, "出现 5xx：%d" % r.status_code


def test_007_very_long_name():
    steps = []
    name = "a" * 1000
    r1 = call(steps, "POST", "/pet", json=pet(IDS["longname"], name, "available", []))
    r2 = call(steps, "GET", "/pet/%d" % IDS["longname"])
    got = r2.json() if r2.status_code == 200 else {}
    got_name = got.get("name") or ""
    checks = [
        chk("POST 返回 2xx", "2xx", r1.status_code, 200 <= r1.status_code < 300),
        chk("回查状态码 200", "200", r2.status_code, r2.status_code == 200),
        chk("name 长度仍为 1000", 1000, len(got_name), len(got_name) == 1000),
        chk("name 内容与请求一致", "完全一致", "一致" if got_name == name else "不一致", got_name == name),
    ]
    save("SW-API-007", steps, checks)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


def test_009_double_delete():
    steps = []
    r0 = call(steps, "POST", "/pet", json=pet(IDS["idem"], "qa-w3d1-idem", "available", []))
    r1 = call(steps, "DELETE", "/pet/%d" % IDS["idem"])
    r2 = call(steps, "DELETE", "/pet/%d" % IDS["idem"])
    r3 = call(steps, "GET", "/pet/%d" % IDS["idem"])
    checks = [
        chk("前置创建返回 2xx", "2xx", r0.status_code, 200 <= r0.status_code < 300),
        chk("第一次 DELETE 返回 200", "200", r1.status_code, r1.status_code == 200),
        chk("第二次 DELETE 返回 404", "404", r2.status_code, r2.status_code == 404),
        chk("两次之后 GET 返回 404", "404", r3.status_code, r3.status_code == 404),
    ]
    save("SW-API-009", steps, checks)
    assert all(c["ok"] for c in checks), [c for c in checks if not c["ok"]]


def test_010_invalid_enum():
    steps = []
    r = call(steps, "GET", "/pet/findByStatus", params={"status": "not-a-status"})
    ok = r.status_code == 400
    save("SW-API-010", steps, [chk("状态码 400（契约：400 Invalid status value）", "400", r.status_code, ok)])
    assert ok, "预期 400，实际 %d，body=%s" % (r.status_code, r.text[:120])


def test_011_post_pet_success_code():
    steps = []
    r = call(steps, "POST", "/pet", json=pet(IDS["contract"], "qa-w3d2-contract", "available", ["https://example.com/c.png"]))
    ok = 200 <= r.status_code < 300
    save("SW-API-011", steps, [chk("返回 2xx（契约只声明 405，冲突记 OBS-API-6）", "2xx", r.status_code, ok)])
    assert ok, "预期 2xx，实际 %d" % r.status_code


def test_012_error_body_leaks_exception():
    steps = []
    r = call(steps, "GET", "/pet/abc")
    body = r.text or ""
    in_4xx = 400 <= r.status_code < 500
    leaks = [w for w in ("Exception", "NumberFormatException", "java.") if w in body]
    save("SW-API-012", steps, [
        chk("状态码为 4xx", "4xx", r.status_code, in_4xx),
        chk("响应体不含 Exception / NumberFormatException / java.", "不含", leaks or "不含", not leaks),
    ])
    assert in_4xx, "预期 4xx，实际 %d" % r.status_code
    assert not leaks, "响应体回显实现细节：%s" % leaks
