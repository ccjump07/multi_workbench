#!/bin/bash
# 一键部署脚本 —— 改完本地文件后运行一次，分享链接自动更新
# 用法：./deploy.sh [提交信息]

DIR="/Users/cc/Desktop/多站点工作台"
REMOTE="https://github.com/beyond19881217/multi_workbench.git"
BRANCH="main"

cd "$DIR" || exit 1

# 首次运行：初始化 Git
if [ ! -d ".git" ]; then
    echo "=== 首次运行，初始化 Git ==="
    git init
    git checkout -b "$BRANCH" 2>/dev/null || git branch -M "$BRANCH"
    git -c user.email="beyond19881217@example.com" -c user.name="Paul" config user.email "beyond19881217@example.com"
    git -c user.email="beyond19881217@example.com" -c user.name="Paul" config user.name "Paul"
    git remote add origin "$REMOTE" 2>/dev/null || true
    git add .
    git -c user.email="beyond19881217@example.com" -c user.name="Paul" commit -m "初始版本：多站点工作台"
    git push -u origin "$BRANCH" --force
    echo ""
    echo "✅ 首次推送完成。"
    echo "下一步：去 https://vercel.com 导入此仓库，即可获得固定链接。"
    exit 0
fi

# 检查是否有变化
CHANGES=$(git status --porcelain)
if [ -z "$CHANGES" ]; then
    echo "没有检测到文件变化，跳过部署。"
    exit 0
fi

# 提交并推送
MSG="${1:-自动更新 $(date '+%Y-%m-%d %H:%M')}"
git add .
git commit -m "$MSG"
git push origin "$BRANCH"

echo ""
echo "✅ 已推送：$MSG"
echo "Vercel 将自动部署，约 30 秒后分享链接即可看到最新内容。"
