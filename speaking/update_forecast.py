"""Cập nhật forecast.json từ các trang công khai. Không dùng AI, không cần khóa.

Mỗi ngày: mở từng nguồn một lần (tôn trọng robots.txt), xem chủ đề nào còn được nhắc,
và thêm cue card mới khi có ít nhất 2 nguồn cùng nhắc. Chỉ lấy tên chủ đề;
gợi ý và câu hỏi Part 3 của đề mới được tạo theo mẫu có sẵn bên dưới.
"""
import datetime as dt, html, json, pathlib, re, time, urllib.parse, urllib.request, urllib.robotparser

F = pathlib.Path(__file__).parent / "forecast.json"
UA = "ms-trang-forecast-bot/1.0 (+https://github.com/trang20072001-coder/ms-trang)"
TODAY = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date().isoformat()
STOP = set("a an the of to you your that which who was were is are in on at for with and or had have has did do when time describe person someone something place would like about it its his her their them they very e g eg".split())


def allowed(url):
    p = urllib.parse.urlsplit(url)
    try:
        req = urllib.request.Request(f"{p.scheme}://{p.netloc}/robots.txt", headers={"User-Agent": UA})
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace").splitlines())
        return rp.can_fetch(UA, url)
    except urllib.error.HTTPError as e:
        return e.code == 404
    except Exception:
        return False


def lines(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "vi,en"})
    with urllib.request.urlopen(req, timeout=30) as r:
        t = r.read(4_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    return text_lines(t)


def text_lines(t):
    t = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", t)
    t = re.sub(r"(?i)<(br|/?(p|li|h\d|div|td|tr|ul|ol|a|section|article|summary))\b[^>]*>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).replace("’", "'")
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in t.split("\n")) if 3 < len(x) < 200]


SAME = {"movie": "film", "email": "message", "organized": "organised", "holiday": "trip", "travelled": "trip", "favorite": "favourite", "natural": "nature"}


def hit(topic, ls, more=False):
    # more: thêm khóa "m", chỉ dùng để nhận ra đề mới có trùng đề đã có hay không
    keys = [k.lower().split() for k in topic["k"] + (topic.get("m", []) if more else [])]
    top = 60 if topic["part"] == 1 else 160
    return any(len(l) <= top and any(all(re.search(r"\b" + re.escape(w), l.lower()) for w in k) for k in keys) for l in ls)


def words(s):
    return {re.sub(r"(ing|ed|es|s)$", "", w) for w in (SAME.get(x, x) for x in re.findall(r"[a-z]+", s.lower())) if w not in STOP}


def cues(ls):
    out = []
    for l in ls:
        m = re.search(r"\bDescribe ((?:an?|the|some|someone|something|your)\b[^.?!:|()]{8,90})", l)
        if m and len(words(m[1])) >= 2:
            out.append(m[1].strip(" -–,'\""))
    return out


KINDS = [
    (r"person|someone|friend|teacher|relative|member|neighbour|child|sportsperson|singer|actor",
     ["who this person is", "how you know about them", "what they are like"], "how you feel about them",
     ["What do people usually admire in others?", "How do the people around us influence us?", "Do you think people are different from the past?"]),
    (r"place|city|town|building|country|park|river|lake|home|house|shop|restaurant|area|village|museum",
     ["where it is", "what it is like there", "what people do there"], "how you feel about it",
     ["Why do some places attract more visitors than others?", "How have places like this changed over the years?", "Who should look after places like this?"]),
    (r"time|occasion|event|trip|journey|party|day|experience|situation|conversation|holiday|visit",
     ["when it happened", "who was with you", "what happened"], "how you felt about it",
     ["Why do people remember some events better than others?", "Do young and older people react differently to things like this?", "How might this kind of experience change in the future?"]),
    (r".", ["what it is", "how you first came across it", "how it is part of your life"], "why it matters to you",
     ["Why do people have different opinions about things like this?", "How has technology affected this?", "Will this be more or less important in the future?"]),
]


def make(cue, src, status):
    name = cue[0].upper() + cue[1:]
    name = name if len(name) <= 78 else name[:75].rsplit(" ", 1)[0] + "…"
    found = [(m.start(), i) for i, k in enumerate(KINDS[:3]) if (m := re.search(r"\b(" + k[0] + r")\b", " ".join(cue.lower().split()[:5])))]
    _, bul, why, p3 = KINDS[min(found)[1]] if found else KINDS[3]
    tid = "a" + re.sub(r"[^a-z0-9]", "", cue.lower())[:36]
    q = f"Describe {cue}.\nYou should say:\n" + "\n".join("– " + b for b in bul) + f"\nand explain {why}."
    base = dict(topic=name, vi="Đề mới được thêm tự động", status=status, season="", first=TODAY, last=TODAY, src=src, samples={}, auto=True, k=[" ".join(sorted(words(cue), key=len)[-3:])])
    return [dict(base, id=tid, part=2, q=[q]), dict(base, id=tid + "p3", part=3, q=p3)]


def update(d, pages):
    nxt = {s["id"] for s in d["sources"] if s.get("next")}
    for s in d["sources"]:
        if s["id"] in pages:
            s["checked"] = TODAY
    for t in d["topics"]:
        for sid, ls in pages.items():
            if hit(t, ls):
                t["last"] = TODAY
                if sid not in t["src"]:
                    t["src"].append(sid)
    known = [words(t["topic"]) | words(t["q"][0].split("\n")[0]) for t in d["topics"] if t["part"] == 2]
    p2 = [t for t in d["topics"] if t["part"] == 2]
    groups = []
    for sid, ls in pages.items():
        for c in dict.fromkeys(cues(ls)):
            w = words(c)
            if any(len(w & k) / len(w) >= 0.6 for k in known) or any(hit(t, [c.lower()], True) for t in p2):
                continue
            for g in groups:
                if len(w & g["w"]) / len(w | g["w"]) >= 0.6:
                    g["src"].setdefault(sid, c)
                    break
            else:
                groups.append(dict(w=w, src={sid: c}))
    ids, added = {t["id"] for t in d["topics"]}, 0
    for g in sorted(groups, key=lambda g: -len(g["src"])):
        if len(g["src"]) < 2 or added >= 5:
            break
        new = make(min(g["src"].values(), key=len), list(g["src"]), "forecast" if set(g["src"]) <= nxt else "reported")
        if new[0]["id"] not in ids:
            d["topics"] += new
            ids |= {x["id"] for x in new}
            added += 1
    d["updated"] = TODAY
    return added


def main():
    d, pages = json.loads(F.read_text("utf-8")), {}
    for s in d["sources"]:
        if s.get("fetch") is False:
            continue
        try:
            if not allowed(s["url"]):
                print("Bỏ qua, trang không cho phép:", s["name"]); continue
            ls = lines(s["url"])
            if len(ls) < 30:
                print("Bỏ qua, trang gần như trống:", s["name"]); continue
            pages[s["id"]] = [l if "Describe " in l else l.lower() for l in ls]
            print("Đã đọc:", s["name"], len(ls), "dòng")
        except Exception as e:
            print("Không mở được:", s["name"], type(e).__name__, getattr(e, "code", ""))
        time.sleep(3)
    if not pages:
        print("Không đọc được nguồn nào, giữ nguyên kho đề."); return
    n = update(d, pages)
    F.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
    print(f"Đọc {len(pages)}/{len(d['sources'])} nguồn, thêm {n} đề mới.")


if __name__ == "__main__":
    main()
