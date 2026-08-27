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
import json, os, datetime, shutil, re, subprocess

PIPELINE = "/Users/cc/Desktop/SKILL/pipeline"
RAW = os.path.join(PIPELINE, "raw")
# 源目录（我们一直在编辑的工作台目录）
SOURCE_DIR = "/Users/cc/Desktop/多站点工作台"
SRC_HTML = os.path.join(SOURCE_DIR, "销售排名.html")
TARGETS = os.path.join(SOURCE_DIR, "targets.json")
MAIN_HTML = os.path.join(SOURCE_DIR, "多站点管理工作台_单文件版.html")
# 工作台项目空间（所有独立会话目录的根）
WORKBUDDY_ROOT = "/Users/cc/WorkBuddy"

# 总工作台通过 iframe 关联的全部独立模块（文件名需与 SOURCE_DIR 中一致）
MODULE_FILES = [
    "营收数据.html", "站点数据.html", "运营数据.html", "销售数据.html", "销售排名.html",
    "员工看板.html", "商机管理.html", "资产盘点.html", "经营盘点.html",
    "分层指标板块.html", "目标设置.html", "销售客户健康度.html", "index.html",
]
# 支撑文件（模块运行依赖 / 用户手动编辑的配置）：总会话统一刷新，强制覆盖同步
# 这些文件是"数据"，分会话不应手改；HTML 展示页才是分会话各自维护的
SUPPORT_FILES = ["opportunity-data.js", "targets.json", "sales_health_data.js"]
# 需要读取「中央目标」(window.TARGETS) 的模块：营收数据 / 商机管理 / 目标设置
# （销售排名通过 SALES_DATA.targets 已读取；此处统一把 window.TARGETS 注入这些模块，
#  使它们从单一数据源 targets.json 取年度/月度目标，不再各自硬编码）
TARGET_CONSUMERS = ["营收数据.html", "商机管理.html", "目标设置.html", "销售排名.html"]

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


def discover_sync_dirs():
    """
    自动发现所有需要同步的目录：
    - 始终包含源目录 SOURCE_DIR
    - 扫描 WORKBUDDY_ROOT 下所有「日期格式」会话目录（YYYY-MM-DD-*）
      不再要求目录里先有「销售排名.html」哨兵文件——只要是用过的会话目录
      就同步最新看板文件，实现「更新一次、处处最新」。
    """
    import re
    dirs = []
    if os.path.isdir(SOURCE_DIR):
        dirs.append(SOURCE_DIR)
    if os.path.isdir(WORKBUDDY_ROOT):
        pat = re.compile(r"^\d{4}-\d{2}-\d{2}")
        for name in sorted(os.listdir(WORKBUDDY_ROOT)):
            d = os.path.join(WORKBUDDY_ROOT, name)
            if os.path.isdir(d) and pat.match(name):
                if d not in dirs:
                    dirs.append(d)
    return dirs


def _inject_one(html_path, payload):
    html = open(html_path, encoding="utf-8").read()
    START, END = "/*__SALES_DATA_START__*/", "/*__SALES_DATA_END__*/"
    i, j = html.find(START), html.find(END)
    if i < 0 or j < 0:
        print("  ⚠ 跳过（无注入标记）: %s" % html_path)
        return False
    block = START + "\nwindow.SALES_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n" + END
    html = html[:i] + block + html[j + len(END):]
    open(html_path, "w", encoding="utf-8").write(html)
    print("  ✓ 已注入: %s (%d 字节)" % (html_path, len(block)))
    return True


def _safe_copy(src, dst, overwrite=False):
    """复制文件。
    overwrite=False（默认）：若目标已存在则跳过——保留分会话各自维护的版本。
    overwrite=True：强制覆盖——用于数据文件(js/json)与导航容器(index.html)，
    这些由总会话统一刷新，分会话不应手改。
    """
    if src == dst:
        return
    if os.path.exists(src):
        if os.path.exists(dst) and not overwrite:
            return
        shutil.copy(src, dst)


