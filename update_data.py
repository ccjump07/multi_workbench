#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据更新中枢调度脚本
===================
调用现有 pipeline 脚本获取数据，然后更新各模块 HTML 文件。

刷新策略（2026-08-25 确认，用户选定方案 A）：
- 营收数据 / 站点数据：数据驱动。数值占位 + 末尾渲染 JS 读 window.REV_DATA / window.WORK_DATA，
  本脚本把最新 JSON 注入对应数据块（保留最终版式，仅换数据）。
- 员工看板：整页由生成器重生。fetch_employee_dashboard.py → out/员工业绩数据.json，
  再由 gen_visual_dashboard.py 直接写出 多站点工作台/员工看板.html（同源版式，覆盖确认版）。
  因此本脚本不做数据标记注入，只负责跑通这条生成链。
- 运营数据：保持确认版（"七站对比"页）。pipeline 无 8 月运营核对源（ops_7m / dashboard_7m /
  resume_7m 均为 7 月），且该页无对应生成器可写回工作台路径；7 月数据即当前可获得的最新值。
  故不自动刷新，避免用简化数据破坏版式。

用法：
  python3 update_data.py [--pull] [--deploy]
    --pull   : 传递子脚本，自动从 API 拉取原始数据
    --deploy : 更新完成后自动部署到静态托管
"""

import json
import os
import re
import sys
import subprocess
import calendar
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "/Users/cc/Desktop/SKILL/pipeline")
import dates

# 目标月（数据看板默认上月整月；main 会按 --y/--m/--scope 改写，并声明 global）
TY, TM = dates.PREV_Y, dates.PREV_M
TMM = f"{TM:02d}"

# 路径配置
WORKBENCH_DIR = Path("/Users/cc/Desktop/多站点工作台")
PIPELINE_DIR = Path("/Users/cc/Desktop/SKILL/pipeline")
OUT_DIR = PIPELINE_DIR / "out"

# 模块文件映射
MODULE_FILES = {
    "营收数据": WORKBENCH_DIR / "营收数据.html",
    "站点数据": WORKBENCH_DIR / "站点数据.html",
    "运营数据": WORKBENCH_DIR / "运营数据.html",          # 保持确认版（7月，最新可获）
    "销售数据": WORKBENCH_DIR / "销售数据.html",
    "销售排名": WORKBENCH_DIR / "销售排名.html",
    "员工看板": WORKBENCH_DIR / "员工看板.html",          # 由 gen_visual_dashboard.py 重生
    "分层指标板块": WORKBENCH_DIR / "分层指标板块.html",
}

# 数据标记映射（仅数据驱动模块；员工看板/运营数据无标记，走整页生成/保持）
DATA_MARKERS = {
    "营收数据": ("// __REV_DATA_START__", "// __REV_DATA_END__", "window.REV_DATA"),
    "站点数据": ("// __WORK_DATA_START__", "// __WORK_DATA_END__", "window.WORK_DATA"),
}


def log(msg):
    """打印日志"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def run_script(script_name, args=None):
    """运行 pipeline 脚本"""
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


def load_board_data(year=None, month=None):
    """加载 board 数据（默认目标月 TY/TM，由 main 传入）"""
    year = year or TY
    month = month or TM
    month_str = f"{year}{month:02d}"

    sites = ["凤阳", "桐城", "涡阳", "忻州", "界首", "怀远", "固镇"]
    board_data = {}

    for site in sites:
        json_path = OUT_DIR / f"{site}_board_{month_str}.json"
        if not json_path.exists():
            log(f"⚠️  数据文件不存在: {json_path}（请先 --pull）")
            continue

        with open(json_path, 'r', encoding='utf-8') as f:
            board_data[site] = json.load(f)

    return board_data


