#!/bin/bash
# Audit Skill Box - 通知机制
# 支持：
#   1. 企业微信群机器人 Webhook（推荐，零配置）
#   2. macOS 本地 mail 命令（需要 SMTP 配置）
#   3. 仅写日志（如果都没配）
#
# 用法：
#   ./evolution/notify.sh "标题" "正文 markdown"
#   echo "测试" | ./evolution/notify.sh "test" -
#
# 配置：evolution/notify_config.json

set -e
# macOS bash 3.2 multibyte bug：双引号内展开含中文变量会损坏字节。按字节处理 + Python UTF-8 模式。
export LC_ALL=C
export PYTHONUTF8=1
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG_FILE="$ROOT/evolution/notify_config.json"

# === 读取配置 ===
# 优先环境变量 WECOM_WEBHOOK（来自私有文件 ~/.config/ai-audit-skills/env，**不进公开仓库**）；
# 否则回退到 evolution/notify_config.json。
WECOM_URL="${WECOM_WEBHOOK:-}"
if [ -z "$WECOM_URL" ] && [ -f "$CONFIG_FILE" ]; then
    WECOM_URL=$(python3 -c "
import json
try:
    c = json.load(open('$CONFIG_FILE'))
    if c.get('enabled') and c.get('wecom_webhook'):
        print(c['wecom_webhook'])
except: pass
" 2>/dev/null)
fi

# === 读入消息 ===
TITLE="${1:-Audit Skill Box 通知}"
shift || true
if [ $# -gt 0 ]; then
    BODY="$*"
else
    BODY=$(cat)
fi

# === Markdown 转纯文本（企业微信 text 类型不支持 markdown） ===
SIMPLE_BODY=$(printf '%s' "$BODY" | python3 -c '
import sys, re
text = sys.stdin.read()
text = re.sub(r"#{1,6}\s+", "", text)
text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
text = re.sub(r"\*([^*]+)\*", r"\1", text)
text = re.sub(r"`([^`]+)`", r"\1", text)
text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
print(text.strip())
')

# === 1. 优先：企业微信 Webhook ===
SENT=0

# 1a. 发送前判定（2026-12-17）
#   归属校验：标题必须落在允许清单里，防止把星球/其它内容混进「技能状态」。
#   当日去重：同一指纹当天只发一次，避免重复刷屏。
#   事实冲突：声称"失败/未发/未通过"的告警，若状态文件显示当天已成功 → 抑制。
#   判定结果一律写 notifications.log，可复核「为什么没发」。
GATE_LOG="$ROOT/evolution/log/notifications.log"
GATE_STATE="$ROOT/evolution/log/.notify_fingerprint.json"
GATE=$(/usr/bin/python3 - "$TITLE" "$SIMPLE_BODY" "$GATE_STATE" "$ROOT/evolution/state.json" <<'PY' 2>/dev/null || echo '{"allow":true,"reason":""}'
import hashlib, json, os, re, sys
from datetime import date, datetime
title, body, state_path, evo_state = sys.argv[1:5]
allowed = ("技能状态", "Audit Skill Box", "[Audit Box]")
reasons = []
if not any(title.startswith(p) for p in allowed):
    reasons.append("标题归属不在允许清单（%s）：%s" % ("/".join(allowed), title[:40]))
fp = hashlib.sha1(re.sub(r"\s+", " ", title + "|" + body).strip().encode("utf-8")).hexdigest()
today = date.today().isoformat()
try:
    store = json.load(open(state_path, encoding="utf-8"))
except Exception:
    store = {}
if store.get(fp, {}).get("date") == today:
    reasons.append("与今天已发过的同一条消息重复（指纹 %s）" % fp[:8])
claims = ("失败", "未发", "未通过", "未执行", "异常")
if any(c in body for c in claims):
    try:
        st = json.load(open(evo_state, encoding="utf-8"))
        ok = (st.get("health") or {}).get("status") == "ok" and not (st.get("open_failures") or [])
        if ok and "失败: 0" in body:
            reasons.append("消息含失败字样但状态文件显示当天无失败（事实冲突）")
    except Exception:
        pass
allow = not reasons
if allow:
    store[fp] = {"date": today, "title": title[:60]}
    try:
        os.makedirs(os.path.dirname(state_path), exist_ok=True)
        tmp = state_path + ".tmp"
        json.dump(store, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, state_path)
    except Exception:
        pass
print(json.dumps({"allow": allow, "reason": "；".join(reasons), "fingerprint": fp}, ensure_ascii=False))
PY
)
GATE_ALLOW=$(printf '%s' "$GATE" | /usr/bin/python3 -c 'import json,sys; print("yes" if json.load(sys.stdin).get("allow") else "no")' 2>/dev/null || echo yes)
GATE_REASON=$(printf '%s' "$GATE" | /usr/bin/python3 -c 'import json,sys; print(json.load(sys.stdin).get("reason",""))' 2>/dev/null || echo)
if [ "$GATE_ALLOW" != "yes" ]; then
    mkdir -p "$(dirname "$GATE_LOG")"
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] [suppressed] $TITLE 未发送：$GATE_REASON" >> "$GATE_LOG"
    echo "[notify] suppressed: $GATE_REASON" >&2
    SENT=2
fi

if [ -n "$WECOM_URL" ] && [ "$SENT" != "2" ]; then
    # 企业微信 markdown.content 上限为 4096 UTF-8 字节；超限会整条拒收（errcode 40058）。
    # 先按最终消息内容计字节，超限时跳过 Webhook，转邮件兜底，避免假报发送成功。
    MSG_BYTES=$(python3 -c '
import sys
title, body = sys.argv[1:3]
print(len(("【" + title + "】\n\n" + body).encode("utf-8")))
' "$TITLE" "$SIMPLE_BODY")
    if [ "$MSG_BYTES" -gt 4096 ]; then
        echo "[notify] WeCom skipped (markdown content ${MSG_BYTES} bytes > 4096-byte limit)" >&2
    else
        # 用 sys.argv 传入标题/正文，避免环境变量作用域与引号转义问题
        MSG_JSON=$(python3 -c '
import json, sys
title = sys.argv[1]
body = sys.argv[2]
content = "【" + title + "】\n\n" + body
print(json.dumps({"msgtype": "markdown", "markdown": {"content": content}}, ensure_ascii=False))
' "$TITLE" "$SIMPLE_BODY")
        HTTP_CODE=$(curl -s --connect-timeout 15 --max-time 45 -o /tmp/wecom_notify_resp.json -w "%{http_code}" \
        -X POST \
        -H "Content-Type: application/json" \
        -d "$MSG_JSON" \
        "$WECOM_URL" 2>&1 || echo "000")
        # 企业微信即使 HTTP 200 也可能返回 errcode != 0，需校验
        ERRCODE=$(python3 -c "import json; print(json.load(open('/tmp/wecom_notify_resp.json')).get('errcode','-1'))" 2>/dev/null || echo "-1")
        if [ "$HTTP_CODE" = "200" ] && [ "$ERRCODE" = "0" ]; then
            echo "[notify] WeCom sent: $TITLE" >&2
            SENT=1
        else
            echo "[notify] WeCom failed (HTTP $HTTP_CODE, errcode $ERRCODE)" >&2
        fi
    fi
fi

# === 2. fallback：邮件 ===
if [ "$SENT" = "0" ] && command -v mail >/dev/null 2>&1; then
    MAIL_RECIPIENT="${AUDIT_BOX_MAIL:-$(whoami)@$(hostname -f 2>/dev/null || echo localhost)}"
    if echo "$BODY" | mail -s "[Audit Box] $TITLE" "$MAIL_RECIPIENT" 2>/dev/null; then
        echo "[notify] mail sent to $MAIL_RECIPIENT: $TITLE" >&2
        SENT=1
    else
        echo "[notify] mail failed (SMTP 未配置), falling back to log" >&2
    fi
fi

# === 3. 兜底：写日志 ===
if [ "$SENT" = "0" ]; then
    LOG_FILE="$ROOT/evolution/log/notifications.log"
    mkdir -p "$(dirname "$LOG_FILE")"
    TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    {
        echo "===== [$TIMESTAMP] $TITLE ====="
        echo "$BODY"
        echo ""
    } >> "$LOG_FILE"
    echo "[notify] written to log: $LOG_FILE" >&2
fi
