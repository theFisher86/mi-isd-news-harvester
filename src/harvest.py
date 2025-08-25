import re
from urllib.parse import urljoin
import requests, feedparser, trafilatura
from bs4 import BeautifulSoup
from .utils import safe_dtparse

COMMON_FEED_SUFFIXES = ["/feed", "/rss", "/atom.xml", "/index.xml", "/blog/feed", "/news/feed"]

def discover_feeds(base_url, html=None):
    feeds = set()
    try:
        if html is None:
            html = requests.get(base_url, timeout=20).text
        soup = BeautifulSoup(html, "html.parser")
        for link in soup.find_all("link", rel=lambda v: v and "alternate" in v):
            t = (link.get("type") or "").lower()
            if "rss" in t or "atom" in t or "json" in t:
                href = link.get("href")
                if href:
                    feeds.add(urljoin(base_url, href))
    except Exception:
        pass
    for suf in COMMON_FEED_SUFFIXES:
        try:
            u = urljoin(base_url, suf)
            r = requests.get(u, timeout=15)
            if r.ok and ("xml" in r.headers.get("content-type","") or r.text.strip().startswith("<?xml")):
                feeds.add(u)
        except Exception:
            pass
    return list(feeds)

def parse_feed(feed_url, source):
    fp = feedparser.parse(feed_url)
    items = []
    for e in fp.entries[:50]:
        url = e.get("link") or feed_url
        title = e.get("title") or url
        published = e.get("published") or e.get("updated") or ""
        published_dt = safe_dtparse(published)
        summary = BeautifulSoup(e.get("summary",""), "html.parser").get_text(" ", strip=True)
        items.append({
            "source_id": source.get("id"),
            "source_name": source.get("name"),
            "title": title.strip(),
            "url": url,
            "summary": summary,
            "published": published_dt.isoformat() if published_dt else "",
            "published_dt": published_dt,
        })
    return items

def extract_links_from_page(page_url, html):
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for a in soup.find_all("a", href=True):
        href = urljoin(page_url, a["href"])
        text = a.get_text(" ", strip=True)
        if re.search(r"/(20[2-9][0-9])/", href) or re.search(r"news|blog|rfp|bid|grant", href, re.I):
            links.append((href, text))
    seen, out = set(), []
    for href, text in links:
        if href not in seen:
            seen.add(href); out.append((href, text))
    return out[:50]

def extract_single(url):
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return None, None
    text = trafilatura.extract(downloaded, include_formatting=False, include_links=False)
    md = trafilatura.extract_metadata(downloaded)
    title = md.title if md else None
    return title, text

def harvest_endpoint(url, source):
    feeds = discover_feeds(url)
    all_items = []
    for f in feeds:
        try:
            all_items.extend(parse_feed(f, source))
        except Exception:
            pass
    if all_items:
        return all_items
    try:
        html = requests.get(url, timeout=25).text
    except Exception:
        return []
    items = []
    for href, link_text in extract_links_from_page(url, html):
        title, text = extract_single(href)
        if not title and link_text:
            title = link_text
        if title or text:
            items.append({
                "source_id": source.get("id"),
                "source_name": source.get("name"),
                "title": (title or "").strip() or href,
                "url": href,
                "summary": (text or "")[:600],
                "published": "",
                "published_dt": None,
            })
    return items

def harvest_source(source, keywords, max_items=50):
    all_items = []
    endpoints = []
    for k in ("news_pages", "rfp_pages"):
        for u in source.get(k, []) or []:
            endpoints.append(u)
    if not endpoints and source.get("site"):
        endpoints.append(source["site"])
    for u in endpoints:
        items = harvest_endpoint(u, source)
        all_items.extend(items)
    return all_items[:max_items]
