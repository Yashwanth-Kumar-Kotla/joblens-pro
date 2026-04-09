"""
📡 RSS FEED SCRAPER — EXPANDED (15+ Feeds)
============================================
RSS feeds are the most ethical, reliable source of job data.
These are all publicly available feeds — no Terms of Service issues.

HOW TO ADD MORE:
- Look for the orange RSS icon on job sites
- Google: "jobboard rss feed"
- Try adding /rss or /feed or /jobs.rss to a URL
"""

import feedparser
from datetime import datetime
import time


# ============================================================
# 📡 RSS FEEDS — 15+ verified feeds
# ============================================================
RSS_FEEDS = [
    # -------------------------------------------------------
    # WeWorkRemotely — Largest remote job board, great RSS support
    # All feeds verified from: weworkremotely.com/remote-job-rss-feed
    # -------------------------------------------------------
    {
        "url": "https://weworkremotely.com/remote-jobs.rss",
        "name": "WeWorkRemotely (All Jobs)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-programming-jobs.rss",
        "name": "WeWorkRemotely (All Programming)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss",
        "name": "WeWorkRemotely (Full Stack)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss",
        "name": "WeWorkRemotely (Backend)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-front-end-programming-jobs.rss",
        "name": "WeWorkRemotely (Frontend)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
        "name": "WeWorkRemotely (DevOps)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-design-jobs.rss",
        "name": "WeWorkRemotely (Design)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-product-jobs.rss",
        "name": "WeWorkRemotely (Product)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-sales-and-marketing-jobs.rss",
        "name": "WeWorkRemotely (Sales & Marketing)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-management-and-finance-jobs.rss",
        "name": "WeWorkRemotely (Management & Finance)",
    },
    {
        "url": "https://weworkremotely.com/categories/remote-customer-support-jobs.rss",
        "name": "WeWorkRemotely (Customer Support)",
    },
    {
        "url": "https://weworkremotely.com/categories/all-other-remote-jobs.rss",
        "name": "WeWorkRemotely (Other)",
    },

    # -------------------------------------------------------
    # Other Job RSS Feeds
    # -------------------------------------------------------
    {
        "url": "https://www.python.org/jobs/feed/rss/",
        "name": "Python.org Jobs",
    },
    {
        "url": "https://djangogigs.com/feeds/gigs/",
        "name": "Django Gigs",
    },
    {
        "url": "https://jobs.drupal.org/all-jobs/feed",
        "name": "Drupal Jobs",
    },

    # -------------------------------------------------------
    # ADD YOUR OWN BELOW!
    # Format: {"url": "https://...", "name": "Feed Name"}
    # -------------------------------------------------------
]


def search_rss_jobs(keyword):
    """
    Search all configured RSS feeds for jobs matching the keyword.
    """
    all_jobs = []
    keyword_lower = keyword.lower()

    for feed_config in RSS_FEEDS:
        try:
            jobs = fetch_rss_feed(feed_config["url"], feed_config["name"], keyword_lower)
            all_jobs.extend(jobs)
        except Exception as e:
            print(f"    ⚠️  RSS/{feed_config['name']}: {e}")

    return all_jobs


def keyword_matches(keyword_lower, text):
    """
    Smart keyword matching — ALL words must appear, any order.
    "data engineer" matches "Senior Data Platform Engineer"
    """
    words = keyword_lower.split()
    text_lower = text.lower()
    return all(word in text_lower for word in words)


def fetch_rss_feed(feed_url, feed_name, keyword_lower):
    """
    Fetch and parse ONE RSS feed, filtering for matching jobs.
    """
    feed = feedparser.parse(feed_url)

    matching_jobs = []

    for entry in feed.entries:
        title = entry.get("title", "")
        summary = entry.get("summary", "")
        searchable = f"{title} {summary}"

        if keyword_matches(keyword_lower, searchable):
            matching_jobs.append({
                "title": title,
                "company": extract_company_from_rss(entry, feed_name),
                "date_posted": parse_rss_date(entry),
                "source": f"RSS: {feed_name}",
                "url": entry.get("link", "#"),
                "location": extract_location_from_rss(entry),
            })

    return matching_jobs


def parse_rss_date(entry):
    time_struct = entry.get("published_parsed")

    if time_struct:
        try:
            dt = datetime.fromtimestamp(time.mktime(time_struct))
            return dt.strftime("%Y-%m-%d")
        except (ValueError, OverflowError):
            pass

    published = entry.get("published", "")
    if published:
        try:
            return published[:10]
        except Exception:
            pass

    return ""


def extract_company_from_rss(entry, feed_name):
    title = entry.get("title", "")

    if ": " in title:
        return title.split(": ")[0].strip()

    if " at " in title.lower():
        parts = title.lower().split(" at ")
        if len(parts) >= 2:
            return title[title.lower().rindex(" at ") + 4:].strip()

    return feed_name


def extract_location_from_rss(entry):
    for field in ["geo", "location", "region"]:
        if hasattr(entry, field):
            return getattr(entry, field, "Not specified")

    tags = entry.get("tags", [])
    for tag in tags:
        term = tag.get("term", "").lower()
        if any(loc in term for loc in ["remote", "usa", "europe", "worldwide"]):
            return tag.get("term", "Not specified")

    return "Not specified"
