#!/bin/bash
# publish.sh — 一键推送到 GitHub Pages (Jekyll)
# Usage: ./scripts/publish.sh "commit message"

set -e
cd "$(dirname "$0")/.."

MSG="${1:-publish: weekly update}"

echo "🗂  Refreshing README archive index from _posts/ ..."
python3 scripts/gen-readme.py || echo "⚠️ gen-readme failed, continuing with previous README"

echo "📦 Adding files..."
git add -A

echo "💬 Commit: $MSG"
git commit -m "$MSG" || { echo "⚠️ nothing to commit"; exit 0; }

echo "🚀 Pushing to GitHub..."
git -c http.proxy=http://192.168.1.210:7892 pull --rebase origin main || echo "⚠️ pull --rebase failed, pushing anyway"
no_proxy=github.com git push origin main || git -c http.proxy=http://192.168.1.210:7892 push origin main

echo ""
echo "✅ 已推送！GitHub Pages 正在自动构建..."
echo "🔗 1-2 分钟后访问: https://jackson-chu-sys.github.io/whats-up"
