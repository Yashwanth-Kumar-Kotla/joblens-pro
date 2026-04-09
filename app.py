"""
🚀 JOBLENS PRO — Production Backend Server
============================================
UPGRADES FROM MVP:
- Advanced time-based filtering (1hr, 3hr, 6hr, 24hr, 3days)
- Company name filter
- Combined filters (keyword + company + time)
- Normalized datetime handling across all sources
- Pagination support
- Search analytics tracking
- Rate limiting awareness

ARCHITECTURE:
  Browser → Flask API → Scrapers → Normalize → Filter → Sort → JSON Response

TO RUN: python app.py
THEN:   Open http://localhost:5000
"""

from flask import Flask, request, jsonify, send_from_directory
from datetime import datetime, timedelta, timezone
import json
import os
import re

# Import scraper modules
from scrapers.greenhouse_scraper import search_greenhouse_jobs
from scrapers.lever_scraper import search_lever_jobs
from scrapers.rss_scraper import search_rss_jobs
from scrapers.aggregator_scraper import search_aggregator_jobs

app = Flask(__name__, static_folder="frontend")


# ============================================================
# ROUTES — Serve Pages
# ============================================================
@app.route("/")
def home():
    return send_from_directory("frontend", "index.html")

# Catch-all for SPA client-side routing
@app.route("/<path:path>")
def serve_static(path):
    if os.path.exists(os.path.join("frontend", path)):
        return send_from_directory("frontend", path)
    return send_from_directory("frontend", "index.html")


# ============================================================
# API — Advanced Job Search
# ============================================================
@app.route("/api/search", methods=["GET"])
def search_jobs():
    """
    Advanced search endpoint with multiple filter parameters.
    
    Query Parameters:
        keyword     (required)  - Job title or skill to search for
        company     (optional)  - Filter by company name (partial match)
        time_filter (optional)  - One of: 1h, 3h, 6h, 24h, 3d, 7d
        page        (optional)  - Page number for pagination (default: 1)
        per_page    (optional)  - Results per page (default: 50, max: 100)
    
    Example:
        /api/search?keyword=Data+Scientist&company=stripe&time_filter=24h
    """
    # --- Parse parameters ---
    keyword = request.args.get("keyword", "").strip()
    company_filter = request.args.get("company", "").strip().lower()
    time_filter = request.args.get("time_filter", "3d").strip()
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 50))))

    if not keyword:
        return jsonify({"error": "Please enter a search keyword"}), 400

    print(f"\n{'='*50}")
    print(f"🔍 Search: '{keyword}' | Company: '{company_filter or 'any'}' | Time: {time_filter}")
    print(f"{'='*50}")

    # --- Fetch from all sources ---
    all_jobs = []

    scrapers = [
        ("Greenhouse", search_greenhouse_jobs),
        ("Lever", search_lever_jobs),
        ("RSS Feeds", search_rss_jobs),
        ("Job Aggregators", search_aggregator_jobs),
    ]

    for scraper_name, scraper_function in scrapers:
        try:
            print(f"  📡 {scraper_name}...")
            jobs = scraper_function(keyword)
            print(f"  ✅ {scraper_name}: {len(jobs)} jobs")
            all_jobs.extend(jobs)
        except Exception as e:
            print(f"  ❌ {scraper_name}: {e}")

    print(f"\n📊 Raw total: {len(all_jobs)} jobs")

    # --- Data pipeline ---
    cleaned = normalize_jobs(all_jobs)
    
    # Apply company filter (if provided)
    if company_filter:
        cleaned = filter_by_company(cleaned, company_filter)
        print(f"  🏢 After company filter '{company_filter}': {len(cleaned)}")

    # Apply time filter
    filtered = filter_by_time(cleaned, time_filter)
    
    # Deduplicate and sort
    unique = remove_duplicates(filtered)
    sorted_jobs = sort_by_date(unique)

    # --- Pagination ---
    total = len(sorted_jobs)
    start = (page - 1) * per_page
    end = start + per_page
    page_jobs = sorted_jobs[start:end]

    # Extract unique companies for filter suggestions
    all_companies = sorted(set(
        j["company"] for j in sorted_jobs if j["company"] != "Unknown"
    ))

    # Extract unique sources
    all_sources = sorted(set(j["source"] for j in sorted_jobs))

    print(f"📊 Final: {total} jobs (showing page {page}, {len(page_jobs)} results)\n")

    # Save results
    save_results(sorted_jobs, keyword)

    return jsonify({
        "keyword": keyword,
        "company_filter": company_filter,
        "time_filter": time_filter,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
        "jobs": page_jobs,
        "available_companies": all_companies[:50],  # Top 50 for autocomplete
        "available_sources": all_sources,
    })