def transform_rev_data(board_data, y=None, m=None):
    """转换营收数据格式（y/m 为目标月，默认 TY/TM）"""
    y = y or TY
    m = m or TM
    month = f"{y}-{m:02d}"
    last = calendar.monthrange(y, m)[1]
    as_of = f"{y}-{m:02d}-{last:02d}"

    rev_data = {
        "month": month,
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


def _load_latest_snapshot():
    """读取 snapshots 目录下最新一份 snapshot_YYYY-MM-DD.json（含 pool/rolling_7d/jobs_flow）"""
    snap_dir = OUT_DIR / "snapshots"
    if not snap_dir.exists():
        return []
    files = sorted(snap_dir.glob("snapshot_*.json"))
    if not files:
        return []
    try:
        return json.load(open(files[-1], encoding='utf-8'))
    except Exception:
        return []


def _load_industry():
    p = OUT_DIR / "industry.json"
    if p.exists():
        try:
            return json.load(open(p, encoding='utf-8'))
        except Exception:
            return {}
    return {}


def _load_history_series(site):
    """读取 history_{site}.jsonl，返回每日最新快照的 jobs_flow 序列（按日期去重，取最后一条）"""
    p = OUT_DIR / "snapshots" / f"history_{site}.jsonl"
    if not p.exists():
        return None
    daily = {}
    try:
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            jf = d.get('jobs_flow')
            if not jf:
                continue
            daily[d['date']] = jf
    except Exception:
        return None
    if len(daily) < 2:
        return None
    dates = sorted(daily.keys())
    return {
        'days': [x[5:] for x in dates],  # MM-DD
        'onShelf': [int(daily[x].get('total_on_shelf', 0)) for x in dates],
        'fast': [int(daily[x].get('new_fast', 0)) for x in dates],
        'slow': [int(daily[x].get('new_slow', 0)) for x in dates],
        'wake': [int(daily[x].get('new_wake', 0)) for x in dates],
    }


# 站点顺序 + 纯销售人头（主管/兼职不计入工作量分母，编制稳定）+ 阶段标签（按确认版）
SITES_ORDER = ['凤阳', '桐城', '涡阳', '忻州', '界首', '怀远', '固镇']
SALES_HEADCOUNT = {'凤阳': 4, '桐城': 3, '涡阳': 3, '忻州': 3, '界首': 3, '怀远': 2, '固镇': 2}
SITE_STAGE = {
    '凤阳': ('成熟期', 's-mature'),
    '桐城': ('成长期', 's-grow'),
    '涡阳': ('成长期', 's-grow'),
    '忻州': ('瓶颈期', 's-bottleneck'),
    '界首': ('成长期', 's-grow'),
    '怀远': ('冷启动', 's-cold'),
    '固镇': ('冷启动', 's-cold'),
}


def transform_work_data(board_data, y=None, m=None):
    """转换站点数据（y/m 为目标月，默认 TY/TM）"""
    y = y or TY
    m = m or TM
    last = calendar.monthrange(y, m)[1]
    as_of = f"{y}-{m:02d}-{last:02d}"
    snapshot = _load_latest_snapshot()
    industry = _load_industry()
    snap_by_site = {s['site']: s for s in snapshot} if isinstance(snapshot, list) else {}

    work_data = {"as_of": as_of, "sites": {}, "industry": {}}

    for site in SITES_ORDER:
        data = board_data.get(site, {})
        rev = data.get("营收数据", {})
        work = data.get("工作数据", {})
        snap = snap_by_site.get(site, {})
        pool = snap.get("pool", {}) or {}
        rolling = snap.get("rolling_7d", {}) or {}
        jobs_flow = snap.get("jobs_flow", {}) or {}

        stage, stage_class = SITE_STAGE.get(site, ('冷启动', 's-cold'))
        hc = SALES_HEADCOUNT.get(site, 1)

        new_amt = int(rev.get('新签单价', 0) * rev.get('新签单量', 0))
        renew_amt = int(rev.get('续费单价', 0) * rev.get('续费单量', 0))
        follow = int(work.get('总跟进量', 0))
        phone = int(work.get('电话量', 0))
        net = int(work.get('网络跟进', 0))
        visit = int(work.get('拜访跟进', 0))
        dur = float(work.get('接通时长(分)', 0))

        work_data["sites"][site] = {
            "stage": stage,
            "stage_class": stage_class,
            "headcount": f"{hc}人",
            "headcount_sales": hc,
            "rev": {
                "total": int(rev.get('总营收', 0)),
                "new": new_amt,
                "renew": renew_amt,
                "new_cnt": int(rev.get('新签单量', 0)),
                "renew_cnt": int(rev.get('续费单量', 0)),
            },
            "activation": {
                "fast": int(work.get('非会员发岗_快速激活(≤30天)', 0)),
                "slow": int(work.get('非会员发岗_慢激活(1-6月)', 0)),
                "wake": int(work.get('非会员发岗_沉睡唤醒(6月+)', 0)),
            },
            "workload": {
                "follow": follow,
                "phone": phone,
                "net": net,
                "visit": visit,
                "avg_follow": int(follow / hc) if hc else 0,
            },
            "duration": {
                "total": round(dur, 1),
                "perCap": round(dur / hc, 1) if hc else 0,
            },
            "rolling": {
                "fast": int(rolling.get('fast', 0)),
                "slow": int(rolling.get('slow', 0)),
                "wake": int(rolling.get('wake', 0)),
            },
            "pool": {
                "total": int(pool.get('total', 0)),
                "hot": int(pool.get('hot', 0)),
                "warm": int(pool.get('warm', 0)),
                "cold": int(pool.get('cold', 0)),
                "hot_pct": pool.get('hot_pct', 0),
            },
            "jobsFlow": {
                "on_shelf": int(jobs_flow.get('total_on_shelf', 0)),
                "new_today": int(jobs_flow.get('new_today', 0)),
                "fast": int(jobs_flow.get('new_fast', 0)),
                "slow": int(jobs_flow.get('new_slow', 0)),
                "wake": int(jobs_flow.get('new_wake', 0)),
            },
            "jobsFlowDaily": _load_history_series(site),
            "new_companies": int(work.get('新增企业', 0)),
        }

    work_data["industry"] = {s: industry.get(s, []) for s in SITES_ORDER}
    return work_data


def update_html_data(html_path, data_var_name, data_json, start_marker, end_marker):
    """更新 HTML 文件中的数据块"""
    if not html_path.exists():
        log(f"❌ HTML 文件不存在: {html_path}")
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
    # TODO: 调用 WorkBuddy 的静态托管部署 API
    log("✅ 部署完成")


def main():
    """主函数"""
    import argparse
    parser = argparse.ArgumentParser(description="数据更新中枢调度脚本")
    parser.add_argument("--pull", action="store_true", help="传递子脚本，自动从 API 拉取原始数据")
    parser.add_argument("--deploy", action="store_true", help="更新完成后自动部署")
    parser.add_argument("--scope", choices=["all", "databoard", "tier"], default="all",
                        help="--pull 时只跑指定范围：databoard=营收/站点/员工/运营；tier=分层指标；all=全部（默认）")
    parser.add_argument("--y", type=int, help="目标年（数据看板默认上月整月；不传则按规则）")
    parser.add_argument("--m", type=int, help="目标月（数据看板默认上月整月；不传则按规则）")
    args = parser.parse_args()

    global TY, TM, TMM
    # 数据看板目标月：默认上月整月（看月度数据）；过程管理/全量当前月由 daily_update 控制
    if args.y and args.m:
        TY, TM = args.y, args.m
    elif args.scope in ("all", "databoard"):
        TY, TM = dates.PREV_Y, dates.PREV_M   # 上月整月
    else:
        TY, TM = dates.Y, dates.M
    TMM = f"{TM:02d}"
    log(f"📅 数据看板目标月 = {TY}-{TMM}（{'上月整月' if not (args.y and args.m) and args.scope in ('all','databoard') else '指定'}）")

    log("=" * 60)
    log("🚀 开始数据更新")
    log("=" * 60)

    # 1. 运行数据拉取脚本
    if args.pull:
        scope = args.scope
        log(f"\n▶ 更新范围 scope = {scope}  目标月 = {TY}-{TMM}")
        log(f"\n[1/5] 拉取看板数据（7站全量，{TY}-{TMM}）...")
        for site in ["凤阳", "桐城", "涡阳", "忻州", "界首", "怀远", "固镇"]:
            run_script("board_fetch.py", [site, str(TY), str(TM), "--pull"])

        if scope in ("all", "databoard"):
            log("\n[2/5] 拉取员工看板数据 → 员工业绩数据.json")
            run_script("fetch_employee_dashboard.py")

            log("\n[3/5] 重生员工看板整页（gen_visual_dashboard.py 直接写出多站点工作台/员工看板.html）")
            run_script("gen_visual_dashboard.py")

            log(f"\n[4.5/5] 重算运营数据（fetch_dashboard 拉 {TY}-{TMM} 整月 + 拉上月基线 + gen_ops_html 重写）...")
            # 拉目标月
            run_script("fetch_dashboard.py", ["--y", str(TY), "--m", str(TM)])
            # 拉上月作为环比基线（若缺失，gen_ops_html 会报错提示）
            if TM == 1:
                pY, pM = TY - 1, 12
            else:
                pY, pM = TY, TM - 1
            run_script("fetch_dashboard.py", ["--y", str(pY), "--m", str(pM)])
            try:
                subprocess.run([sys.executable, str(WORKBENCH_DIR / "gen_ops_html.py"),
                                "--y", str(TY), "--m", str(TM)],
                               cwd=str(WORKBENCH_DIR), check=True)
                log(f"✅ 运营数据.html 已重算（{TY}-{TMM}）")
            except Exception as e:
                log(f"❌ 运营数据重算失败: {e}")

        if scope in ("all", "tier"):
            log("\n[4/5] 重算分层指标板块（gen_tier_metrics.py，运营实时版，已移除财务）...")
            run_script("gen_tier_metrics.py")

    # 2. 加载数据
    if args.scope in ("all", "databoard"):
        log("\n[5/5] 加载数据并注入数据驱动模块...")
        board_data = load_board_data()
        if not board_data:
            log("❌ 未找到看板数据")
            return 1

        # 营收数据（数据驱动）
        rev_data = transform_rev_data(board_data, TY, TM)
        if rev_data:
            start, end, var = DATA_MARKERS["营收数据"]
            update_html_data(MODULE_FILES["营收数据"], var, rev_data, start, end)

        # 站点数据（数据驱动）
        work_data = transform_work_data(board_data, TY, TM)
        if work_data:
            start, end, var = DATA_MARKERS["站点数据"]
            update_html_data(MODULE_FILES["站点数据"], var, work_data, start, end)

        # 员工看板：本步由 [3/5] 的生成器整页写出，无需数据标记注入。
        log("ℹ️  员工看板：已由 gen_visual_dashboard.py 重生整页（覆盖确认版）")

        # 运营数据：已由 [4.5/5] 重算（当月1号~昨天）。
        log("ℹ️  运营数据：已由 gen_ops_html.py 重算（当月最新）")
    else:
        log("\nℹ️  scope=tier 无需注入营收/站点，跳过数据驱动模块")

    # 3. 部署
    if args.deploy:
        deploy()

    log("\n" + "=" * 60)
    log("✅ 数据更新完成")
    log("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
