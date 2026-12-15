#!/bin/bash
# 安装 launchd 任务
# 用法：./install_launchd.sh install | uninstall | status

LABEL="com.audit.skill.box"
PLIST_SRC="$(cd "$(dirname "$0")" && pwd)/com.audit.skill.box.plist"
PLIST_DST="$HOME/Library/LaunchAgents/${LABEL}.plist"
SKILLHUB_LABEL="com.audit.skillhub.report"
SKILLHUB_PLIST_SRC="$(cd "$(dirname "$0")" && pwd)/com.audit.skillhub.report.plist"
SKILLHUB_PLIST_DST="$HOME/Library/LaunchAgents/${SKILLHUB_LABEL}.plist"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

case "$1" in
    install)
        # 保留既有主日报 plist（可能含本机环境定制）；只安装其模板对应的旧任务。
        mkdir -p "$HOME/Library/LaunchAgents"
        cp "$PLIST_SRC" "$PLIST_DST"
        launchctl load "$PLIST_DST"
        echo "Installed: $PLIST_DST"
        echo "Run 'launchctl list | grep audit' to verify"
        ;;
    uninstall)
        launchctl unload "$PLIST_DST" 2>/dev/null
        rm -f "$PLIST_DST"
        echo "Uninstalled: $LABEL"
        ;;
    install-skillhub)
        mkdir -p "$HOME/Library/LaunchAgents"
        launchctl unload "$SKILLHUB_PLIST_DST" 2>/dev/null || true
        sed "s|/Users/taoli/ai-audit-skills/repo|$ROOT|g" "$SKILLHUB_PLIST_SRC" > "$SKILLHUB_PLIST_DST"
        plutil -lint "$SKILLHUB_PLIST_DST"
        launchctl load "$SKILLHUB_PLIST_DST"
        echo "Installed: $SKILLHUB_PLIST_DST (daily at 10:00)"
        ;;
    uninstall-skillhub)
        launchctl unload "$SKILLHUB_PLIST_DST" 2>/dev/null || true
        rm -f "$SKILLHUB_PLIST_DST"
        echo "Uninstalled: $SKILLHUB_LABEL"
        ;;
    status)
        launchctl list | grep audit || echo "Not loaded"
        ;;
    run-now)
        launchctl start "${LABEL}"
        echo "Triggered immediate run"
        ;;
    run-skillhub-now)
        launchctl start "${SKILLHUB_LABEL}"
        echo "Triggered immediate SkillHub report"
        ;;
    *)
        echo "Usage: $0 {install|uninstall|install-skillhub|uninstall-skillhub|status|run-now|run-skillhub-now}"
        exit 1
        ;;
esac
