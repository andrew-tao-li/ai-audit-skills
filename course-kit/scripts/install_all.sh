#!/bin/bash
# 一键装齐课程用的五个离线审计技能（官方 CLI）。
#
# 为什么是这个包：课程学员要装的是**五个主技能**（费用报销审计等）。
# 这个工具包只是入口 —— 它自己不含分析逻辑，也不改变那五个技能的下载计数，
# 所以「每期课程有多少人装了工具包」可以单独数出来（该包的 downloads），
# 而主技能的下载量照常增长（排序不受影响）。
set -u
export PATH=/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH

SKILLS=(
  andrew-tao-li-expense-audit
  andrew-tao-li-procurement-fraud
  andrew-tao-li-investigation-assistant
  andrew-tao-li-cn-entity-relation
  andrew-tao-li-audit-sql-builder
)

if ! command -v skillhub >/dev/null 2>&1; then
  echo "✗ 没找到 skillhub CLI。装法：npm i -g skillhub（或用官方客户端里的技能管理）。" >&2
  exit 1
fi

ok=0
for s in "${SKILLS[@]}"; do
  printf "▶ 安装 %s ... " "$s"
  if skillhub install "$s" >/dev/null 2>&1; then
    echo "✓"; ok=$((ok+1))
  else
    echo "✗（可手动执行：skillhub install $s）"
  fi
done

echo ""
echo "完成：$ok/${#SKILLS[@]} 个技能已安装。"
echo "装完建议先跑一次示例，并带上来源码：export AUDIT_SOURCE_TAG=<课程期号>"
