#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分组更新（一键命令）
========================
按导航分组更新，降低单次更新压力：

  过程管理  → 销售数据 / 销售排名 / 客户池 / 商机管理 / 销售客户健康度（实时）
  数据看板  → 运营数据 / 营收数据 / 站点数据 / 员工看板
  分层      → 分层指标板块（专项，运营实时版）
  全量      → 以上全部（默认）

触发词（对话里这么说即可）：
  「更新过程管理」  →  python3 daily_update.py 过程管理
  「更新数据看板」  →  python3 daily_update.py 数据看板
  「更新分层」      →  python3 daily_update.py 分层
  「全量更新」      →  python3 daily_update.py

所有统计窗口由 pipeline/dates.py 统一提供，不再写死月份。
"""
import os, sys, subprocess, datetime, argparse

WB = os.path.dirname(os.path.abspath(__file__))
PIPE = "/Users/cc/Desktop/SKILL/pipeline"
sys.path.insert(0, PIPE)
import dates

SITES = ["凤阳", "桐城", "涡阳", "忻州", "界首", "怀远", "固镇"]

def run(cmd, cwd):
    print(f"\n$ cd {cwd} && {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=cwd)
    return r.returncode

def update_databoard():
    print("\n" + "=" * 60)
    print("📊 数据看板（运营/营收/站点/员工）")
    print("=" * 60)
    run([sys.executable, "update_data.py", "--pull", "--scope=databoard"], cwd=WB)

def update_tier():
    print("\n" + "=" * 60)
    print("🧩 分层指标板块（专项，运营实时版）")
    print("=" * 60)
    run([sys.executable, "update_data.py", "--pull", "--scope=tier"], cwd=WB)

def update_process():
    print("\n" + "=" * 60)
    print("🔧 过程管理（销售数据/销售排名/客户池/商机管理）")
    print("=" * 60)
    y, m = dates.TODAY.year, dates.TODAY.month

    # 轻量预拉取（同日已拉过会自动跳过，几乎零成本）
    for site in SITES:
        run([sys.executable, "board_fetch.py", site, str(y), str(m), "--pull"], cwd=PIPE)

    # 销售数据 + 销售排名（含扇出到各会话目录）
    if os.path.exists(os.path.join(WB, "gen_sales_data.py")):
        run([sys.executable, "gen_sales_data.py"], cwd=WB)

    # 商机管理（各站当月商机，自动生成 opportunity-data.js）
    run([sys.executable, "gen_opportunity_data.py"], cwd=WB)

    # 销售客户健康度（已合并原「客户池」总览：凤阳实时，余站占位）
    run([sys.executable, "gen_sales_health.py"], cwd=WB)

def main():
    parser = argparse.ArgumentParser(description="分组更新（过程管理/数据看板/分层/全量）")
    parser.add_argument("group", nargs="?", default="全量",
                        choices=["全量", "过程管理", "数据看板", "分层"],
                        help="更新范围：过程管理 / 数据看板 / 分层 / 全量(默认)")
    args = parser.parse_args()
    g = args.group

    print("=" * 60)
    print(f"🚀 分组更新：{g}   {dates.TODAY}  (窗口: {dates.MONTH_START.split(' ')[0]} ~ {dates.YESTERDAY})")
    print("=" * 60)

    if g in ("全量", "数据看板"):
        update_databoard()
    if g in ("全量", "过程管理"):
        update_process()
    if g in ("全量", "分层"):
        update_tier()

    print("\n" + "=" * 60)
    print(f"✅ 分组更新完成：{g}")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    sys.exit(main())
