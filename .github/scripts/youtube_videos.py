#!/usr/bin/env python3
"""Rozana: YouTube channel ki nayi video website ke `videos` list mein lagata hai.

Sirf un apps ko chherta hai jin ki video abhi YouTube par nahi lagi
(apni mp4 file wali, ya jin ki koi line nahi). Jo naam saaf na mile us ko chhor deta hai.
Nayi app ke liye RULES mein us ki line daalein.
"""
import os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCs14aJ4asCBTbaKFXRBDbkw"
OWNER = "Qureshi Software Hub"
PAGE = "index.html"

# app id -> video ke naam ke pehle hisse ("|" se pehle) mein yeh lafz hon
RULES = {
    "death": r"\b(death|janaza|mayyat|mayat|kafan)\b",
    "money": r"money transfer|easy ?paisa|jazz ?cash|profit tracker|\bep hisaab\b",
    "elec": r"\belectric(al)? (shop|store|repair\w*|goods|software)\b|\belectronics? repair",
    "repair": r"\bmobile (phone )?repair",
    "umrah": r"\bumrah?\b",
    "bikecom": r"\b(bike|motor ?cycle)\b.*\b(committee|comm?it?ty|lucky draw)\b",
    "weld": r"\bwelding\b",
    "chat": r"\bchat ?bot\b|whatsapp bot|chat manager|auto reply",
}


def read_feed():
    if os.environ.get("FEED_FILE"):
        return open(os.environ["FEED_FILE"], "rb").read()
    err = None
    for n in range(5):
        try:
            req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=30).read()
        except Exception as e:  # YouTube kabhi kabhi 404/500 deta hai
            err = e
            print(f"Koshish {n + 1}: {e}")
            time.sleep(20 * (n + 1))
    sys.exit(f"YouTube ki list nahi khuli: {err}")


def parse(xml):
    ns = {"a": "http://www.w3.org/2005/Atom", "y": "http://www.youtube.com/xml/schemas/2015"}
    root = ET.fromstring(xml)
    if (root.findtext("a:title", "", ns) or "").strip() != OWNER:
        sys.exit("Yeh feed hamare channel ki nahi lagti")
    out = []
    for e in root.findall("a:entry", ns):
        vid, title = e.findtext("y:videoId", "", ns), e.findtext("a:title", "", ns)
        if re.fullmatch(r"[\w-]{11}", vid):
            out.append((vid, title))
    if not out:
        sys.exit("Feed mein koi video nahi mili")
    return out


def main():
    html = open(PAGE, encoding="utf-8", newline="").read()
    m = re.search(r"const videos=\{\n(.*?)^\};", html, re.S | re.M)
    if not m:
        sys.exit("index.html mein videos list nahi mili")
    block = m.group(1)
    have = dict(re.findall(r"^(\w+):'([^']+)'", block, re.M))
    cards = set(re.findall(r"^\{id:'(\w+)'", html, re.M))
    videos = parse(read_feed())
    print(f"Feed mein {len(videos)} videos")
    done, skipped, remove = [], [], []
    for vid, title in videos:
        if any(vid in link for link in have.values()):
            continue
        head = title.split("|")[0]
        hits = [a for a, r in RULES.items() if re.search(r, head, re.I)]
        if len(hits) != 1 or hits[0] not in cards or "youtube.com" in have.get(hits[0], ""):
            skipped.append(title)
            continue
        app, link = hits[0], f"https://www.youtube.com/embed/{vid}"
        old = have.get(app)
        if old:
            block = block.replace(f"{app}:'{old}'", f"{app}:'{link}'", 1)
            if re.fullmatch(r"video/\w+\.mp4", old):
                remove.append(old)
        else:
            block += f"{app}:'{link}',\n"
        have[app] = link
        done.append(app)
    if done:
        html = html[: m.start(1)] + block + html[m.end(1):]
        open(PAGE, "w", encoding="utf-8", newline="").write(html)
        for f in remove:
            if os.path.exists(f):
                os.remove(f)
    wait = sorted(a for a in cards if "youtube.com" not in have.get(a, ""))
    report = "\n".join([
        "Lagayi: " + (", ".join(done) or "koi nayi nahi"),
        "Naam saaf nahi mila, khud dekhein: " + ("; ".join(skipped) or "koi nahi"),
        "YouTube par aana baqi: " + (", ".join(wait) or "koi nahi"),
    ])
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(report.replace("\n", "\n\n") + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write("apps=" + ", ".join(done) + "\n")


if __name__ == "__main__":
    main()
