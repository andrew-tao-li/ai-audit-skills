#!/usr/bin/env python3
"""认领守望：每天查一次 SkillHub 的「可认领数量」，**只有变化时才推企业微信**。

背景
  2026-11-28 绑定 GitHub 后，SkillHub 需要从 ClawHub 同步我们发布的 skill，
  同步完成后「可认领数量」才会从 0 变成 N（实测同步是天级，不是分钟级）。
  之前的守望脚本 3 小时就超时退出，等于承诺落空 → 改成**每天一次 + 变了才推**。

判定
  · 数量没变 → 静默（不打扰）
  · 数量变了 → 推一条，并给出下一步动作（去「我的 Skills」点「一键认领」）
  · 接口失败 → 静默（不因网络问题打扰），但把错误写进日志

用法
  python3 evolution/claim_watch.py            # 查一次，变了才推
  python3 evolution/claim_watch.py --dry      # 只打印，不推送、不写状态
  python3 evolution/claim_watch.py --force    # 无论变没变都推一次（调试用）
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
STATE = HERE / "log" / ".claim_state.json"
NOTIFY = HERE / "notify.sh"
ENV_FILE = pathlib.Path.home() / ".config" / "ai-audit-skills" / "env"
API = "https://api.skillhub.cn/api/v1/auth/github/status"


def load_env():
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("export "):
            s = s[7:]
        if "=" in s and not s.startswith("#"):
            k, _, v = s.partition("=")
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def fetch():
    token = os.environ.get("SKILLHUB_TOKEN", "")
    req = urllib.request.Request(API, headers={
        "Accept": "application/json",
        "User-Agent": "audit-claim-watch",
        **({"Authorization": "Bearer " + token} if token else {}),
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8") or "{}")


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    load_env()
    try:
        d = fetch()
    except Exception as e:
        print("查询失败（静默，不打扰）：%s" % e)
        return 0

    cur = int(d.get("claimableCount", 0) or 0)
    bound = bool(d.get("bound"))
    prev_state = load_state()
    prev = prev_state.get("claimableCount")
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")

    print("claimableCount=%d（上次 %s）｜bound=%s" % (cur, prev, bound))

    changed = (prev is None and cur > 0) or (prev is not None and cur != prev) or args.force
    if not changed:
        print("无变化 → 静默")
    else:
        if cur > 0:
            title = "[Audit Box] 有 %d 个 skill 可认领了" % cur
        else:
            title = "[Audit Box] 可认领数量变为 %d" % cur
        body = ("SkillHub 的「可认领」数量从 %s 变成 **%d**。\n\n"
                "下一步：打开 https://skillhub.cn/dashboard → 顶部卡片「一键认领」→ 确认。\n"
                "认领后这几个 listing 会获得「作者已验证」徽章，并关联 GitHub 账号 andrew-tao-li。\n\n"
                "（每次认领上限 5 个；%d 个一次点完。）") % (prev, cur, cur)
        if args.dry:
            print("[dry] " + title + "\n" + body)
        else:
            subprocess.run(["bash", str(NOTIFY), title, body],
                           capture_output=True, text=True, timeout=60)

    if not args.dry:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps({"claimableCount": cur, "bound": bound, "checked_at": ts},
                                    ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
