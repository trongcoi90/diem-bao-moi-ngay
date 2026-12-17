#!/usr/bin/env python3
"""Điểm Báo Mỗi Ngày — cập nhật tin mới từ RSS các báo lớn VN.

Chạy:  python3 update-news.py
  - Đọc danh sách feed từ sources.md (dòng "- Tên báo | URL" dưới tiêu đề "## Chuyên mục").
  - Fetch từng feed, chỉ lấy tin trong 24 giờ gần nhất.
  - Loại trùng: cùng link, hoặc tiêu đề tương tự nhau (cùng sự kiện nhiều báo đưa).
  - Mục ghim trong pinned.json (nếu có) được chèn lên ĐẦU chuyên mục tương
    ứng sau khi gom RSS, không tính vào giới hạn 12 tin/chuyên mục.
  - Ghi news.json cho ngày hôm nay + in log số tin mỗi báo.

Chỉ dùng thư viện chuẩn Python (urllib, xml.etree, html, re, json, difflib).
"""
import difflib
import gzip
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCES_MD = os.path.join(BASE_DIR, "sources.md")
NEWS_JSON = os.path.join(BASE_DIR, "news.json")
PINNED_JSON = os.path.join(BASE_DIR, "pinned.json")

VN_TZ = timezone(timedelta(hours=7))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Accept-Encoding": "identity"}

CATEGORY_ORDER = ["Thời sự", "Kinh tế", "Pháp luật", "Thể thao", "Giải trí", "Công nghệ", "Đời sống"]
MAX_ITEMS_PER_FEED = 40        # chỉ xét N tin mới nhất của mỗi feed
MAX_ITEMS_PER_CATEGORY = 12    # tối đa tin mỗi chuyên mục
MAX_ITEMS_PER_SOURCE = 5       # tối đa tin cùng 1 báo trong 1 chuyên mục
WINDOW_HOURS = 24              # chỉ lấy tin trong 24 giờ gần nhất
SUMMARY_MAX_LEN = 160          # tóm tắt tối đa ~160 ký tự


def read_sources():
    """Đọc sources.md -> {chuyên mục: [(tên báo, url), ...]}."""
    sources = {}
    current = None
    pat = re.compile(r"^-\s*(.+?)\s*\|\s*(https?://\S+)\s*$")
    with open(SOURCES_MD, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("## "):
                name = line[3:].strip()
                current = name if name in CATEGORY_ORDER else None
                if current:
                    sources.setdefault(current, [])
            elif current:
                m = pat.match(line.strip())
                if m:
                    sources[current].append((m.group(1).strip(), m.group(2).strip()))
    return sources


def unescape_deep(text, rounds=3):
    """Giải entity HTML lặp tới khi ổn định (feed hay mã hoá 2 lớp: &amp;apos;)."""
    prev = text
    for _ in range(rounds):
        cur = html.unescape(prev)
        if cur == prev:
            return cur
        prev = cur
    return prev


def parse_date(raw):
    """Parse pubDate RSS sang datetime có tz. Trả None nếu không parse được."""
    if not raw:
        return None
    raw = raw.strip()
    # CafeF dùng múi giờ rút gọn "+07" — parsedate hiểu nhầm thành +00:07 (7 phút)!
    raw = re.sub(r" ([+-])(\d{2})$", r" \g<1>\g<2>00", raw)
    # 1. RFC 822: "Sat, 05 Dec 2026 11:10:56 +0700" / "Sat, 05 Dec 26 11:23:00 +07"
    try:
        dt = parsedate_to_datetime(raw)
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=VN_TZ)
            return dt
    except (TypeError, ValueError):
        pass
    # 2. Tuổi Trẻ: "12/5/2026 11:12:00 AM" (giờ VN, không tz)
    for fmt in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %H:%M:%S",
                "%a, %d %b %y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %z"):
        try:
            dt = datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=VN_TZ)
            return dt
        except ValueError:
            continue
    return None


