#!/usr/bin/env python3
"""Lists YouTube candidates for the daily list: candidates.py [--used videos.json] [--lessons | --dance] "query" ["query" ...]
Keeps 1 to 10 minute videos that can play inside the app, and drops songs, live streams and ones already used.
--lessons is for music lessons (Carnatic, Hindustani, instruments): titles may say music or sing,
but songs, rhymes and film music are still dropped. --dance also lets dance through, for children's classical and folk dance.
Rhyme channels such as CoComelon and Infobells are never listed."""
import concurrent.futures as cf, json, re, subprocess, sys, urllib.parse

SONG = re.compile(r"\b(songs?|rhymes?|music|lullab\w*|sing|dance|karaoke|dj|remix|patalu|paatalu|geyalu)\b|పాట|గేయ|పద్య", re.I)
LESSON_SONG = re.compile(r"\b(songs?|rhymes?|lullab\w*|dance|karaoke|dj|remix|movie|film|bollywood|tollywood|patalu|paatalu|geyalu)\b|పాట|గేయ|పద్య", re.I)
RHYME_CHANNEL = re.compile(r"infobells|coco\s?melon|chu\s?chu|little baby bum|pinkfong|super simple|loo\s?loo|bounce patrol|rhymes?|kids songs?|lullab", re.I)
BAD = re.compile(r"horror|ghost|deyyam|scary|witch|kill|murder|blood|gun\b|love story|atha|kodalu|wife|husband|దెయ్య|అత్త|కోడలు|భార్య|మంత్రగత్తె", re.I)


def get(url, *extra):
    r = subprocess.run(["curl", "-sL", "-m", "25", *extra, "--", url], capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def text(node):
    return (node or {}).get("simpleText") or "".join(r.get("text", "") for r in (node or {}).get("runs", []))


def walk(node):
    if isinstance(node, dict):
        if "videoRenderer" in node:
            yield node["videoRenderer"]
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def search(query):
    page = get("https://www.youtube.com/results?hl=en&search_query=" + urllib.parse.quote_plus(query))
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", page, re.S)
    out = []
    for v in walk(json.loads(m[1])) if m else []:
        parts = text(v.get("lengthText")).split(":")
        if not all(p.isdigit() for p in parts):
            continue  # live or upcoming
        secs = 0
        for p in parts:
            secs = secs * 60 + int(p)
        snip = " ".join(text(s.get("snippetText")) for s in v.get("detailedMetadataSnippets", []))
        out.append(dict(id=v["videoId"], title=text(v.get("title")).strip(), secs=secs, channel=text(v.get("ownerText")),
                        views=text(v.get("viewCountText")), age=text(v.get("publishedTimeText")), about=snip[:160], query=query))
    return out


def plays_in_app(video):
    page = get("https://www.youtube.com/embed/" + video["id"], "-e", "https://kidsafevideo.app/")
    m = re.search(r'previewPlayabilityStatus\\?":\{\\?"status\\?":\\?"(\w+)\\?",\\?"playableInEmbed\\?":(true|false)', page)
    return bool(m) and m.groups() == ("OK", "true")


def main():
    args, used = sys.argv[1:], set()
    if args[:1] == ["--used"]:
        used = {v["id"] for v in json.load(open(args[1], encoding="utf-8"))["videos"]}
        args = args[2:]
    song = SONG
    if args[:1] == ["--lessons"]:
        song, args = LESSON_SONG, args[1:]
    elif args[:1] == ["--dance"]:
        song, args = re.compile(LESSON_SONG.pattern.replace("|dance|", "|"), re.I), args[1:]
    seen = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for rows in ex.map(search, args):
            for v in rows:
                if 60 <= v["secs"] <= 600 and v["id"] not in used and not song.search(v["title"]) and not BAD.search(v["title"]) and not RHYME_CHANNEL.search(v["channel"]):
                    seen.setdefault(v["id"], v)
        rows = list(seen.values())
        ok = list(ex.map(plays_in_app, rows))
    for v, good in zip(rows, ok):
        if good:
            print(f'{v["id"]} | {v["secs"]//60}:{v["secs"]%60:02d} | {v["channel"]} | {v["views"]} | {v["age"]} | {v["title"]} | {v["about"]}')
    print(f"{sum(ok)} of {len(rows)} play inside the app", file=sys.stderr)


main()
