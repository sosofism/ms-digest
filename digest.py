import os
import urllib.request
import xml.etree.ElementTree as ET
import datetime as dt
import email.utils

# Ленты можно добавлять и удалять: ("Название", "ссылка")
FEEDS = [
    ("Windows Blog", "https://blogs.windows.com/feed/"),
    ("Azure Blog", "https://azure.microsoft.com/en-us/blog/feed/"),
    ("Microsoft 365 Roadmap", "https://www.microsoft.com/releasecommunications/api/v2/m365/rss"),
    ("MSRC: обновления безопасности", "https://api.msrc.microsoft.com/update-guide/rss"),
    ("VS Code", "https://code.visualstudio.com/feed.xml"),
    (".NET Blog", "https://devblogs.microsoft.com/dotnet/feed/"),
]
DAYS = 7          # за сколько дней брать новости
MAX_PER_FEED = 10  # не больше записей из одной ленты

UTC = dt.timezone.utc
now = dt.datetime.now(UTC)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_date(s):
    if not s:
        return None
    d = None
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=UTC)
    return d


def items(root):
    for el in root.iter():
        if local(el.tag) in ("item", "entry"):
            d = {}
            for c in el:
                t = local(c.tag)
                if t == "link":
                    d.setdefault("link", c.get("href") or (c.text or "").strip())
                elif t in ("title", "pubDate", "published", "updated"):
                    d.setdefault(t, (c.text or "").strip())
            yield d


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 digest-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return ET.fromstring(r.read())


owner = os.environ.get("GITHUB_OWNER", "")
lines = []
if owner:
    lines += [f"@{owner}", ""]
lines += [f"# Дайджест Microsoft на {now:%d.%m.%Y}", ""]

for name, url in FEEDS:
    lines.append(f"## {name}")
    try:
        root = fetch(url)
    except Exception as e:
        lines += [f"Не удалось загрузить ленту: {e}", ""]
        continue
    rows = []
    for it in items(root):
        d = parse_date(it.get("pubDate") or it.get("published") or it.get("updated"))
        if d and now - d <= dt.timedelta(days=DAYS):
            rows.append(f"- [{it.get('title', 'без названия')}]({it.get('link', '')}) ({d:%d.%m})")
    if rows:
        lines += rows[:MAX_PER_FEED]
        if len(rows) > MAX_PER_FEED:
            lines.append(f"- и ещё {len(rows) - MAX_PER_FEED} записей в ленте")
    else:
        lines.append(f"За {DAYS} дней новых записей нет.")
    lines.append("")

with open("digest.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\n".join(lines))
