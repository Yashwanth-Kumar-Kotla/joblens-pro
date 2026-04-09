"""
🏢 LEVER SCRAPER — FIXED VERSION
==================================
BUG FIX: Netflix and other companies were timing out at 10 seconds.
Changes:
  - Timeout increased from 10s to 20s
  - Added 0.5s delay between companies (rate limiting)
  - Added retry logic: if first attempt times out, retry once
  - Catches timeout specifically so one slow company doesn't kill all results
"""

import requests
from datetime import datetime
import time


LEVER_COMPANIES = [
    # 🟢 MAJOR TECH (sponsor visas)
    {"slug": "netflix", "name": "Netflix", "sponsors_visa": True},
    {"slug": "shopify", "name": "Shopify", "sponsors_visa": True},
    {"slug": "atlassian", "name": "Atlassian", "sponsors_visa": True},
    {"slug": "twitch", "name": "Twitch", "sponsors_visa": True},
    {"slug": "github", "name": "GitHub", "sponsors_visa": True},

    # 🟢 FINTECH (many sponsor visas)
    {"slug": "affirm", "name": "Affirm", "sponsors_visa": True},
    {"slug": "chime", "name": "Chime", "sponsors_visa": True},
    {"slug": "robinhood", "name": "Robinhood", "sponsors_visa": True},
    {"slug": "sofi", "name": "SoFi", "sponsors_visa": True},
    {"slug": "marqeta", "name": "Marqeta", "sponsors_visa": True},

    # 🟢 SaaS / CLOUD
    {"slug": "postman", "name": "Postman", "sponsors_visa": True},
    {"slug": "miro", "name": "Miro", "sponsors_visa": True},
    {"slug": "databricks", "name": "Databricks", "sponsors_visa": True},
    {"slug": "grafana-labs", "name": "Grafana Labs", "sponsors_visa": True},

    # 🔵 GROWTH-STAGE
    {"slug": "close.io", "name": "Close", "sponsors_visa": False},
    {"slug": "webflow", "name": "Webflow", "sponsors_visa": True},
    {"slug": "faire", "name": "Faire", "sponsors_visa": True},
    {"slug": "whatnot", "name": "Whatnot", "sponsors_visa": True},
    {"slug": "samsara", "name": "Samsara", "sponsors_visa": True},
    {"slug": "confluent", "name": "Confluent", "sponsors_visa": True},
]


def keyword_matches(keyword_lower, text):
    """
    Smart keyword matching — checks if ALL words in the keyword
    appear in the text, regardless of order or spacing.
    
    "data engineer" matches:
      ✅ "Data Engineer"           (exact)
      ✅ "Data Engineering Lead"   (word stem)
      ✅ "Senior Data Platform Engineer"  (words separated)
      ✅ "Engineer, Data Infrastructure"  (reversed order)
      
    "data engineer" does NOT match:
      ❌ "Software Engineer"       (missing "data")
      ❌ "Data Analyst"            (missing "engineer")
    """
    words = keyword_lower.split()
    text_lower = text.lower()
    return all(word in text_lower for word in words)


def search_lever_jobs(keyword):
    """Search all Lever companies with retry and rate limiting."""
    all_jobs = []
    keyword_lower = keyword.lower()

    for company in LEVER_COMPANIES:
        try:
            jobs = fetch_lever_postings(
                company["slug"],
                company["name"],
                keyword_lower,
                company.get("sponsors_visa", False),
            )
            all_jobs.extend(jobs)
        except Exception as e:
            print(f"    ⚠️  Lever/{company['name']}: {e}")
        
        # Small delay between companies to avoid rate limiting
        time.sleep(0.3)

    return all_jobs


def fetch_lever_postings(company_slug, company_name, keyword_lower, sponsors_visa):
    """
    Fetch jobs from ONE company's Lever page.
    
    FIX: Increased timeout to 20s + retry once on timeout.
    FIX: Uses word-level matching instead of exact phrase.
    """
    url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
    
    # Try up to 2 times (original + 1 retry)
    for attempt in range(2):
        try:
            response = requests.get(url, timeout=20)
            break  # Success, exit retry loop
        except requests.exceptions.Timeout:
            if attempt == 0:
                print(f"      ⏳ Lever/{company_name}: timeout, retrying...")
                time.sleep(1)
                continue
            else:
                print(f"      ⚠️  Lever/{company_name}: timed out after retry")
                return []
        except requests.exceptions.ConnectionError:
            print(f"      ⚠️  Lever/{company_name}: connection error")
            return []
    
    if response.status_code != 200:
        return []

    postings = response.json()

    if not isinstance(postings, list):
        return []

    matching_jobs = []

    for posting in postings:
        title = posting.get("text", "")
        description = posting.get("descriptionPlain", "")
        searchable = f"{title} {description}"

        if keyword_matches(keyword_lower, searchable):
            created_at_ms = posting.get("createdAt", 0)

            location = extract_lever_location(posting)
            if sponsors_visa:
                location += " | 🟢 Visa Sponsor"

            matching_jobs.append({
                "title": title,
                "company": company_name,
                "date_posted": parse_lever_timestamp(created_at_ms),
                "source": "Lever",
                "url": posting.get("hostedUrl", "#"),
                "location": location,
            })

    return matching_jobs


def parse_lever_timestamp(timestamp_ms):
    if not timestamp_ms:
        return ""
    try:
        timestamp_seconds = timestamp_ms / 1000
        date = datetime.fromtimestamp(timestamp_seconds)
        return date.strftime("%Y-%m-%d")
    except (ValueError, OSError):
        return ""


def extract_lever_location(posting):
    categories = posting.get("categories", {})
    if isinstance(categories, dict):
        return categories.get("location", "Not specified")
    return "Not specified"
