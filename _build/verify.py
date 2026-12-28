#!/usr/bin/env python3
"""Checks the built site. Run after build: python3 -I _build/verify.py"""
import json
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOWNS = ["Cody", "Powell", "Lovell", "Riverton", "Lander", "Worland", "Ten Sleep", "Thermopolis", "Greybull", "Basin", "Wapiti"]
problems = []


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.in_footer = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "footer"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "footer") and self.skip:
            self.skip -= 1

    def handle_data(self, d):
        if not self.skip:
            self.parts.append(d)


def pages():
    for dp, _, fs in os.walk(ROOT):
        if "/.git" in dp or "/_build" in dp or "/assets" in dp:
            continue
        for f in fs:
            if f.endswith(".html"):
                yield os.path.join(dp, f)


def body_text(src):
    p = Text()
    p.feed(src)
    return " ".join(" ".join(p.parts).split())


town_texts = {}
for path in pages():
    rel = os.path.relpath(path, ROOT)
    src = open(path).read()
    title = re.search(r"<title>(.*?)</title>", src).group(1)
    desc = re.search(r'<meta name="description" content="(.*?)">', src).group(1)
    if len(desc) > 160:
        problems.append(f"{rel}: description {len(desc)} chars")
    if len(title) > 75:
        problems.append(f"{rel}: title {len(title)} chars")
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', src, re.S):
        try:
            json.loads(m.group(1))
        except ValueError as e:
            problems.append(f"{rel}: bad JSON-LD {e}")
    if re.search(r"facebook", body_text(src), re.I):
        problems.append(f"{rel}: mentions Facebook in page copy")
    text = body_text(src)
    is_town = rel.startswith("asphalt-paving-")
    # job details and the one place sentence (marked data-job) may name the town the job is in; nothing else in the main content may
    text = body_text(re.sub(r"<(figcaption|p)[^>]* data-(?:job|place)>.*?</\1>|<title>.*?</title>", " ", src, flags=re.S))
    if not is_town and not rel.startswith("faq"):
        for t in TOWNS:
            # Talon approved "Cody, WY" in the home and service page titles, and one home page sentence (data-place), on Dec 28
            if t in text or t in title.replace("in Cody, WY |", "|"):
                problems.append(f"{rel}: town name {t} in main content")
    if is_town:
        town_texts[rel] = text

# Town pages must share under 25% of their 5-word phrases.
def grams(t):
    w = re.findall(r"[a-z0-9']+", t.lower())
    return {tuple(w[i:i + 5]) for i in range(len(w) - 4)}

# Compare only the unique part: drop shared nav, service cards and form text.
shared = None
gs = {k: grams(v) for k, v in town_texts.items()}
common = set.intersection(*gs.values()) if gs else set()
keys = sorted(gs)
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        a, b = gs[keys[i]] - common, gs[keys[j]] - common
        if a and b:
            ov = len(a & b) / min(len(a), len(b))
            if ov >= 0.25:
                problems.append(f"town overlap {keys[i]} vs {keys[j]}: {ov:.0%}")

# Every internal link opens a page that exists, #jumps included, and nothing points to a hidden town page.
srcs = {p: open(p).read() for p in pages()}
for path, src in srcs.items():
    rel = os.path.relpath(path, ROOT)
    for h in set(re.findall(r'href="(/[^"/][^"]*|/|#[^"]+|/#[^"]*)"', src)):
        page, _, frag = h.partition("#")
        page = page.split("?")[0]
        if page.startswith("/assets") or re.search(r"\.(svg|png|xml|txt)$", page):
            continue
        target = path if not page else os.path.join(ROOT, page.strip("/"), "index.html")
        if target not in srcs:
            problems.append(f"{rel}: broken link {h}")
        elif frag and f'id="{frag}"' not in srcs[target]:
            problems.append(f"{rel}: link {h} has nowhere to land")
if not town_texts:
    for path in list(srcs) + [os.path.join(ROOT, n) for n in ("sitemap.xml", "llms.txt")]:
        if "/asphalt-paving-" in open(path).read():
            problems.append(f"{os.path.relpath(path, ROOT)}: still points to a hidden town page")

# Newest version always loads: pages are rechecked on every visit, and every file they use has a ?v= fingerprint.
with open(os.path.join(ROOT, ".htaccess")) as f:
    if 'Header set Cache-Control "no-cache"' not in f.read():
        problems.append(".htaccess: pages are not set to be rechecked on every visit")
REF = re.compile(r"(?<![\w.-])/(?:assets/[\w/.-]+|favicon[\w-]*|apple-touch-icon)\.(?:css|js|webp|jpg|png|svg|woff2)(\?v=[0-9a-f]{10})?")
for path in list(pages()) + [os.path.join(ROOT, "assets", n) for n in ("site.css", "site.js")]:
    with open(path) as f:
        for m in REF.finditer(f.read()):
            if not m.group(1):
                problems.append(f"{os.path.relpath(path, ROOT)}: {m.group(0)} has no ?v= fingerprint")
            if not os.path.exists(ROOT + m.group(0).split("?")[0]):
                problems.append(f"{os.path.relpath(path, ROOT)}: {m.group(0)} is missing")

# Hidden search information: every page describes the same business, every reference lands, every photo has its own words.
for path, src in srcs.items():
    rel = os.path.relpath(path, ROOT)
    if rel == "404.html":
        continue
    graph = [n for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, re.S) for n in json.loads(m).get("@graph", [])]
    ids = {n.get("@id") for n in graph}
    for want in ("GeneralContractor", "WebSite", "WebPage"):
        if want not in [n["@type"] for n in graph]:
            problems.append(f"{rel}: no {want} in the hidden data")
    for n in graph:
        for key in ("provider", "about", "isPartOf", "publisher", "breadcrumb"):
            ref = n.get(key, {}).get("@id") if isinstance(n.get(key), dict) else None
            if ref and ref not in ids:
                problems.append(f"{rel}: {n['@type']}.{key} points to {ref}, which is not on the page")
    for n in graph:
        if n["@type"] == "FAQPage":
            shown = body_text(src)
            for q in n["mainEntity"]:
                answer = q["acceptedAnswer"]["text"]
                if "<" in answer:  # an answer with a table: compare its words, in order
                    answer = body_text(answer)
                if q["name"] not in shown or answer not in shown:
                    problems.append(f"{rel}: hidden FAQ differs from the page: {q['name']}")
    if "__MODIFIED__" in src or "__UPDATED__" in src:
        problems.append(f"{rel}: no change date")
    alts = re.findall(r'<img [^>]*src="/assets/img/([\w-]+?)-\d+\.jpg[^>]*? alt="([^"]*)"', src)
    if any(len(a) < 25 for _, a in alts):
        problems.append(f"{rel}: a photo has no proper description")

if problems:
    print("\n".join(problems))
    sys.exit(1)
print("verify: OK,", len(list(pages())), "pages")
