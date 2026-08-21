#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据更新中枢 v1 —— 一句话更新全部自动模块 + 同步到总工作台

用法：
  python3 update_all.py [YYYY-MM] [--skip-deploy]

流程：
  1. 拉最新原始数据（board_fetch.py --pull，5站）
  2. 销售数据 → gen_cross_site_dashboard.py → 7站点综合看板_YYYYMM.html
  3. 员工看板 → fetch_employee_dashboard.py（先 pull_orders 再生成）→ 员工业绩看板.html
  4. 同步 HTML 到 /Users/cc/Desktop/多站点工作台/
  5. 营收/站点/运营/销售排名/分层指标 的 board JSON 储备（数据驱动改造后注入）

注意：部署这步由 agent 在脚本跑完后调用 workbuddy_cloudstudio_deploy 完成。
"""
import subprocess, shutil, os, sys, json
from datetime import datetime

PIPELINE = "/Users/cc/Desktop/SKILL/pipeline"
WB = "/Users/cc/Desktop/多站点工作台"
SITES = ["凤阳", "忻州", "界首", "怀远", "固镇"]

def sh(cmd, cwd=PIPELINE):
    print(f"\n>>> {' '.join([str(c) for c in cmd])}")
    return subprocess.run(cmd, cwd=cwd).returncode

def main():
    # 解析年月
    now = datetime.now()
    year, month = now.year, now.month
    if len(sys.argv) > 1 and "-" in sys.argv[1]:
        y, m = sys.argv[1].split("-")
        year, month = int(y), int(m)
    ym = f"{year}{month:02d}"
    print(f"{'='*60}")
    print(f"  数据更新中枢 · {year}-{month:02d}")
    print(f"{'='*60}")

    # 1. 拉最新原始数据（5站，--pull 断点续跑，已有则跳过）
    print("\n[1/3] 拉取最新原始数据（board_fetch --pull）")
    for s in SITES:
        sh(["python3", "board_fetch.py", s, str(year), str(month), "--pull"])

    # 2. 销售数据：7站点综合看板 → 同步到工作台销售数据模块（iframe 引用「销售数据.html」）
    print("\n[2/3] 销售数据（7站点综合看板）")
    sh(["python3", "gen_cross_site_dashboard.py", str(year), str(month)])
    src = os.path.join(PIPELINE, "out", f"7站点综合看板_{ym}.html")
    dst = os.path.join(WB, "销售数据.html")
    if os.path.exists(src):
        shutil.copy(src, dst)
        print(f"  已同步 → {dst}")
    else:
        print(f"  !!! 未找到 {src}")

    # 3. 员工看板：先拉订单+算指标(fetch_employee_dashboard 产出 员工业绩数据.json)，再用最终版生成器出图
    print("\n[3/3] 员工看板（最终版）")
    sh(["python3", "-c",
        "import sys; sys.path.insert(0,'.'); import fetch_employee_dashboard as f; f.pull_orders()"])
    sh(["python3", "fetch_employee_dashboard.py"])   # 产出 员工业绩数据.json
    sh(["python3", "gen_visual_dashboard.py"])        # 产出 员工业绩看板_可视化.html（最终版，含自动同步）
    src2 = os.path.join(PIPELINE, "out", "员工业绩看板_可视化.html")
    dst2 = os.path.join(WB, "员工看板.html")
    if os.path.exists(src2):
        shutil.copy(src2, dst2)
        print(f"  已同步 → {dst2}")
    else:
        print(f"  !!! 未找到 {src2}")

    print(f"\n{'='*60}")
    print("  中枢执行完成。待数据驱动改造的模块：营收/站点/运营/销售排名/分层指标")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