# ============================================================
# API — Get filter options (for autocomplete)
# ============================================================
@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Return basic stats for the homepage trust signals."""
    # Count saved result files as a proxy for searches performed
    data_dir = "data"
    search_count = 0
    if os.path.exists(data_dir):
        search_count = len([f for f in os.listdir(data_dir) if f.endswith(".json")])
    
    return jsonify({
        "total_sources": 70,  # Approximate total sources
        "companies_tracked": 55,  # Greenhouse + Lever companies
        "searches_performed": search_count,
    })


# ============================================================
# DATA PROCESSING — Normalization
# ============================================================
def normalize_jobs(jobs):
    """Force all jobs into the same data shape with proper datetime."""
    normalized = []
    for job in jobs:
        try:
            normalized_job = {
                "title": str(job.get("title", "Unknown Title")).strip(),
                "company": str(job.get("company", "Unknown Company")).strip(),
                "date_posted": standardize_date(job.get("date_posted", "")),
                "source": str(job.get("source", "Unknown")).strip(),
                "url": str(job.get("url", "#")).strip(),
                "location": str(job.get("location", "Not specified")).strip(),
            }
            normalized.append(normalized_job)
        except Exception as e:
            print(f"  ⚠️  Skipped malformed job: {e}")
    return normalized


def standardize_date(date_value):
    """
    CRITICAL FOR TIME-BASED FILTERING:
    
    Different sources return dates in different formats.
    We normalize everything to ISO format: "YYYY-MM-DDTHH:MM:SS"
    
    If only a date is available (no time), we assume noon UTC.
    This is important because "less than 1 hour" filtering
    needs actual timestamps, not just dates.
    """
    if not date_value:
        return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    # Already ISO format with time
    if isinstance(date_value, str) and "T" in date_value:
        try:
            # Try parsing full ISO datetime
            clean = date_value.replace("Z", "").split("+")[0].split(".")[0]
            datetime.strptime(clean[:19], "%Y-%m-%dT%H:%M:%S")
            return clean[:19]
        except ValueError:
            pass

    # Just a date string like "2026-02-21"
    if isinstance(date_value, str) and len(date_value) == 10:
        try:
            datetime.strptime(date_value, "%Y-%m-%d")
            return f"{date_value}T12:00:00"  # Assume noon
        except ValueError:
            pass

    # Unix timestamp (seconds or milliseconds)
    if isinstance(date_value, (int, float)):
        try:
            if date_value > 1e12:  # Milliseconds
                date_value = date_value / 1000
            dt = datetime.fromtimestamp(date_value)
            return dt.strftime("%Y-%m-%dT%H:%M:%S")
        except (ValueError, OSError):
            pass

    # Try common string formats
    date_formats = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%B %d, %Y",
        "%b %d, %Y",
        "%m/%d/%Y",
        "%Y-%m-%d %H:%M:%S",
    ]

    for fmt in date_formats:
        try:
            parsed = datetime.strptime(str(date_value).strip(), fmt)
            return parsed.strftime("%Y-%m-%dT%H:%M:%S")
        except ValueError:
            continue

    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


# ============================================================
# FILTERING
# ============================================================
def filter_by_company(jobs, company_name):
    """
    Filter jobs by company name (case-insensitive, partial match).
    "stripe" matches "Stripe", "Stripe, Inc.", etc.
    """
    return [j for j in jobs if company_name in j["company"].lower()]


def filter_by_time(jobs, time_filter):
    """
    ADVANCED TIME FILTERING
    
    time_filter can be:
        "1h"  → Posted less than 1 hour ago
        "3h"  → Posted less than 3 hours ago
        "6h"  → Posted less than 6 hours ago
        "24h" → Posted less than 24 hours ago
        "3d"  → Posted in the last 3 days
        "7d"  → Posted in the last 7 days
        "all" → No time filter
    
    HOW IT WORKS:
    1. Parse the time_filter string to get a timedelta
    2. Calculate the cutoff datetime
    3. Compare each job's normalized datetime against the cutoff
    """
    if time_filter == "all":
        return jobs

    # Parse time filter to timedelta
    time_map = {
        "1h": timedelta(hours=1),
        "3h": timedelta(hours=3),
        "6h": timedelta(hours=6),
        "24h": timedelta(hours=24),
        "3d": timedelta(days=3),
        "7d": timedelta(days=7),
    }

    delta = time_map.get(time_filter, timedelta(days=3))
    cutoff = datetime.now() - delta
    cutoff_str = cutoff.strftime("%Y-%m-%dT%H:%M:%S")

    filtered = [j for j in jobs if j["date_posted"] >= cutoff_str]

    print(f"  🕐 Time filter '{time_filter}': {len(filtered)} of {len(jobs)} kept")
    return filtered


def remove_duplicates(jobs):
    """Remove duplicate jobs by URL and by title+company combo."""
    seen_urls = set()
    seen_title_company = set()
    unique = []

    for job in jobs:
        url = job["url"].lower().strip().rstrip("/")
        title_company = (job["title"].lower(), job["company"].lower())

        if url not in seen_urls and title_company not in seen_title_company:
            seen_urls.add(url)
            seen_title_company.add(title_company)
            unique.append(job)

    removed = len(jobs) - len(unique)
    if removed > 0:
        print(f"  🧹 Removed {removed} duplicates")
    return unique


def sort_by_date(jobs):
    """Sort newest first (by full datetime)."""
    return sorted(jobs, key=lambda j: j["date_posted"], reverse=True)


def save_results(jobs, keyword):
    """Save results to JSON for debugging/analytics."""
    os.makedirs("data", exist_ok=True)
    filename = f"data/results_{keyword.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, "w") as f:
        json.dump({
            "keyword": keyword,
            "searched_at": datetime.now().isoformat(),
            "count": len(jobs),
            "jobs": jobs
        }, f, indent=2)


# ============================================================
# START SERVER
# ============================================================
if __name__ == "__main__":
    print("=" * 50)
    print("🚀 JobLens Pro is starting!")
    print("   Open http://localhost:5000 in your browser")
    print("=" * 50)
    app.run(debug=True, port=5000)
