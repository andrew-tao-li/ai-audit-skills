#!/bin/bash
# 每天 10:00 单独发送 SkillHub 逐技能下载统计与下载归因表。
set -eu
export LC_ALL=C
export PYTHONUTF8=1
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# 通知 webhook / SkillHub token 只从仓库外私有 env 读取；不放进 plist。
ENV_FILE="$HOME/.config/ai-audit-skills/env"
if [ -f "$ENV_FILE" ]; then
    # shellcheck disable=SC1090
    . "$ENV_FILE"
fi

VERSION="$(cat "$ROOT/VERSION" 2>/dev/null || echo unknown)"
TITLE="技能状态｜SkillHub 下载"
PLATFORM_BLOCK="$(python3 evolution/skillhub_stats.py --slot hub)"
# 保留逐日采样日志，避免移出主日报后历史统计断档。
printf '\n===== %s =====\n%s\n' "$(date '+%F %T')" "$PLATFORM_BLOCK"
python3 evolution/attribution.py --weeks 8 > evolution/log/skillhub-attribution-latest.md 2> evolution/log/skillhub-attribution-latest.err || true
BODY="$PLATFORM_BLOCK

采集时间：$(date '+%Y-%m-%d %H:%M %Z')"

# 守住企微 Markdown 4096 字节上限，留余量给 notify.sh 的标题包装。
CONTENT_BYTES="$(python3 -c 'import sys; print(len(("【"+sys.argv[1]+"】\n\n"+sys.argv[2]).encode("utf-8")))' "$TITLE" "$BODY")"
if [ "$CONTENT_BYTES" -gt 3800 ]; then
    echo "SkillHub 通知正文过长：${CONTENT_BYTES} bytes（安全阈值 3800）；改发精简的逐技能统计。" >&2
    BODY="$PLATFORM_BLOCK

完整统计见本机 evolution/log/skillhub-notify-stdout.log。"
fi

bash evolution/notify.sh "$TITLE" "$BODY"
