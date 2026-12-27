"""Kiểm tra forecast.json trước khi đẩy lên. Chạy: python3 speaking/check_forecast.py"""
import json, pathlib, re, sys

d = json.loads((pathlib.Path(__file__).parent / "forecast.json").read_text("utf-8"))
bad, day = [], re.compile(r"\d{4}-\d\d-\d\d$")
src = {s["id"] for s in d["sources"]}
for s in d["sources"]:
    if not s["url"].startswith("https://") or not s["name"] or not day.match(s["checked"]):
        bad.append(f"nguồn {s['id']}")
if not day.match(d["updated"]) or not day.match(d["start"]):
    bad.append("ngày cập nhật")
seen = set()
for t in d["topics"]:
    ok = (re.fullmatch(r"[a-z0-9]{3,40}", t["id"]) and t["id"] not in seen and t["part"] in (1, 2, 3)
          and t["status"] in ("reported", "forecast") and t["src"] and set(t["src"]) <= src
          and 1 <= len(t["q"]) <= 8 and all(isinstance(q, str) and 8 < len(q) < 500 for q in t["q"])
          and 0 < len(t["topic"]) <= 80 and day.match(t["first"]) and day.match(t["last"]))
    for i, s in t.get("samples", {}).items():
        ok = ok and i.isdigit() and int(i) < len(t["q"]) and 100 < len(s["bai"]) < 2200
        ok = ok and all(w["en"] and w["vi"] for w in s["tu"])
    if t["part"] == 2 and (len(t["q"]) != 1 or not t["q"][0].startswith("Describe ")): ok = False
    if not ok: bad.append(f"chủ đề {t['id']}")
    seen.add(t["id"])
if bad: sys.exit("LỖI: " + ", ".join(bad))
n = sum(len(t["q"]) for t in d["topics"]); m = sum(len(t.get("samples", {})) for t in d["topics"])
print(f"OK: {len(d['topics'])} chủ đề, {n} câu, {m} bài mẫu, {len(src)} nguồn")
