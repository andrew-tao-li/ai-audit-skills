#!/usr/bin/env python3
"""把对照组（别人的 skill）当前累计下载数追加进历史，供对比周节律。"""
import json, pathlib, sys, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import control_group as cg

HIST = pathlib.Path(__file__).resolve().parent / "log" / "control_history.jsonl"
snap = cg.snapshot()
HIST.parent.mkdir(parents=True, exist_ok=True)
with HIST.open("a", encoding="utf-8") as f:
    f.write(json.dumps({"ts": snap["ts"], "counts": snap["counts"]}, ensure_ascii=False) + "\n")
print("已记录 %d 个 skill 的当日累计数" % len(snap["counts"]))