def _ensure_targets(html_path, targets, sales_count=None, month=None):
    """
    把中央目标 targets.json 以 window.TARGETS 形式注入模块 HTML。
    使用 /*__INJECTED_TARGETS__*/ 标记，重复运行只更新不会重复注入。
    注入位置：<head> 之后，保证模块自身脚本执行前已可读。
    不修改源文件结构，纯追加一段 <script>。
    """
    html = open(html_path, encoding="utf-8").read()
    MARK = "/*__INJECTED_TARGETS__*/"
    # 同时产出 sites 映射（商机管理等模块按 window.TARGETS.sites[key] 取月度目标）
    t2 = dict(targets or {})
    t2["sites"] = {
        k: (v or {}).get("monthTarget", 0)
        for k, v in (targets or {}).items()
        if isinstance(k, str)
    }
    # 各站有效销售人数（来自订单归属的实际销售名单），目标设置页用于算人均目标
    sc = dict(sales_count or {})
    if "salesCount" in t2:
        for k, v in t2["salesCount"].items():
            sc.setdefault(k, v)
    t2["salesCount"] = sc
    # 月度目标标注的月份（自动取当前月，目标设置页显示「X月目标」）
    if month:
        t2["month"] = month
    block = '<script>' + MARK + 'window.TARGETS=' + json.dumps(t2, ensure_ascii=False) + ';</script>'
    if MARK in html:
        html = re.sub(r'<script>' + re.escape(MARK) + r'window\.TARGETS=.*?</script>',
                      lambda m: block, html, count=1)
    else:
        m = re.search(r'(<head[^>]*>)', html)
        if m:
            html = html[:m.end()] + block + html[m.end():]
        else:
            html = block + html
    open(html_path, "w", encoding="utf-8").write(html)
    return True


def inject_all(payload):
    dirs = discover_sync_dirs()
    targets = payload.get("targets", {})
    # 各站有效销售人数（用于目标设置页人均目标）
    sales_count = {k: len(v) for k, v in (payload.get("salespeople") or {}).items()}
    month = datetime.datetime.now().month
    print("\n同步目标目录（共 %d 个）:" % len(dirs))
    for d in dirs:
        print("  • %s" % d)
    for d in dirs:
        # 1) 同步全部独立模块（销售排名 / 营收数据 / 站点数据 / 运营数据 /
        #    销售数据 / 员工看板 / 客户池 / 商机管理 / 资产盘点 / 经营盘点 / 分层指标板块）
        #    这样无论从哪个会话目录打开总工作台，所有 iframe 都能解析到最新内容
        for mf in MODULE_FILES:
            src = os.path.join(SOURCE_DIR, mf)
            if os.path.exists(src):
                # index.html 是导航容器，随总会话统一刷新（覆盖）；
                # 其余 HTML 是各分会话自行维护的展示页，已存在则不覆盖，保留会话自己的版本
                overwrite = (mf == "index.html")
                _safe_copy(src, os.path.join(d, mf), overwrite=overwrite)
        # 2) 同步支撑文件（数据 js / 目标配置 json）：总会话统一刷新，强制覆盖
        for sf in SUPPORT_FILES:
            _safe_copy(os.path.join(SOURCE_DIR, sf), os.path.join(d, sf), overwrite=True)
        # 3) 注入销售排名实时数据（在复制之后，确保会话目录里的副本也是最新数据）
        sr = os.path.join(d, "销售排名.html")
        if os.path.exists(sr):
            _inject_one(sr, payload)
        # 4) 注入中央目标 window.TARGETS（营收数据 / 商机管理 / 目标设置 / 销售排名
        #    统一从 targets.json 取年度/月度目标，单一数据源）
        for tc in TARGET_CONSUMERS:
            p = os.path.join(d, tc)
            if os.path.exists(p):
                _ensure_targets(p, targets, sales_count, month)
        # 5) 同步总工作台容器（iframe 已关联上述全部模块）
        _safe_copy(MAIN_HTML, os.path.join(d, "多站点管理工作台_单文件版.html"))
    print("\n全部同步完成。")


if __name__ == "__main__":
    print("=" * 60)
    print("生成销售排名真实数据（订单管理 / 2026-08）")
    print("=" * 60)
    inject_all(build())
    print("\n完成。")
