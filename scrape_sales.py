#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
销售排名 · 后台抓取脚本
====================================
流程：登录后台 → 拉取各站点当月订单/销售数据 → 聚合成热力所需结构
      → 注入到「多站点管理工作台_单文件版.html」的数据占位符。

产物是内联到 HTML 里的 JSON，浏览器直接打开（file://）即可用，不依赖跨域 fetch。

使用前先填下面的 CONFIG 区；字段映射在 fetch_orders() 里按需调整。
"""

import json
import re
import sys
import requests

# ============================ CONFIG ============================
# 后台基础地址（节点人才 talents-admin / OpenAPI 域名）
BASE_URL = "https://你的后台域名"

# 登录方式（三选一，按你后台实际情况启用）
AUTH = {
    # 方式 A：已有会话 Cookie（最常遇到，控制台 Network 里复制）
    "cookie": "",            # 例: "sid=abc123; token=xyz"
    # 方式 B：Bearer Token
    "token": "",
    # 方式 C：账号密码登录接口
    "login_url": "/api/login",
    "username": "",
    "password": "",
}

# 订单列表接口（返回当月各销售出单明细）。路径按真实后台填。
API_ORDERS = "/api/order/list"

# 站点 → 后台参数映射。site_id / 月目标按真实值填。
SITE_MAP = {
    "fengyang": {"name": "凤阳", "stage": "成熟",    "site_id": 1, "month_target": 100000, "daily_target": 3226},
    "xinzhou":  {"name": "忻州", "stage": "瓶颈",    "site_id": 2, "month_target": 50000,  "daily_target": 1613},
    "jieshou":  {"name": "界首", "stage": "成长",    "site_id": 3, "month_target": 60000,  "daily_target": 1935},
    "huaiyuan": {"name": "怀远", "stage": "冷启动",  "site_id": 4, "month_target": 30000,  "daily_target": 968},
    "guzhen":   {"name": "固镇", "stage": "冷启动",  "site_id": 5, "month_target": 25000,  "daily_target": 806},
}

YEAR, MONTH = 2026, 8
HTML_PATH = "/Users/cc/Desktop/多站点工作台/多站点管理工作台_单文件版.html"
# ===============================================================

STAGE_CLASS = {"成熟": "s-mature", "瓶颈": "s-bottleneck", "成长": "s-grow", "冷启动": "s-cold"}
STAGE_COLOR = {"成熟": "#1a9c5b", "瓶颈": "#e0483e", "成长": "#2f6fed", "冷启动": "#7c3aed"}
STAGE_BG    = {"成熟": "#e8f4ee", "瓶颈": "#fdeaea", "成长": "#eaf1fd", "冷启动": "#f0eafd"}

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json",
})


def login():
    if AUTH.get("cookie"):
        SESSION.headers.update({"Cookie": AUTH["cookie"]})
        return
    if AUTH.get("token"):
        SESSION.headers.update({"Authorization": "Bearer " + AUTH["token"]})
        return
    if AUTH.get("username"):
        r = SESSION.post(BASE_URL + AUTH["login_url"],
                         json={"username": AUTH["username"], "password": AUTH["password"]},
                         timeout=30)
        r.raise_for_status()
        # 登录后如果 token 在返回体里，可在这里补到 header
        try:
            tok = r.json().get("data", {}).get("token") or r.json().get("token")
            if tok:
                SESSION.headers.update({"Authorization": "Bearer " + tok})
        except Exception:
            pass
        return
    print("⚠️  未配置任何登录方式，尝试以匿名请求（大概率会被拒）。")


def fetch_orders(site):
    """拉取某站点当月订单明细。

    返回标准结构列表：
        [{"day": 19, "name": "赵北平", "amount": 1200,
          "company": "企业名称", "time": "09:12"}, ...]

    TODO：按你后台真实返回字段做映射。下面示例假设接口返回
          data=[{day, sales_name, amount, company_name, time}]
          且支持 type=all 返回全站（参考老「商机看板」的口径）。
    """
    params = {
        "site_id": site["site_id"],
        "year": YEAR,
        "month": MONTH,
        "type": "all",          # 参考老模块：缺此参数可能只返回当前用户数据
    }
    # 有些后台用 body 传参，按需把 params 改到 json= 里
    r = SESSION.get(BASE_URL + API_ORDERS, params=params, timeout=60)
    r.raise_for_status()
    raw = r.json()

    orders = []
    for item in raw.get("data", raw.get("list", [])):
        # —— 字段映射：左侧是你的后台字段，右侧是标准字段 —— #
        orders.append({
            "day":     int(item.get("day") or item.get("order_day") or 0),
            "name":    item.get("sales_name") or item.get("owner") or "未知",
            "amount":  float(item.get("amount") or item.get("money") or 0),
            "company": item.get("company_name") or item.get("company") or "",
            "time":    item.get("time") or item.get("created_at") or "",
        })
    return orders


def build_payload():
    sites, site_meta, salespeople = {}, {}, {}
    for key, s in SITE_MAP.items():
        orders = fetch_orders(s)
        days, names = {}, set()
        for o in orders:
            d = str(o["day"])
            days.setdefault(d, {"amount": 0, "orders": 0, "list": []})
            days[d]["amount"] += o["amount"]
            days[d]["orders"] += 1
            days[d]["list"].append({
                "name": o["name"], "amount": o["amount"],
                "company": o["company"], "time": o["time"],
            })
            if o["name"] != "未知":
                names.add(o["name"])
        sites[key] = {"days": days}
        site_meta[key] = {
            "name": s["name"], "stage": s["stage"],
            "stageClass": STAGE_CLASS[s["stage"]], "color": STAGE_COLOR[s["stage"]],
            "bg": STAGE_BG[s["stage"]],
            "monthTarget": s["month_target"], "dailyTarget": s["daily_target"],
        }
        salespeople[key] = sorted(names) or ["未知"]
    return {"siteMeta": site_meta, "salespeople": salespeople, "sites": sites}


def inject(html_path, payload):
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    block = "/*__SALES_DATA_START__*/\nwindow.SALES_DATA = %s;\n/*__SALES_DATA_END__*/" % json.dumps(
        payload, ensure_ascii=False)
    new, n = re.subn(r"/\*__SALES_DATA_START__\*/.*?/\*__SALES_DATA_END__\*/", block, html, flags=re.S)
    if n == 0:
        print("❌ 未找到占位符，注入失败。确认 HTML 含 /*__SALES_DATA_START__*/ 标记。")
        sys.exit(1)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(new)
    print("✅ 已抓取并注入数据，写回：%s" % html_path)


if __name__ == "__main__":
    if BASE_URL.startswith("https://你的后台域名"):
        print("❌ 请先在 CONFIG 区填写 BASE_URL 与登录信息。")
        sys.exit(1)
    login()
    payload = build_payload()
    total = sum(len(v["days"]) for v in payload["sites"].values())
    print("📦 抓取完成，共 %d 个站点有数据。" % len(payload["sites"]))
    inject(HTML_PATH, payload)
