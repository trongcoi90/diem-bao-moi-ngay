#!/usr/bin/env python3
"""Cap nhat sitemap.xml + muc 'Bai phan tich noi bat' tren trang chu Diem Bao.

Chay sau khi co trang bai moi trong bai/:
- Sinh lai sitemap.xml: trang chu (lastmod hom nay) + moi bai/*.html (lastmod = ngay sua file).
- Viet lai danh sach link trong <section id="bai-phan-tich"> cua index.html (bai moi nhat truoc).
- Dam bao moi trang bai co the canonical (them neu thieu).
In ra danh sach file da thay doi de commit len GitHub.
"""
import os
import re
import json
import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
BAI_DIR = os.path.join(BASE, "bai")
TODAY = datetime.date.today().isoformat()
DATES_PATH = os.path.join(BASE, "bai-dates.json")
dates = {}
if os.path.exists(DATES_PATH):
    with open(DATES_PATH, encoding="utf-8") as f:
        dates = json.load(f)


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


arts = []
changed = []
for name in sorted(os.listdir(BAI_DIR)):
    if not name.endswith(".html"):
        continue
    path = os.path.join(BAI_DIR, name)
    html = read(path)
    m = re.search(r"<title>([^<]*)</title>", html)
    title = m.group(1).replace(" | Điểm Báo Mỗi Ngày", "").strip() if m else name[:-5]
    slug = name[:-5]
    lastmod = dates.get(slug, TODAY)
    dates[slug] = lastmod
    arts.append((slug, title, lastmod))
    # URL sach: Cloudflare Pages tra 308 tu /bai/<slug>.html sang /bai/<slug>
    # (200), nen canonical/og:url phai dung URL sach, khong dung .html.
    new_html = re.sub(r"(diembaomoingay\.pages\.dev/bai/[a-z0-9-]+)\.html", r"\1", html)
    if 'rel="canonical"' not in new_html and "</title>" in new_html:
        canon = f'<link rel="canonical" href="https://diembaomoingay.pages.dev/bai/{slug}">'
        new_html = new_html.replace("</title>", "</title>\n" + canon, 1)
    if new_html != html:
        write(path, new_html)
        changed.append(f"bai/{name}")

arts.sort(key=lambda x: x[2], reverse=True)
with open(DATES_PATH, "w", encoding="utf-8") as f:
    json.dump(dates, f, ensure_ascii=False, indent=1, sort_keys=True)

lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
lines.append(
    f"  <url>\n    <loc>https://diembaomoingay.pages.dev/</loc>\n    <lastmod>{TODAY}</lastmod>\n"
    f"    <changefreq>daily</changefreq>\n    <priority>1.0</priority>\n  </url>"
)
for slug, _title, lastmod in arts:
    lines.append(
        f"  <url>\n    <loc>https://diembaomoingay.pages.dev/bai/{slug}</loc>\n    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n  </url>"
)
lines.append("</urlset>")
new_sitemap = "\n".join(lines) + "\n"
sitemap_path = os.path.join(BASE, "sitemap.xml")
if not os.path.exists(sitemap_path) or read(sitemap_path) != new_sitemap:
    write(sitemap_path, new_sitemap)
    changed.append("sitemap.xml")

index_path = os.path.join(BASE, "index.html")
index_html = read(index_path)

# Bai dang ghim (hien dang the o chuyen muc cuoi trang qua news.json) —
# danh sach tinh o cuoi trang chi liet ke cac bai con lai de khong trung.
pinned_slugs = set()
pinned_path = os.path.join(BASE, "pinned.json")
if os.path.exists(pinned_path):
    try:
        with open(pinned_path, encoding="utf-8") as f:
            for it in json.load(f):
                m = re.search(r"/bai/([a-z0-9-]+)", it.get("url", ""))
                if m:
                    pinned_slugs.add(m.group(1))
    except (OSError, ValueError):
        pass
archive = [(s, t) for s, t, _ in arts if s not in pinned_slugs]

if archive:
    items = "\n".join(f'      <li><a href="bai/{slug}">{title}</a></li>' for slug, title in archive)
    section = (
        '  <section id="bai-phan-tich" style="max-width:860px;margin:28px auto 8px;padding:0 16px;">\n'
        '    <h2 style="font-size:20px;margin:0 0 10px;">Bài phân tích khác</h2>\n'
        '    <ul style="margin:0;padding-left:20px;line-height:1.9;">\n'
        f"{items}\n"
        "    </ul>\n"
        "  </section>\n"
    )
else:
    section = ""

if 'id="bai-phan-tich"' in index_html:
    new_index = re.sub(
        r'  <section id="bai-phan-tich".*?</section>\n', section, index_html, count=1, flags=re.S
    )
elif section:
    new_index = index_html.replace("</body>", section + "</body>", 1)
else:
    new_index = index_html
if new_index != index_html:
    write(index_path, new_index)
    changed.append("index.html")

print("articles:", len(arts))
print("changed:", ", ".join(changed) if changed else "(khong co thay doi)")
