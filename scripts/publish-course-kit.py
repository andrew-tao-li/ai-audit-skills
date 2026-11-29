#!/usr/bin/env python3
"""按课程期次发布「课程工具包」到 SkillHub（每期一个独立 slug → 该期安装数单独可数）。

为什么用「工具包」这个独立条目，而不是给主 skill 建别名
  · 别名会把下载量从主条目搬走 → 主条目的 downloads 掉了 → **排序跟着掉**
    （平台搜索是按下载量排的，别名会同时抢主条目的搜索位）。等于拿排序换归因。
  · 工具包是**另一个条目**：学员照旧装那五个主 skill（下载照常增长、排序不受影响），
    额外装一个工具包 → 「这一期有多少人装了工具包」就是一个**独立计数**，
    和主 skill 的增量一比，还能交叉验证「每人平均装了几个」。

用法
  python3 scripts/publish-course-kit.py --code W46
  python3 scripts/publish-course-kit.py --code W46 --dry
"""
import argparse
import importlib.util
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
KIT = ROOT / "course-kit"


def load_publisher():
    """复用 publish-skillhub.py 的 publish()（同一套 multipart 契约）。"""
    spec = importlib.util.spec_from_file_location("ps", ROOT / "scripts" / "publish-skillhub.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def build_kit(code: str, tmp: pathlib.Path, label: str = None) -> tuple:
    """把 course-kit/ 复制一份并改写成当期 slug，返回 (目录, payload)。"""
    import shutil
    if tmp.exists():
        shutil.rmtree(tmp)
    shutil.copytree(KIT, tmp)

    slug = "andrew-tao-li-audit-course-%s" % code.lower()
    display = "AI审计课程工具包 · %s" % (label or code.upper())
    version = "1.0.0"

    sk = tmp / "SKILL.md"
    t = sk.read_text(encoding="utf-8")
    t = re.sub(r"(?m)^slug:.*$", "slug: %s" % slug, t)
    t = re.sub(r"(?m)^displayName:.*$", "displayName: %s" % display, t)
    t = re.sub(r"(?m)^version:.*$", "version: %s" % version, t)
    sk.write_text(t, encoding="utf-8")

    mf = tmp / "manifest.json"
    mf.write_text(mf.read_text(encoding="utf-8").replace(
        '"id": "audit-course-kit"', '"id": "%s"' % slug), encoding="utf-8")

    text = t
    fm = text.split("---", 2)[1]
    payload = {
        "slug": slug,
        "version": version,
        "displayName": display,
        "summary": "一键装齐五个离线审计技能（费用报销审计、采购舞弊红旗筛查、授权内调查材料整理、中国工商关联排查、审计取数 SQL 生成器）。",
        "description": ("课程学员的一键安装包：把五个离线审计技能一次装齐。完全离线、不上传数据、"
                        "不调用大模型。分析是确定性计算，判断交给你的 Agent。"),
        "tags": ["审计", "费用审计", "反舞弊", "工具上手"],
        "license": "MIT-0",
        "homepage": "https://github.com/andrew-tao-li/ai-audit-skills",
        "changelog": "%s 工具包：五个离线审计技能一键装齐 + 来源码自报（可选）。" % (label or code.upper()),
        "category": "professional",
        "subCategories": ["pro-risk-control"],
    }
    return tmp, payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True, help="课程期号，如 W46")
    ap.add_argument("--label", default=None, help="显示用期号（默认用 --code）")
    ap.add_argument("--dry", action="store_true", help="只打印 payload，不发")
    args = ap.parse_args()

    ps = load_publisher()
    tmp = pathlib.Path("/tmp/course-kit-%s" % args.code.lower())
    tmp, payload = build_kit(args.code, tmp, args.label)

    print("▶ 课程工具包 payload：")
    for k in ("slug", "version", "displayName", "tags", "license"):
        print("   %-12s %s" % (k, payload[k]))
    if args.dry:
        print("\nDRY：未发送。")
        return 0

    token = ps.load_token()
    if not token:
        print("✗ 未找到 SKILLHUB_TOKEN（~/.config/ai-audit-skills/env）", file=sys.stderr)
        return 1
    code, body = ps.publish(tmp, payload, token)
    ok = code in (200, 201) and body.get("ok", True) is not False
    print("   → HTTP %s %s" % (code, "✓ 已提交（待安全扫描）" if ok else "✗ %s" % body))
    if not ok:
        return 1
    print("   slug=%s  →  这一期的安装数会单独记在这个条目上" % payload["slug"])
    print("   查它：https://api.skillhub.cn/api/skills?keyword=%s" % payload["slug"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
