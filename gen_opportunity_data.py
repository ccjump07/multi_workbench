#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
商机管理生成器（实时）
====================
聚合各站后台「商机列表」原始数据（board_fetch 已拉到 raw/{站}/opportunities_board_{YM}.json），
生成 /Users/cc/Desktop/多站点工作台/opportunity-data.js，供 商机管理.html / 营收数据.html 共用。

口径（与 opportunity-data.js 注释一致，已与用户确认 2026-08-26）：
  月度业绩(revenue) = 商机中 actual_amount 非0 且 actual_at 落当月 的金额求和（当月已成交）
  商机金额(opportunity) = predict_at 落当月 的 predict_amount 求和
  客户明细(customers) = 上述当月预测商机的 top8（公司名 + 金额）
  销售目标(target) = 站点月度目标 ÷ 当月有效销售数（与「目标设置」单一数据源一致）
  站点阶段/颜色 取自内置映射；站点月目标取 targets.json（缺失回退默认值）

只替换 opportunity-data.js 里的 const OPPORTUNITY_DATA = {...}; 数据块，
保留文件下半部分的全部交互函数（calcOpportunity / getSalesForSite / 目标读写 等）。

用法：python3 gen_opportunity_data.py
"""
import os, re, json, datetime

PIPE = "/Users/cc/Desktop/SKILL/pipeline"
WB = "/Users/cc/Desktop/多站点工作台"

SITE_CN = {
    "fengyang": "凤阳", "xinzhou": "忻州", "jieshou": "界首", "huaiyuan": "怀远",
    "guzhen": "固镇", "tongcheng": "桐城", "guoyang": "涡阳",
}
STAGE = {
    "fengyang":  ("成熟期", "s-mature",   "#1a56a8"),
    "xinzhou":   ("瓶颈期", "s-bottleneck", "#7c3aed"),
    "jieshou":   ("成长期", "s-grow",      "#059669"),
    "huaiyuan":  ("冷启动", "s-cold",      "#ea580c"),
    "guzhen":    ("冷启动", "s-cold",      "#be123c"),
    "tongcheng": ("成长期", "s-grow",      "#0ea5e9"),
    "guoyang":   ("成长期", "s-grow",      "#d97706"),
}
DEFAULT_TARGET = {"fengyang": 100000, "xinzhou": 50000, "jieshou": 60000, "huaiyuan": 30000,
                  "guzhen": 25000, "tongcheng": 80000, "guoyang": 32646}


def load_targets():
    p = os.path.join(WB, "targets.json")
    if os.path.exists(p):
        try:
            d = json.load(open(p, encoding="utf-8"))
            res = {}
            for k in SITE_CN:
                if k in d and isinstance(d[k], dict) and d[k].get("monthTarget"):
                    res[k] = d[k]["monthTarget"]
                elif isinstance(d.get("sites"), dict) and k in d["sites"]:
                    res[k] = d["sites"][k]
            if res:
                return res
        except Exception:
            pass
    return dict(DEFAULT_TARGET)


def mkey(dtstr):
    if not dtstr:
        return None
    try:
        d = datetime.datetime.strptime(dtstr[:10], "%Y-%m-%d")
        return (d.year, d.month)
    except Exception:
        return None


def main():
    now = datetime.datetime.now()
    ym = (now.year, now.month)
    ymstr = f"{now.year}{now.month:02d}"
    targets = load_targets()

    sites_out, sales_out = [], {}
    for key, cn in SITE_CN.items():
        stage, sc, color = STAGE[key]
        f = os.path.join(PIPE, "raw", cn, f"opportunities_board_{ymstr}.json")
        if not os.path.exists(f):
            sites_out.append({"key": key, "name": cn, "stage": stage, "stageClass": sc,
                              "target": targets.get(key, 0), "revenue": 0, "opportunity": 0, "color": color})
            sales_out[key] = []
            continue

        arr = json.load(open(f, encoding="utf-8"))
        sales = {}
        for o in arr:
            if o.get("deleted_at"):
                continue
            sname = (o.get("admin") or {}).get("username") or "未知"
            try:
                pa = float(o.get("predict_amount") or 0)
            except Exception:
                pa = 0.0
            try:
                aa = float(o.get("actual_amount") or 0)
            except Exception:
                aa = 0.0

            # 月度业绩 = 当月已成交
            if aa > 0 and mkey(o.get("actual_at")) == ym:
                sales.setdefault(sname, {"revenue": 0.0, "opportunity": 0.0, "customers": []})
                sales[sname]["revenue"] += aa
            # 商机金额 = 当月预测
            if mkey(o.get("predict_at")) == ym:
                sales.setdefault(sname, {"revenue": 0.0, "opportunity": 0.0, "customers": []})
                sales[sname]["opportunity"] += pa
                cname = (o.get("crm") or {}).get("name") or o.get("name") or "未知客户"
                sales[sname]["customers"].append({"name": cname, "amount": round(pa, 2)})

        tot_rev = sum(v["revenue"] for v in sales.values())
        tot_opp = sum(v["opportunity"] for v in sales.values())

        sales_list = []
        for sname, v in sales.items():
            v["customers"].sort(key=lambda c: -c["amount"])
            sales_list.append({"name": sname, "target": 0, "revenue": round(v["revenue"], 2),
                               "opportunity": round(v["opportunity"], 2),
                               "customers": v["customers"][:8]})
        n = max(len(sales_list), 1)
        stgt = targets.get(key, 0)
        for s in sales_list:
            s["target"] = round(stgt / n)

        sites_out.append({"key": key, "name": cn, "stage": stage, "stageClass": sc,
                          "target": stgt, "revenue": round(tot_rev, 2),
                          "opportunity": round(tot_opp, 2), "color": color})
        sales_out[key] = sales_list

    data = {"month": f"{ym[0]}-{ym[1]:02d}", "unit": "元", "sites": sites_out, "sales": sales_out}

    src_path = os.path.join(WB, "opportunity-data.js")
    src = open(src_path, encoding="utf-8").read()
    block = "const OPPORTUNITY_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";"
    new_src = re.sub(r"const OPPORTUNITY_DATA = \{.*?\};", block, src, count=1, flags=re.DOTALL)
    open(src_path, "w", encoding="utf-8").write(new_src)
    print(f"✅ opportunity-data.js 已生成（{ymstr}）：{len(sites_out)}站，业绩/商机实时；"
          f"有商机销售的站={sum(1 for v in sales_out.values() if v)}")


if __name__ == "__main__":
    main()
