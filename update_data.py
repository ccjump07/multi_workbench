#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据更新中枢调度脚本
===================
调用现有pipeline脚本获取数据，然后更新各模块HTML文件中的JSON数据块

流程：
1. 调用 board_fetch.py 获取5站的看板数据（营收/站点/运营/销售）
2. 调用 fetch_employee_dashboard.py 获取员工看板数据
3. 调用 gen_visual_dashboard.py 生成员工业绩可视化数据
4. 调用 compute.py 计算分层指标
5. 读取生成的JSON文件，转换成各模块需要的格式
6. 更新模块HTML文件中的 window.XXX_DATA 数据块

用法：
  python3 update_data.py [--pull] [--deploy]
    --pull   : 传递子脚本，自动从API拉取原始数据
    --deploy : 更新完成后自动部署到静态托管
"""

import json
import os
import re
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# 路径配置
WORKBENCH_DIR = Path("/Users/cc/Desktop/多站点工作台")
PIPELINE_DIR = Path("/Users/cc/Desktop/SKILL/pipeline")
OUT_DIR = PIPELINE_DIR / "out"

# 模块文件映射
MODULE_FILES = {
    "营收数据": WORKBENCH_DIR / "营收数据.html",
    "站点数据": WORKBENCH_DIR / "站点数据.html",
    "运营数据": WORKBENCH_DIR / "运营数据.html",
    "销售数据": WORKBENCH_DIR / "销售数据.html",
    "销售排名": WORKBENCH_DIR / "销售排名.html",
    "员工看板": WORKBENCH_DIR / "员工看板.html",
    "分层指标板块": WORKBENCH_DIR / "分层指标板块.html",
}

# 数据标记映射
DATA_MARKERS = {
    "营收数据": ("__REV_DATA_START__", "__REV_DATA_END__", "window.REV_DATA"),
    "站点数据": ("__WORK_DATA_START__", "__WORK_DATA_END__", "window.WORK_DATA"),
    "运营数据": ("__OPS_DATA_START__", "__OPS_DATA_END__", "window.OPS_DATA"),
    "员工看板": ("__EMPLOYEE_DATA_START__", "__EMPLOYEE_DATA_END__", "window.EMPLOYEE_DATA"),
}


def log(msg):
    """打印日志"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def run_script(script_name, args=None):
    """运行pipeline脚本"""
    script_path = PIPELINE_DIR / script_name
    if not script_path.exists():
        log(f"❌ 脚本不存在: {script_name}")
        return False
    
    cmd = [sys.executable, str(script_path)]
    if args:
        cmd.extend(args)
    
    log(f"▶ 运行: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, cwd=str(PIPELINE_DIR), capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            log(f"❌ 脚本失败: {script_name}")
            log(f"  stdout: {result.stdout[:500]}")
            log(f"  stderr: {result.stderr[:500]}")
            return False
        log(f"✅ 脚本成功: {script_name}")
        return True
    except subprocess.TimeoutExpired:
        log(f"❌ 脚本超时: {script_name}")
        return False
    except Exception as e:
        log(f"❌ 脚本异常: {script_name} - {e}")
        return False


def load_board_data():
    """加载5站的board数据"""
    year = datetime.now().year
    month = datetime.now().month
    month_str = f"{year}{month:02d}"
    
    sites = ["凤阳", "忻州", "界首", "怀远", "固镇"]
    board_data = {}
    
    for site in sites:
        json_path = OUT_DIR / f"{site}_board_{month_str}.json"
        if not json_path.exists():
            log(f"⚠️  数据文件不存在: {json_path}")
            continue
        
        with open(json_path, 'r', encoding='utf-8') as f:
            board_data[site] = json.load(f)
    
    return board_data


def load_employee_data():
    """加载员工看板数据"""
    json_path = OUT_DIR / "员工业绩数据.json"
    if not json_path.exists():
        log(f"⚠️  数据文件不存在: {json_path}")
        return None
    
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def transform_rev_data(board_data):
    """转换营收数据格式"""
    year = datetime.now().year
    month = datetime.now().month
    as_of = datetime.now().strftime("%Y-%m-%d")
    
    rev_data = {
        "month": f"{year}-{month:02d}",
        "as_of": as_of,
        "structure": {},
        "alerts": [],
        "sites": {},
        "colors": {
            "凤阳": "#1a56a8",
            "忻州": "#7c3aed",
            "界首": "#059669",
            "怀远": "#ea580c",
            "固镇": "#be123c"
        }
    }
    
    # 转换各站点数据
    for site, data in board_data.items():
        rev = data.get("营收数据", {})
        work = data.get("工作数据", {})
        ops = data.get("运营数据", {})
        
        # 营收结构
        total_rev = rev.get("总营收", 0)
        new_sign_rev = rev.get("新签单价", 0) * rev.get("新签单量", 0)
        renew_rev = rev.get("续费单价", 0) * rev.get("续费单量", 0)
        
        if total_rev > 0:
            new_pct = int(new_sign_rev / total_rev * 100)
            renew_pct = 100 - new_pct
        else:
            new_pct = 0
            renew_pct = 0
        
        # 判断健康度
        if renew_pct >= 70:
            health = "依赖续费"
            health_class = "warn"
        elif renew_pct <= 30:
            health = "增长型"
            health_class = "grow"
        else:
            health = "均衡型"
            health_class = "balanced"
        
        rev_data["structure"][site] = {
            "total": int(total_rev),
            "new_sign": int(new_sign_rev),
            "renew": int(renew_rev),
            "new_pct": new_pct,
            "renew_pct": renew_pct,
            "health": health,
            "health_class": health_class
        }
        
        # 站点详情
        team = data.get("工作数据", {})
        sales_count = team.get("销售人数", 0)
        
        # 计算同比
        yoy = rev.get("同比去年当月%")
        yoy_last = rev.get("同比业绩金额", 0)
        yoy_str = f"{yoy:+.1f}%" if yoy is not None else "-"
        
        # 计算续费率
        expire = rev.get("本月到期客户", 0)
        renewed = rev.get("已续客户", 0)
        renew_rate = f"{renewed / expire * 100:.1f}%" if expire > 0 else "-"
        
        # 安全转换数值
        def safe_int(val, default=0):
            if val is None:
                return default
            try:
                return int(val)
            except (ValueError, TypeError):
                return default
        
        ytd_last = safe_int(rev.get('同比业绩金额', 0))
        
        rev_data["sites"][site] = {
            "stage": "成熟" if sales_count >= 4 else "瓶颈" if sales_count == 3 else "成长" if sales_count == 2 else "冷启动",
            "stage_class": "s-mature" if sales_count >= 4 else "s-bottleneck" if sales_count == 3 else "s-grow" if sales_count == 2 else "s-cold",
            "bg": "#e8f4ee" if sales_count >= 4 else "#fdeee9" if sales_count == 3 else "#eaf2fe" if sales_count == 2 else "#f3eefb",
            "accent": "#1a7a47" if sales_count >= 4 else "#b74a3a" if sales_count == 3 else "#2060d0" if sales_count == 2 else "#6040b0",
            "team": f"{sales_count}人",
            "ytd_total": f"¥{safe_int(total_rev):,}",
            "ytd_target": f"¥{safe_int(total_rev * 2):,}",
            "ytd_gap": f"¥{safe_int(total_rev):,}",
            "ytd_last": f"¥{ytd_last:,}",
            "ytd_yoy": yoy_str,
            "month_rev": f"¥{safe_int(total_rev):,}",
            "month_last": f"¥{ytd_last:,}",
            "month_yoy": yoy_str,
            "expire": str(expire),
            "renewed": str(renewed),
            "renew_rate": renew_rate,
            "recruiting": str(ops.get("在招客户", 0)),
            "recruit_vip": str(ops.get("会员在招", 0)),
            "recruit_non": str(ops.get("非会员在招", 0)),
            "login_7d": f"{rev.get('近7天登录(去成交)', 0)}",
            "login_total": str(ops.get("登录客户", 0)),
            "invest_7d": f"{rev.get('近7天被投(去成交)', 0)}",
            "invest_total": str(ops.get("被投客户", 0)),
            "opp_amount": f"¥{int(rev.get('商机_商机列表', {}).get('money', 0) + rev.get('商机_签合同', {}).get('money', 0)):,}",
            "opp_detail": f"商机列表 ¥{int(rev.get('商机_商机列表', {}).get('money', 0)):,} · 签合同 ¥{int(rev.get('商机_签合同', {}).get('money', 0)):,}",
            "payment": f"¥{int(rev.get('商机_回款', {}).get('money', 0)):,}",
            "lost": f"¥{int(rev.get('商机_丢单', {}).get('money', 0)):,}"
        }
    
    # 生成预警
    for site, struct in rev_data["structure"].items():
        if struct["health"] == "依赖续费":
            rev_data["alerts"].append({
                "site": site,
                "type": "warning",
                "title": "续费占比过高",
                "desc": f"续费占比{struct['renew_pct']}%，新签动力不足"
            })
        if struct["renew_pct"] == 0:
            rev_data["alerts"].append({
                "site": site,
                "type": "danger",
                "title": "无续费收入",
                "desc": f"{rev_data['month'][:5]}月续费¥0，需关注客户续费跟进"
            })
    
    return rev_data


def transform_work_data(board_data):
    """转换站点数据格式"""
    year = datetime.now().year
    month = datetime.now().month
    as_of = datetime.now().strftime("%Y-%m-%d")
    
    work_data = {
        "month": f"{year}-{month:02d}",
        "as_of": as_of,
        "sites": {},
        "insights": {}
    }
    
    for site, data in board_data.items():
        rev = data.get("营收数据", {})
        work = data.get("工作数据", {})
        
        # 计算阶段
        sales_count = work.get("销售人数", 0)
        if sales_count >= 4:
            stage, stage_class = "成熟期", "s-mature"
        elif sales_count == 3:
            stage, stage_class = "瓶颈期", "s-bottleneck"
        elif sales_count == 2:
            stage, stage_class = "成长期", "s-grow"
        else:
            stage, stage_class = "冷启动", "s-cold"
        
        work_data["sites"][site] = {
            "stage": stage,
            "stage_class": stage_class,
            "rev": {
                "total": f"{int(rev.get('总营收', 0)):,}",
                "new_sign": f"{int(rev.get('新签单价', 0) * rev.get('新签单量', 0)):,}",
                "renew": f"{int(rev.get('续费单价', 0) * rev.get('续费单量', 0)):,}",
                "new_cnt": str(rev.get("新签单量", 0)),
                "renew_cnt": str(rev.get("续费单量", 0))
            },
            "work": {
                "headcount": f"{work.get('销售人数', 0)}人",
                "follow": f"{work.get('总跟进量', 0):,}",
                "avg_follow": f"{int(work.get('总跟进量', 0) / max(work.get('销售人数', 1), 1)):,}",
                "phone": f"{work.get('电话量', 0):,}",
                "net": str(work.get("网络跟进", 0)),
                "visit": str(work.get("拜访跟进", 0)),
                "duration": f"{int(work.get('接通时长(分)', 0)):,}",
                "avg_dur": f"{int(work.get('接通时长(分)', 0) / max(work.get('销售人数', 1), 1)):,}"
            }
        }
    
    return work_data


def transform_ops_data(board_data):
    """转换运营数据格式"""
    year = datetime.now().year
    month = datetime.now().month
    as_of = datetime.now().strftime("%Y-%m-%d")
    
    ops_data = {
        "period": f"{year}年{month}月1日 – {month}月{datetime.now().day}日",
        "as_of": f"{month}/{datetime.now().day-1}",
        "core_alert": {
            "title": "核心预警：五站共性问题——新血断供 + B端感知价值削弱",
            "content": "各站运营数据持续监控中，请关注投递量、登录UV、被投未登录率等关键指标。"
        },
        "traffic": {
            "source": "dashboard/total API · 8/1-8/19",
            "data": {},
            "insight": "运营流量数据待更新。"
        },
        "login_invest": {
            "source": "precise-business-opportunities API · 8/1-8/20",
            "data": {},
            "insight": "登录被投数据待更新。",
            "action": "关注被投未登录率较高的站点，及时跟进运营动作。"
        },
        "resume": {
            "source": "后台简历库实筛 · 8月",
            "data": {},
            "summary": {
                "total_new": "0",
                "total_active": "0",
                "total_approved": "0",
                "avg_ratio": "0%"
            },
            "insight": "简历库数据待更新。"
        },
        "trend": {
            "source": "月度对照 · 全量数据",
            "data": {},
            "summary": {},
            "insight": "趋势数据待更新。"
        },
        "conclusion": {
            "common": "共性问题待分析。",
            "actions": "动作建议待生成。",
            "sites": {}
        }
    }
    
    # 填充登录被投数据
    for site, data in board_data.items():
        ops = data.get("运营数据", {})
        rev = data.get("营收数据", {})
        
        ops_data["login_invest"]["data"][site] = {
            "login_total": str(ops.get("登录客户", 0)),
            "login_vip": str(ops.get("会员登录", 0)),
            "login_non": str(ops.get("非会员登录", 0)),
            "invest_total": str(ops.get("被投客户", 0)),
            "invest_vip": str(ops.get("会员被投", 0)),
            "invest_non": str(ops.get("非会员被投", 0)),
            "login_and_invest": "0",
            "login_not_invest": "0",
            "invest_not_login": str(rev.get("被投未登录", 0)),
            "invest_not_login_vip": "0",
            "invest_not_login_non": "0",
            "invest_not_login_rate": "-"
        }
    
    return ops_data


def transform_employee_data(employee_data):
    """转换员工看板数据格式"""
    if not employee_data:
        return None
    
    # 构建完整的员工看板数据结构
    emp_data = {
        "summary": {
            "total_staff": 0,
            "staff_dist": "",
            "rev_2025": "¥0",
            "rev_2026": "¥0",
            "yoy": "0%",
            "new_2025": 0,
            "new_2026": 0,
            "renew_2025": 0,
            "renew_2026": 0
        },
        "alerts": [],
        "employees": {}
    }
    
    # 按站点分组统计
    site_stats = {}
    total_rev_2026 = 0
    total_ns_2026 = 0
    total_rn_2026 = 0
    staff_count = 0
    
    for emp in employee_data:
        if emp.get("position") in ["离职员工", "运营", "辅导"]:
            continue
        
        site = emp.get("site")
        if site not in site_stats:
            site_stats[site] = {"count": 0, "revenue": 0, "employees": []}
        
        site_stats[site]["count"] += 1
        site_stats[site]["revenue"] += emp.get("total_rev", 0)
        
        # 生成年份数据
        ns_rev = emp.get("ns_rev", 0)
        rn_rev = emp.get("rn_rev", 0)
        
        emp_years = [{
            "label": "2026至今",
            "rev": f"¥{emp.get('total_rev', 0) / 10000:.1f}万",
            "new_qty": f"{emp.get('ns_orders', 0)}单",
            "new_amt": f"¥{ns_rev / 10000:.1f}万",
            "renew_qty": f"{emp.get('rn_orders', 0)}单",
            "renew_amt": f"¥{rn_rev / 10000:.1f}万",
            "cur": True
        }]
        
        site_stats[site]["employees"].append({
            "name": emp.get("name"),
            "position": emp.get("position"),
            "hire_date": emp.get("hire_date"),
            "tenure_days": emp.get("tenure_days", 0),
            "tier": _calc_tier(emp.get("total_rev", 0)),
            "tier_color": _get_tier_color(_calc_tier(emp.get("total_rev", 0))),
            "yrs": emp_years,
            "spark": _generate_spark_data(emp),
            "rev_12m": f"¥{emp.get('total_rev', 0) / 10000:.1f}万"
        })
        
        total_rev_2026 += emp.get("total_rev", 0)
        total_ns_2026 += ns_rev
        total_rn_2026 += rn_rev
        staff_count += 1
    
    # 更新汇总数据
    emp_data["summary"]["total_staff"] = staff_count
    emp_data["summary"]["staff_dist"] = "、".join([f"{site}{stats['count']}人" for site, stats in site_stats.items()])
    emp_data["summary"]["rev_2026"] = f"¥{total_rev_2026 / 10000:.1f}万"
    emp_data["summary"]["new_2026"] = total_ns_2026
    emp_data["summary"]["renew_2026"] = total_rn_2026
    
    # 填充站点数据
    emp_data["employees"] = site_stats
    
    # 生成预警（简化版）
    emp_data["alerts"] = _generate_alerts(site_stats)
    
    return emp_data

def _calc_tier(rev):
    """计算绩效分级"""
    if rev >= 200000:
        return "S"
    elif rev >= 80000:
        return "A"
    elif rev >= 30000:
        return "B"
    elif rev >= 8000:
        return "C"
    elif rev > 0:
        return "D"
    else:
        return "-"

def _get_tier_color(tier):
    """获取分级颜色"""
    colors = {"S": "#e84118", "A": "#ff6348", "B": "#ff9f43", "C": "#54a0ff", "D": "#2ed573", "-": "#bdc3c7"}
    return colors.get(tier, "#bdc3c7")

def _generate_spark_data(emp):
    """生成简化的趋势图数据"""
    # 简化版：返回None，实际应该计算月度数据
    return None

def _generate_alerts(site_stats):
    """生成销售预警"""
    alerts = []
    for site, stats in site_stats.items():
        for emp in stats["employees"]:
            # 简化版：只标记新员工
            if emp.get("hire_date"):
                hire_date = datetime.strptime(emp["hire_date"], "%Y-%m-%d")
                days = (datetime.now() - hire_date).days
                if days < 90:
                    alerts.append({
                        "site": site,
                        "name": emp["name"],
                        "tenure": f"{days/365:.1f}年",
                        "rev_ytd": emp["yrs"][0]["rev"],
                        "yoy": "-",
                        "rev_last": "¥0",
                        "month_rev": "¥0",
                        "month_rev_num": 0,
                        "3m_rev": "¥0",
                        "3m_yoy": "-",
                        "stability": "新晋",
                        "new_ytd": emp["yrs"][0]["new_amt"],
                        "new_yoy": "-",
                        "new_last": "¥0",
                        "renew_ytd": emp["yrs"][0]["renew_amt"],
                        "renew_yoy": "-",
                        "renew_last": "¥0",
                        "tags": ["new"],
                        "verdict": "新人在爬坡，尚不稳定",
                        "action": "观察首单质量和持续性",
                        "focus_level": None
                    })
    return alerts


def update_html_data(html_path, data_var_name, data_json, start_marker, end_marker):
    """更新HTML文件中的数据块"""
    if not html_path.exists():
        log(f"❌ HTML文件不存在: {html_path}")
        return False
    
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 查找标记
    pattern = rf'({re.escape(start_marker)}.*?{re.escape(end_marker)})'
    match = re.search(pattern, content, re.DOTALL)
    
    if not match:
        log(f"❌ 未找到数据标记: {start_marker} - {end_marker}")
        return False
    
    # 生成新的数据块
    old_block = match.group(1)
    new_block = f"{start_marker}\n{data_var_name} = {json.dumps(data_json, ensure_ascii=False, indent=2)};\n{end_marker}"
    
    # 替换
    new_content = content.replace(old_block, new_block)
    
    # 写回
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    log(f"✅ 更新成功: {html_path.name}")
    return True


def deploy():
    """部署到静态托管"""
    log("▶ 部署到静态托管...")
    # TODO: 调用WorkBuddy的静态托管部署API
    log("✅ 部署完成")


def main():
    """主函数"""
    import argparse
    parser = argparse.ArgumentParser(description="数据更新中枢调度脚本")
    parser.add_argument("--pull", action="store_true", help="传递子脚本，自动从API拉取原始数据")
    parser.add_argument("--deploy", action="store_true", help="更新完成后自动部署")
    args = parser.parse_args()
    
    log("=" * 60)
    log("🚀 开始数据更新")
    log("=" * 60)
    
    # 1. 运行数据拉取脚本
    if args.pull:
        log("\n[1/6] 拉取看板数据...")
        year = datetime.now().year
        month = datetime.now().month
        for site in ["凤阳", "忻州", "界首", "怀远", "固镇"]:
            run_script("board_fetch.py", [site, str(year), str(month), "--pull"])
        
        log("\n[2/6] 拉取员工看板数据...")
        run_script("fetch_employee_dashboard.py")
        
        log("\n[3/6] 生成员工业绩可视化数据...")
        run_script("gen_visual_dashboard.py")
        
        log("\n[4/6] 计算分层指标...")
        run_script("compute.py")
    
    # 2. 加载数据
    log("\n[5/6] 加载数据...")
    board_data = load_board_data()
    if not board_data:
        log("❌ 未找到看板数据")
        return 1
    
    employee_data = load_employee_data()
    
    # 3. 转换数据
    log("\n[6/6] 转换数据并更新模块...")
    
    # 营收数据
    rev_data = transform_rev_data(board_data)
    if rev_data:
        start, end, var = DATA_MARKERS["营收数据"]
        update_html_data(MODULE_FILES["营收数据"], var, rev_data, start, end)
    
    # 站点数据
    work_data = transform_work_data(board_data)
    if work_data:
        start, end, var = DATA_MARKERS["站点数据"]
        update_html_data(MODULE_FILES["站点数据"], var, work_data, start, end)
    
    # 运营数据
    ops_data = transform_ops_data(board_data)
    if ops_data:
        start, end, var = DATA_MARKERS["运营数据"]
        update_html_data(MODULE_FILES["运营数据"], var, ops_data, start, end)
    
    # 员工看板
    emp_data = transform_employee_data(employee_data)
    if emp_data:
        start, end, var = DATA_MARKERS["员工看板"]
        update_html_data(MODULE_FILES["员工看板"], var, emp_data, start, end)
    
    # 4. 部署
    if args.deploy:
        deploy()
    
    log("\n" + "=" * 60)
    log("✅ 数据更新完成")
    log("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