def clean_text(raw):
    """Bỏ thẻ HTML trong description RSS, giải entity, cắt gọn còn 1-2 dòng."""
    if not raw:
        return ""
    text = unescape_deep(raw)
    text = re.sub(r"<[^>]+>", " ", text)   # bỏ thẻ HTML (kể cả <img>)
    text = unescape_deep(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > SUMMARY_MAX_LEN:
        cut = text[:SUMMARY_MAX_LEN].rsplit(" ", 1)[0]
        text = cut + "…"
    return text


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Chặn redirect để bắt body (khoahoc.tv trả RSS ngay trong body của 302)."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _fetch_bytes(url):
    """Fetch 1 URL, trả (data, content_encoding). Xử lý 2 kiểu redirect:
    - khoahoc.tv/rss: trả 302 nhưng body chính là RSS -> dùng body đó.
    - nld.com.vn/rss/*.rss: 301 sang tuoitre.vn/nld/rss/*.rss -> theo redirect."""
    req = urllib.request.Request(url, headers=UA)
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(req, timeout=20) as r:
            return r.read(), r.headers.get("Content-Encoding")
    except urllib.error.HTTPError as e:
        body = e.read()
        head = body[:200].lstrip()
        if head.startswith(b"<?xml") or head.startswith(b"<rss"):
            return body, e.headers.get("Content-Encoding")
        loc = e.headers.get("Location")
        if loc and e.code in (301, 302, 303, 307, 308):
            req2 = urllib.request.Request(urllib.parse.urljoin(url, loc), headers=UA)
            with urllib.request.urlopen(req2, timeout=20) as r2:
                return r2.read(), r2.headers.get("Content-Encoding")
        raise


def fetch_feed(url):
    """Fetch 1 feed RSS -> list dict {title, link, summary, published (datetime)}."""
    data, encoding = _fetch_bytes(url)
    if encoding == "gzip":
        data = gzip.decompress(data)
    root = ET.fromstring(data)
    items = []
    for el in root.findall(".//item")[:MAX_ITEMS_PER_FEED]:
        title = (el.findtext("title") or "").strip()
        title = unescape_deep(title)
        link = (el.findtext("link") or "").strip()
        desc = el.findtext("description") or ""
        # Một số feed để mô tả trong content:encoded
        if not desc:
            for child in el:
                if child.tag.endswith("}encoded"):
                    desc = child.text or ""
                    break
        summary = clean_text(desc)
        # Bỏ tóm tắt nếu chỉ lặp lại đúng tiêu đề (nhiều feed Tuổi Trẻ làm vậy)
        if summary == title:
            summary = ""
        elif summary.startswith(title):
            rest = summary[len(title):].strip(" -–—:").strip()
            summary = rest if len(rest) > 20 else ""
        pub = parse_date(el.findtext("pubDate") or el.findtext("date") or "")
        if title and link:
            items.append({
                "title": title,
                "link": link,
                "summary": summary,
                "published": pub,
            })
    return items


def norm_title(title):
    t = title.lower()
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


def _parse_pin_date(raw, fallback):
    """Parse pinned_on (YYYY-MM-DD hoặc ISO datetime) -> date. Lỗi -> fallback."""
    if raw:
        try:
            dt = datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00"))
            return dt.date() if isinstance(dt, datetime) else dt
        except ValueError:
            pass
    return fallback


def read_pinned():
    """Đọc pinned.json -> list mục ghim (đúng format mục trong news.json,
    kèm "category" tùy chọn, mặc định "Thời sự", và "pinned_on" là ngày ghim).
    Trả [] nếu file không có hoặc lỗi. Mục ghim do người viết tay, không qua
    lọc 24h và không tính vào giới hạn tin/chuyên mục của RSS.
    Quy tắc ghim (user chốt 09/12/2026): tối đa 4 bài mới nhất ở đầu mục Thời
    sự; bài ghim giữ 4 ngày kể từ ngày ghim (pinned_on), sau 4 ngày tự gỡ;
    khi thêm bài thứ 5 thì gỡ bài cũ nhất kể cả khi chưa đủ 4 ngày. Hạn tính
    từ ngày ghim, không phải ngày đăng của bài gốc — video cần 1-2 ngày mới
    lên xu hướng nên bài ghim phải sống qua mọi lần cập nhật tự động."""
    if not os.path.exists(PINNED_JSON):
        return []
    try:
        with open(PINNED_JSON, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        print(f"  WARN pinned.json lỗi, bỏ qua: {e}")
        return []
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return []
    try:
        mtime = datetime.fromtimestamp(os.path.getmtime(PINNED_JSON), tz=VN_TZ).date()
    except OSError:
        mtime = datetime.now(VN_TZ).date()
    pinned = []
    for it in data:
        if not isinstance(it, dict) or not it.get("title") or not it.get("url"):
            continue
        cat = it.get("category") or "Thời sự"
        if cat not in CATEGORY_ORDER:
            cat = "Thời sự"
        pin_date = _parse_pin_date(it.get("pinned_on") or it.get("pinned_at"), mtime)
        pinned.append({
            "title": it["title"],
            "summary": it.get("summary", ""),
            "url": it["url"],
            "source": it.get("source", ""),
            "published_at": it.get("published_at", ""),
            "published_display": it.get("published_display", ""),
            "category": cat,
            "pinned_on": pin_date.isoformat(),
            "_pin_date": pin_date,
        })
    return pinned


def is_duplicate(candidate, kept):
    """Trùng nếu cùng link, hoặc tiêu đề tương tự >= 0.75 với tin đã giữ."""
    n = norm_title(candidate["title"])
    for k in kept:
        if candidate["link"] == k["link"]:
            return True
        if difflib.SequenceMatcher(None, n, norm_title(k["title"])).ratio() >= 0.75:
            return True
    return False


def main():
    now = datetime.now(VN_TZ)
    cutoff = now - timedelta(hours=WINDOW_HOURS)
    today = now.strftime("%Y-%m-%d")
    sources = read_sources()
    total_feeds = sum(len(v) for v in sources.values())
    print(f"Điểm Báo Mỗi Ngày — cập nhật {today} (tin trong {WINDOW_HOURS}h gần nhất)")
    print(f"Nguồn: {len(sources)} chuyên mục, {total_feeds} feed")
    print("-" * 72)

    out_categories = {}
    stats = {}
    for cat in CATEGORY_ORDER:
        feeds = sources.get(cat, [])
        collected = []
        for paper, url in feeds:
            key = f"{paper} | {cat}"
            try:
                items = fetch_feed(url)
                fresh = [it for it in items if it["published"] and it["published"] >= cutoff]
                stats[key] = {"feed": url, "fetched": len(items),
                              "in_window": len(fresh), "kept": 0, "status": "ok"}
                for it in fresh:
                    it["source"] = paper
                    collected.append(it)
            except Exception as e:
                stats[key] = {"feed": url, "fetched": 0, "in_window": 0,
                              "kept": 0, "status": f"FAIL: {type(e).__name__}: {e}"}
                print(f"  FAIL {paper} [{cat}]: {type(e).__name__}: {e}")
        # Mới nhất trước
        collected.sort(key=lambda it: it["published"], reverse=True)
        kept = []
        per_source = {}
        for it in collected:
            if len(kept) >= MAX_ITEMS_PER_CATEGORY:
                break
            if per_source.get(it["source"], 0) >= MAX_ITEMS_PER_SOURCE:
                continue
            if is_duplicate(it, kept):
                continue
            kept.append(it)
            per_source[it["source"]] = per_source.get(it["source"], 0) + 1
        for it in kept:
            stats[f"{it['source']} | {cat}"]["kept"] += 1
        pub_day = now.date()
        out_categories[cat] = [{
            "title": it["title"],
            "summary": it["summary"],
            "url": it["link"],
            "source": it["source"],
            "published_at": it["published"].astimezone(VN_TZ).isoformat(timespec="seconds"),
            "published_display": (
                it["published"].astimezone(VN_TZ).strftime("%H:%M")
                if it["published"].astimezone(VN_TZ).date() == pub_day
                else it["published"].astimezone(VN_TZ).strftime("%d/%m %H:%M")
            ),
        } for it in kept]
        print(f"[{cat}] {len(kept)} tin (từ {len(feeds)} feed)")

    # Mục ghim (pinned.json): từ 17/12/2026 user chốt đưa bài ghim xuống
    # CUỐI trang — gom vào chuyên mục riêng "Bài phân tích nổi bật" ở cuối
    # (trang chủ hiển thị tin cập nhật trước, bài ghim sau). Không tính vào
    # giới hạn 12 tin/chuyên mục của RSS, loại trùng theo URL với tin RSS.
    # Cập nhật tự động KHÔNG BAO GIỜ xóa bài ghim — chỉ 2 quy tắc sau mới gỡ:
    # tối đa 4 bài mới nhất (thêm bài thứ 5 thì gỡ bài cũ nhất kể cả khi chưa
    # đủ 4 ngày), và bài ghim quá 4 ngày kể từ ngày ghim (pinned_on) tự gỡ.
    pinned = read_pinned()
    today_d = now.date()
    fresh = [p for p in pinned if (today_d - p["_pin_date"]).days <= 4]
    fresh.sort(key=lambda p: p["_pin_date"], reverse=True)
    fresh = fresh[:4]
    if len(fresh) != len(pinned):
        kept_urls = {p["url"] for p in fresh}
        remaining = [p for p in pinned if p["url"] in kept_urls]
        with open(PINNED_JSON, "w", encoding="utf-8") as f:
            json.dump([{k: v for k, v in p.items() if not k.startswith("_")}
                       for p in remaining], f, ensure_ascii=False, indent=2)
        print(f"[GHIM] đã gỡ {len(pinned) - len(fresh)} mục hết hạn/vượt giới hạn khỏi pinned.json")
    rss_urls = {it["url"] for items in out_categories.values() for it in items}
    pin_items = []
    for pin in fresh:
        pin.pop("category", None)
        pin.pop("_pin_date", None)
        pin.pop("pinned_on", None)
        if pin["url"] in rss_urls:
            print(f"[GHIM] bỏ qua (trùng URL): {pin['title'][:60]}")
            continue
        pin_items.append(pin)
        print(f"[GHIM] Bài phân tích nổi bật: {pin['title'][:60]}")
    if pin_items:
        out_categories["Bài phân tích nổi bật"] = pin_items

    total = sum(len(v) for v in out_categories.values())
    data = {
        "date": today,
        "updated_at": now.isoformat(timespec="seconds"),
        "total": total,
        "categories": out_categories,
        "stats": stats,
    }
    with open(NEWS_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("-" * 72)
    print(f"Tổng: {total} tin -> {NEWS_JSON}")
    fails = [k for k, v in stats.items() if v["status"] != "ok"]
    if fails:
        print(f"Feed lỗi ({len(fails)}):")
        for k in fails:
            print(f"  - {k}: {stats[k]['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
