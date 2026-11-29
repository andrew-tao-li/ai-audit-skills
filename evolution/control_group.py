#!/usr/bin/env python3
"""对照实验：别人的 skill 有没有同样的「周六尖峰」？

要回答的问题
  费用报销审计每周六稳定 +40~42（其余 4 个 skill 没有），到底是谁在拉？
  · 若是**平台侧**（每周榜单/推荐位轮换、周末批量曝光）→ 别人家的 skill 也该同相位尖峰
  · 若是**我们自己的渠道**（某群体/某自动化）→ 别人的 skill 不会有这个节律

做法
  每天记录一批**别人家**的 skill 的累计下载数（同赛道、不同作者、中等量级 + 一个头部），
  与我们的 5 个 skill 并排算出日增量。
  跑满一周（含 2 个周六）后对比：
    · 别人家也在周六跳 → 平台侧原因（我们只是榜上被推了）
    · 别人家不跳       → 是我们自己的某个渠道（那就顺着渠道找）

用法
  python3 evolution/control_group.py --init     # 记第一份快照
  python3 evolution/control_group.py            # 打印今天各 skill 的日增量
  python3 evolution/control_group.py --json
"""
import argparse
import json
import os
import sys
import pathlib
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
STATE = HERE / "log" / "control_group.json"
API = "https://api.skillhub.cn/api/skills"

# 对照组：同赛道、不同作者。刻意混入不同量级（看尖峰是否与量级相关）
CONTROL = [
    "china-audit",                       # 8499
    "finance-compliance-review-skill",   # ~7934
    "tutu-financial-report-risk-scan",   # ~12161
    "internal-control-diagnosis-expert",  # ~2118
    "financial-report-crosscheck",       # ~1365
    "tax-professional",                  # ~6777
    "compliance-antifraud-advisor",      # ~81
    "anti-fraud",                        # 头部 ~172 万
]
OURS = [
    "andrew-tao-li-expense-audit",
    "andrew-tao-li-procurement-fraud",
    "andrew-tao-li-investigation-assistant",
    "andrew-tao-li-cn-entity-relation",
    "andrew-tao-li-audit-sql-builder",
]


def fetch(slug: str):
    url = "%s?keyword=%s&pageSize=5" % (API, urllib.parse.quote(slug))
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json",
                                                   "User-Agent": "ai-audit-control"})
        with urllib.request.urlopen(req, timeout=20) as r:
            items = (json.loads(r.read().decode("utf-8") or "{}").get("data") or {}).get("skills") or []
        for i in items:
            if i.get("slug") == slug:
                return i.get("downloads", 0)
    except Exception:
        return None
    return None


def snapshot() -> dict:
    out = {"ts": datetime.now(timezone.utc).isoformat(), "counts": {}}
    for s in OURS + CONTROL:
        v = fetch(s)
        if v is not None:
            out["counts"][s] = v
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", action="store_true", help="记第一份快照")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.init:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        snap = snapshot()
        STATE.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("✓ 快照已记（%d 个 skill）" % len(snap["counts"]))
        for k, v in snap["counts"].items():
            print("   %-46s %s" % (k, v))
        return 0

    if not STATE.exists():
        print("✗ 还没有初始快照，先跑 --init", file=__import__("sys").stderr)
        return 1
    prev = json.loads(STATE.read_text(encoding="utf-8"))
    cur = snapshot()
    rows = []
    for s in OURS + CONTROL:
        if s in prev["counts"] and s in cur["counts"]:
            rows.append((s, cur["counts"][s] - prev["counts"][s], cur["counts"][s]))
    rows.sort(key=lambda x: -x[1])
    if args.json:
        print(json.dumps({"rows": rows}, ensure_ascii=False, indent=2))
        return 0
    print("## 对照组：日增量（vs 上次快照 %s）\n" % prev["ts"][:16])
    print("| skill | 类型 | 日增量 | 累计 |")
    print("|---|---|---|---|")
    for s, d, tot in rows:
        kind = "**我们的**" if s in OURS else "对照"
        print("| %s | %s | %+d | %d |" % (s, kind, d, tot))
    return 0


if __name__ == "__main__":
    sys.exit(main())
