# -*- coding: utf-8 -*-
"""
正向推送（fan-out 反向 / 分会话 → 总目录）

用途：用户在某个分会话里手改完某模块 HTML 的终版后，无需回总会话，
直接在该分会话说一句「关联总文档 / 推送健康度到总目录」，分会话 Agent
调用本脚本，把「当前分会话目录」的该模块复制到总目录
(/Users/cc/Desktop/多站点工作台)，覆盖旧版。

注意：
- 仅允许推送「展示型 HTML 模块」。数据文件(opportunity-data.js 等)
  由总会话权威维护，拒绝推送，避免脏数据回流。
- 推送后，回到总会话说「部署」即可更新线上；或由总会话统一拉取部署。

用法：
  python3 sync_push.py <模块文件名> [--session <分会话目录>] [--apply]
  --session 默认取当前工作目录(cwd)；若不指定且 cwd 不是会话目录会提示。
"""
import os, sys, shutil, argparse

SOURCE_DIR = "/Users/cc/Desktop/多站点工作台"

PUSH_MODULES = [
    "营收数据.html", "站点数据.html", "运营数据.html", "销售数据.html", "销售排名.html",
    "员工看板.html", "商机管理.html", "资产盘点.html", "经营盘点.html",
    "分层指标板块.html", "销售客户健康度.html", "目标设置.html",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("module", help="模块文件名, 如 销售客户健康度.html")
    ap.add_argument("--session", help="分会话目录(默认 cwd)")
    ap.add_argument("--apply", action="store_true", help="真正推送(默认 dry-run)")
    args = ap.parse_args()

    if args.module not in PUSH_MODULES:
        print("✗ 该模块不可推送（数据文件由总会话权威维护）: %s" % args.module)
        print("  可推送: %s" % ", ".join(PUSH_MODULES))
        sys.exit(1)

    sess = args.session or os.getcwd()
    src = os.path.join(sess, args.module)
    dst = os.path.join(SOURCE_DIR, args.module)

    if not os.path.exists(src):
        print("✗ 源文件不存在: %s" % src)
        print("  请确认 --session 指向正确的分会话目录，且当前在该分会话改过此模块。")
        sys.exit(1)

    print("来源分会话: %s" % sess)
    print("推送模块  : %s" % args.module)
    print("目标总目录: %s" % dst)
    if not args.apply:
        print("[dry-run] 加 --apply 才真正复制\n")
        return

    shutil.copy(src, dst)
    print("✓ 已推送 -> 总目录。请回到总会话说『部署』以更新线上。")


if __name__ == "__main__":
    main()
