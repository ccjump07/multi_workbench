#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
销售客户健康度（客户健康度）生成器 —— 数据分离版
================================================
数据源：各站 raw/follow_analysis_{site}_{YM}.json
        （目前仅凤阳已生成客户池分析；其余站显示占位提示）

输出：
  sales_health_data.js    —— 纯数据（window.SALES_HEALTH_DATA），总会话统一刷新、fan-out 覆盖同步
  销售客户健康度.html     —— 固定模板（引用上述 JS 渲染），由各分会话自行维护，fan-out 不覆盖

设计目的：分会话可自由手改 .html 版式且不会被覆盖；数据更新只改 .js，分会话自动取到最新。
统计窗口由 pipeline/dates.py 统一提供（当月1号~昨天）。
"""
import os, sys, json, datetime
sys.path.insert(0, "/Users/cc/Desktop/SKILL/pipeline")
import dates

WB = "/Users/cc/Desktop/多站点工作台"
RAW = "/Users/cc/Desktop/SKILL/pipeline/raw"
SITES = ["凤阳", "桐城", "涡阳", "忻州", "界首", "怀远", "固镇"]
YM = f"{dates.TODAY.year}{dates.TODAY.month:02d}"
PERIOD = f"{dates.TODAY.year}-{dates.TODAY.month:02d}"

def load_site(site):
    p = os.path.join(RAW, f"follow_analysis_{site}_{YM}.json")
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def health_score(s):
    total = s.get("total", 0) or 0
    rate = s.get("rate", 0) or 0
    avg = s.get("avg", 0) or 0
    wechat = s.get("wechat", 0) or 0
    face = s.get("face", 0) or 0
    if total == 0:
        return 0
    rate_score = min(rate / 65.0, 1.0) * 100
    avg_score = min(avg / 30.0, 1.0) * 100
    touch_raw = wechat + face * 5
    touch_score = min(touch_raw / (total * 0.08 + 1), 1.0) * 100
    return round(rate_score * 0.4 + avg_score * 0.35 + touch_score * 0.25, 1)

def rating(score):
    if score >= 75:
        return ("优秀", "grn")
    if score >= 55:
        return ("良好", "yel")
    return ("待改进", "red")

def temp_layers(data):
    dist = data.get("follow_distribution", {}) or {}
    hot = sum(v for k, v in dist.items() if int(k) >= 4)
    warm = sum(v for k, v in dist.items() if int(k) in (2, 3))
    cold = sum(v for k, v in dist.items() if int(k) == 1)
    return hot, warm, cold

def diagnosis(s):
    issues = []
    if (s.get("rate", 0) or 0) < 50:
        issues.append("接通率偏低")
    if (s.get("avg", 0) or 0) < 20:
        issues.append("平均通话时长偏短")
    if (s.get("wechat", 0) or 0) == 0 and (s.get("face", 0) or 0) == 0:
        issues.append("无微信/拜访触达")
    if (s.get("total", 0) or 0) > 0 and (s.get("clients", 0) or 0) / s["total"] < 0.5:
        issues.append("跟进转化客户比例低")
    return issues

def fmt_dur(sec):
    sec = int(sec or 0)
    if sec >= 3600:
        h = sec // 3600
        m = (sec % 3600) // 60
        return f"{h}h{m:02d}:{sec % 60:02d}"
    m = sec // 60
    s = sec % 60
    return f"{m}m{s:02d}s"

def build_site_data(data):
    sales = sorted(data.get("sales", []), key=lambda x: x.get("total", 0) or 0, reverse=True)
    rows = []
    for s in sales:
        sc = health_score(s)
        rlabel, rcls = rating(sc)
        rows.append({
            "name": s.get("name"),
            "total": s.get("total", 0) or 0,
            "calls": s.get("calls", 0) or 0,
            "connected": s.get("connected", 0) or 0,
            "rate": s.get("rate", 0) or 0,
            "sec": s.get("sec", 0) or 0,
            "avg": s.get("avg", 0) or 0,
            "wechat": s.get("wechat", 0) or 0,
            "face": s.get("face", 0) or 0,
            "clients": s.get("clients", 0) or 0,
            "score": sc,
            "rating": rlabel,
            "rcls": rcls,
            "diag": "、".join(diagnosis(s)) if diagnosis(s) else "各项指标均衡，保持节奏",
        })
    hot, warm, cold = temp_layers(data)
    total_clients = hot + warm + cold
    hot_pct = round(hot / total_clients * 100, 1) if total_clients else 0
    warm_pct = round(warm / total_clients * 100, 1) if total_clients else 0
    cold_pct = round(cold / total_clients * 100, 1) if total_clients else 0
    sales_sum = {k: sum(s.get(k, 0) or 0 for s in sales)
                 for k in ("total", "calls", "connected", "sec", "wechat", "face")}
    conn = sales_sum["connected"]
    calls = sales_sum["calls"]
    sec = sales_sum["sec"]
    ov_rate = round(conn / calls * 100, 1) if calls else 0
    ov_avg = round(sec / conn, 1) if conn else 0
    return {
        "exists": True,
        "overview": {
            "tot": sales_sum["total"], "calls": calls, "conn": conn, "sec": sec,
            "wechat": sales_sum["wechat"], "face": sales_sum["face"],
            "rate": ov_rate, "avg": fmt_dur(ov_avg),
        },
        "sales": rows,
        "temp": {"hot": hot, "warm": warm, "cold": cold,
                 "hot_pct": hot_pct, "warm_pct": warm_pct, "cold_pct": cold_pct,
                 "total": total_clients},
    }

def main():
    sites_out = {}
    for site in SITES:
        data = load_site(site)
        sites_out[site] = build_site_data(data) if data else {"exists": False}
    payload = {"period": PERIOD, "sites": sites_out}
    out_js = os.path.join(WB, "sales_health_data.js")
    with open(out_js, "w", encoding="utf-8") as f:
        f.write("window.SALES_HEALTH_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n")
    print(f"✅ sales_health_data.js 已生成（{PERIOD}，凤阳实时，余站占位）")

if __name__ == "__main__":
    main()
