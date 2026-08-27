# -*- coding: utf-8 -*-
"""
反向同步（fan-in / 总会话 → 从分会话拉取）

用途：用户在某个分会话手改了某模块 HTML 的终版后，回到总会话说
"关联健康度 / 商机 / 全部"，本脚本扫描所有分会话目录
(/Users/cc/WorkBuddy/2026-*)，把「内容最新」的版本拉回总目录
(/Users/cc/Desktop/多站点工作台)，随后重新部署即线上更新。

规则：
1. 只处理「展示型 HTML 模块」。数据文件(opportunity-data.js /
   targets.json / sales_health_data.js) 由总会话权威生成，不反向拉。
2. 同一模块若多个分会话都有改过，取 mtime 最新者；但先用 md5 比对，
   内容相同则视为已同步、跳过（避免无谓复制 / 误覆盖）。
3. 默认 dry-run（只报告）；加 --apply 才真正写回总目录。
"""
import os, re, sys, shutil, hashlib, argparse, datetime

SOURCE_DIR = "/Users/cc/Desktop/多站点工作台"
WORKBUDDY_ROOT = "/Users/cc/WorkBuddy"

# 展示型模块：分会话各自维护，可反向拉回总会话
PULL_MODULES = [
    "营收数据.html", "站点数据.html", "运营数据.html", "销售数据.html", "销售排名.html",
    "员工看板.html", "商机管理.html", "资产盘点.html", "经营盘点.html",
    "分层指标板块.html", "销售客户健康度.html", "目标设置.html",
]


def md5(p):
    try:
        h = hashlib.md5()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def mtime(p):
    try:
        return os.stat(p).st_mtime
    except Exception:
        return 0


def _fmt(m):
    return datetime.datetime.fromtimestamp(m).strftime("%Y-%m-%d %H:%M")


def discover_sessions(recent_days=None):
    """
    自动发现需要扫描的分会话目录。
    recent_days: 若指定，只保留「最近 N 天」内有文件被修改过的会话目录，
                 避免扫入大量历史死目录。
    """
    dirs = []
    pat = re.compile(r"^\d{4}-\d{2}-\d{2}")
    cutoff = None
    if recent_days:
        cutoff = datetime.datetime.now().timestamp() - recent_days * 86400
    if os.path.isdir(WORKBUDDY_ROOT):
        for name in sorted(os.listdir(WORKBUDDY_ROOT)):
            d = os.path.join(WORKBUDDY_ROOT, name)
            if os.path.isdir(d) and pat.match(name) and os.path.abspath(d) != os.path.abspath(SOURCE_DIR):
                if cutoff:
                    # 取该目录下第一层文件的最晚修改时间作为「活跃度」判断
                    try:
                        latest = max(
                            mtime(os.path.join(d, f))
                            for f in os.listdir(d)
                            if os.path.isfile(os.path.join(d, f))
                        )
                    except ValueError:
                        latest = mtime(d)
                    if latest < cutoff:
                        continue
                dirs.append(d)
    return dirs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", help="只拉取指定模块(文件名, 如 销售客户健康度.html)")
    ap.add_argument("--from", dest="src_session", help="仅从该分会话目录拉取(完整路径)")
    ap.add_argument("--recent-days", type=int, default=7,
                    help="只扫描最近 N 天内有文件修改的会话目录(默认 7, 0 表示全部)")
    ap.add_argument("--apply", action="store_true", help="真正写回总目录(默认 dry-run)")
    args = ap.parse_args()

    modules = [args.module] if args.module else PULL_MODULES
    recent = args.recent_days if args.recent_days > 0 else None
    sessions = [args.src_session] if args.src_session else discover_sessions(recent_days=recent)

    print("扫描分会话目录 %d 个，模块 %d 个" % (len(sessions), len(modules)))
    if args.apply:
        print("[模式] 实际写回总目录\n")
    else:
        print("[模式] dry-run（加 --apply 才真写）\n")

    changed = []
    for mod in modules:
        base = os.path.join(SOURCE_DIR, mod)
        base_hash = md5(base)
        # 找最新 mtime 的分会话副本
        best, best_m, best_src = None, 0, None
        for s in sessions:
            p = os.path.join(s, mod)
            if os.path.exists(p):
                m = mtime(p)
                if m > best_m:
                    best_m, best = m, p
        if best is None:
            print("[跳过] %s：所有分会话均无副本" % mod)
            continue
        if md5(best) == base_hash:
            print("[已同步] %s：总目录与最新分会话版本内容一致 (mtime %s)" % (mod, _fmt(best_m)))
            continue
        print("[待拉取] %s  <-  %s (mtime %s)" % (mod, best, _fmt(best_m)))
        if args.apply:
            shutil.copy(best, base)
            changed.append(mod)
            print("         ✓ 已复制回总目录")

    print()
    if changed:
        print("已拉取 %d 个模块回总目录: %s" % (len(changed), ", ".join(changed)))
        print("下一步：重新部署 CloudStudio 以更新线上链接。")
    else:
        print("无内容变更（总目录已是最新 / dry-run）。")


if __name__ == "__main__":
    main()
