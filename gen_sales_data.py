# -*- coding: utf-8 -*-
"""
从后台「订单管理」(order/list) 原始数据，生成「销售排名」模块所需的真实数据结构，
并内联注入多站点管理工作台 HTML。

数据口径（用户 2026-08-21 确认：日回款表抓订单管理数据，不抓商机）：
- 来源：/Users/cc/Desktop/SKILL/pipeline/raw/凤阳/orders.json（单一数据源，包含所有站点的订单）
  验证：凤阳 4704 条，其他站的 orders.json 都是它的子集（忻州 1346/界首 1068/怀远 156/固镇 180，交集=自身）
- 有效成交：status == 1 且 amount > 0（与 board_fetch.py 的 valid_order 一致）
- 成交日轴：created_at（UTC 带毫秒）→ 北京时间日期，按落在 2026-08 过滤
- 金额：amount（订单实付金额）
- 销售归属：admin_id → 姓名（**按站点独立映射**，同一个 admin_id 在不同站代表不同的人）
  映射来源：每站的 opportunities_board_202608.json（这个文件是按站点正确分开的）
  例：admin_id=57 在凤阳=吴凤，在界首=佘玉凤
- 站点归属：按 admin_id 在哪个站的映射表里出现，决定该订单属于哪个站
- 客户：user_id → 凤阳 companies.json 的 id→name（凤阳的公司数据最全）
- 产品：remark 主描述（方括号参数细节截掉）；新签/续费由 open_vip_type 判定(1新签 2续费 0其他)
"""
import json, os, datetime

PIPELINE = "/Users/cc/Desktop/SKILL/pipeline"
RAW = os.path.join(PIPELINE, "raw")
HTML = "/Users/cc/Desktop/多站点工作台/销售排名.html"
TARGETS = "/Users/cc/Desktop/多站点工作台/targets.json"

SITES = {
    "fengyang": "凤阳",
    "xinzhou": "忻州",
    "jieshou": "界首",
    "huaiyuan": "怀远",
    "guzhen": "固镇",
    "tongcheng": "桐城",
    "guoyang": "涡阳",
}
YEAR, MONTH = 2026, 8
BJ = datetime.timezone(datetime.timedelta(hours=8))
VIP_KIND = {1: "新签", 2: "续费", 0: "其他"}


def bj_day(s):
    """order.created_at(UTC) → 北京日期 (y,m,d)。"""
    if not s or s in ("None", "null"):
        return None
    try:
        s2 = str(s).replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(s2).astimezone(BJ)
        return (dt.year, dt.month, dt.day)
    except Exception:
        return None


def to_num(v):
    if v is None:
        return 0.0
    s = str(v).strip()
    if s in ("", "None", "null"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def build_per_site_admin_map():
    """
    为每个站点独立构建 admin_id → username 映射。
    同一个 admin_id 在不同站点代表不同的人（已验证：57@凤阳=吴凤, 57@界首=佘玉凤）。
    来源：该站的 opportunities_board_202608.json（该文件按站点正确分开）。
    """
    site_admin_maps = {}
    for site in SITES.values():
        f = os.path.join(RAW, site, "opportunities_board_202608.json")
        if not os.path.exists(f):
            continue
        try:
            arr = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        if isinstance(arr, dict):
            arr = arr.get("data") or arr.get("list") or []
        m = {}
        for o in arr:
            ad = o.get("admin") if isinstance(o, dict) else None
            if isinstance(ad, dict) and ad.get("id") is not None and ad.get("username"):
                m[str(ad["id"])] = ad["username"]
        site_admin_maps[site] = m
        print(f"  {site}: {len(m)} 个销售（admin_id→姓名）: {list(m.items())[:8]}")
    return site_admin_maps


def build_company_map_for_site(site):
    """用该站自己的 companies.json。"""
    f = os.path.join(RAW, site, "companies.json")
    m = {}
    if os.path.exists(f):
        try:
            arr = json.load(open(f, encoding="utf-8"))
            for x in arr:
                if isinstance(x, dict) and x.get("id") is not None and x.get("name"):
                    m[str(x["id"])] = x["name"]
        except Exception:
            pass
    return m


def plan_name(remark):
    if not remark:
        return "套餐"
    return remark.split("[")[0].strip() or "套餐"


def load_targets():
    """从 targets.json 加载各站点的年度/月度目标"""
    if not os.path.exists(TARGETS):
        print(f"警告: 未找到 {TARGETS}，使用空目标")
        return {}
    try:
        with open(TARGETS, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"读取 targets.json 失败: {e}")
        return {}


def build():
    print("1. 构建各站点 admin_id → 姓名 映射...")
    site_admin_maps = build_per_site_admin_map()
    
    print("\n2. 加载目标数据...")
    targets = load_targets()
    
    print("\n3. 按站读取 orders.json + admin 映射，分配订单...")
    # 初始化各站数据结构
    sites_data = {}
    salespeople_data = {}
    # 年度累计数据结构
    yearly_data = {}       # {site_key: total_amount}
    yearly_by_month = {}   # {site_key: {month: amount}}
    yearly_sales = {}      # {site_key: {salesperson: amount}}
    
    for key in SITES:
        sites_data[key] = {d: {"amount": 0.0, "orders": 0, "list": []} for d in range(1, 32)}
        salespeople_data[key] = {}
        yearly_data[key] = 0.0
        yearly_by_month[key] = {m: 0.0 for m in range(1, 13)}
        yearly_sales[key] = {}
    
    # 每站读自己的 orders.json（已验证：各站的 orders.json 就是该站的数据，
    # 8 月 type1+2 单量和金额与 board_fetch 的 ground truth 完美匹配）
    for key, site_name in SITES.items():
        orders_file = os.path.join(RAW, site_name, "orders.json")
        if not os.path.exists(orders_file):
            print(f"  {site_name}: 无 orders.json，跳过")
            continue
        
        try:
            orders = json.load(open(orders_file, encoding="utf-8"))
        except Exception as e:
            print(f"  {site_name}: 读取失败 {e}")
            continue
        
        admin_map = site_admin_maps.get(site_name, {})
        comp_map = build_company_map_for_site(site_name)
        
        assigned = 0
        unassigned = 0
        for o in orders:
            if o.get("status") != 1:
                continue
            amt = to_num(o.get("amount"))
            if amt <= 0:
                continue
            # 数据口径：所有 status==1 且 amount>0 的订单都算（含直豆充值）
            ymd = bj_day(o.get("created_at"))
            if not ymd or ymd[0] != YEAR:
                continue
            
            order_month = ymd[1]
            
            aid = o.get("admin_id")
            aid_str = str(aid) if aid is not None else ""
            sname = admin_map.get(aid_str) or "未分配"
            
            assigned += 1
            
            # 年度累计（所有月份）
            yearly_data[key] += amt
            yearly_by_month[key][order_month] += amt
            yearly_sales[key].setdefault(sname, 0.0)
            yearly_sales[key][sname] += amt
            
            # 月度日回款（只统计当月）
            if order_month != MONTH:
                continue
            d = ymd[2]
            
            uid = o.get("user_id")
            company = comp_map.get(str(uid)) if uid is not None else None
            if not company:
                company = "企业#%s" % uid
            kind = VIP_KIND.get(o.get("open_vip_type"), "其他")
            
            cell = sites_data[key][d]
            cell["orders"] += 1
            cell["amount"] += amt
            cell["list"].append({
                "name": sname,
                "amount": round(amt, 2),
                "company": company,
                "plan": plan_name(o.get("remark")),
                "kind": kind,
            })
            
            salespeople_data[key].setdefault(sname, 0.0)
            salespeople_data[key][sname] += amt
        
        print(f"  {site_name}: 已分配 {assigned} 单, 年度累计 ¥{yearly_data[key]:,.0f}")
    
    # 汇总排行
    print("\n5. 生成各站销售排行...")
    final_sites = {}
    final_salespeople = {}
    for key, name in SITES.items():
        for d in range(1, 32):
            sites_data[key][d]["amount"] = round(sites_data[key][d]["amount"], 2)
            sites_data[key][d]["list"].sort(key=lambda x: x["amount"], reverse=True)
        final_sites[key] = sites_data[key]
        
        ranked = sorted(salespeople_data[key].items(), key=lambda kv: kv[1], reverse=True)
        final_salespeople[key] = [n for n, _ in ranked]
        
        total_orders = sum(sites_data[key][d]["orders"] for d in range(1, 32))
        print(f"  {name}: 成交订单 {total_orders} 笔，销售 {len(ranked)} 人，排行={', '.join('%s(¥%d)' % (n, int(v)) for n, v in ranked[:5])}")
    
    return {
        "sites": final_sites,
        "salespeople": final_salespeople,
        "targets": targets,
        "yearly": {
            "total": {k: round(v, 2) for k, v in yearly_data.items()},
            "by_month": {k: {m: round(amt, 2) for m, amt in months.items()} for k, months in yearly_by_month.items()},
            "sales": {k: {name: round(amt, 2) for name, amt in sales.items()} for k, sales in yearly_sales.items()}
        }
    }


def inject(payload):
    html = open(HTML, encoding="utf-8").read()
    START, END = "/*__SALES_DATA_START__*/", "/*__SALES_DATA_END__*/"
    i, j = html.find(START), html.find(END)
    if i < 0 or j < 0:
        raise RuntimeError("HTML 模板中未找到注入标记")
    block = START + "\nwindow.SALES_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n" + END
    html = html[:i] + block + html[j + len(END):]
    open(HTML, "w", encoding="utf-8").write(html)
    print("\n已注入 HTML: %s (数据 %d 字节)" % (HTML, len(block)))


if __name__ == "__main__":
    print("=" * 60)
    print("生成销售排名真实数据（订单管理 / 2026-08）")
    print("=" * 60)
    inject(build())
    print("\n完成。")
