"""
🌐 JOB AGGREGATOR SCRAPER — FIXED VERSION
==========================================
BUGS FIXED:
1. Arbeitnow: 'int' object not subscriptable
   - created_at is a Unix TIMESTAMP (int), not a string
   - Old code did: created[:10] which crashes on an int
   - Fix: check type before slicing, handle int timestamps

2. Remotive: 0 results
   - The 'limit' param doesn't work in Remotive API
   - Fix: fetch by category as fallback, client-side keyword filter

3. Arbeitnow Visa: Same int bug as #1
   - Fix: Same safe date parsing
"""

import requests
import time
from datetime import datetime
import html as html_lib


def keyword_matches(keyword_lower, text):
    """
    Smart keyword matching — ALL words must appear, any order.
    "data engineer" matches "Senior Data Platform Engineer"
    """
    words = keyword_lower.split()
    text_lower = text.lower()
    return all(word in text_lower for word in words)


# ============================================================
# SOURCE 1: REMOTIVE (Remote Jobs — Free, No API Key)
# ============================================================
def search_remotive_jobs(keyword):
    """
    Remotive API: https://remotive.com/api/remote-jobs
    
    Strategy:
    1. Try direct search param first
    2. If that returns < 5 results, also fetch by popular categories
       and do client-side keyword matching
    """
    all_results = []
    
    try:
        url = "https://remotive.com/api/remote-jobs"
        
        # Attempt 1: Direct keyword search
        response = requests.get(url, params={"search": keyword}, timeout=20)
        
        if response.status_code == 200:
            data = response.json()
            for job in data.get("jobs", []):
                parsed = parse_remotive_job(job)
                if parsed:
                    all_results.append(parsed)
        
        # Attempt 2: If few results, also search popular categories
        if len(all_results) < 5:
            categories = ["software-dev", "data", "devops-sysadmin",
                          "product", "design", "qa"]
            keyword_lower = keyword.lower()
            
            for cat in categories:
                try:
                    resp = requests.get(url, params={"category": cat}, timeout=20)
                    if resp.status_code == 200:
                        for job in resp.json().get("jobs", []):
                            title = job.get("title", "")
                            desc = job.get("description", "")
                            company = job.get("company_name", "")
                            searchable = f"{title} {desc} {company}".lower()
                            
                            if keyword_matches(keyword_lower, searchable):
                                parsed = parse_remotive_job(job)
                                if parsed:
                                    all_results.append(parsed)
                    time.sleep(0.5)
                except Exception:
                    continue
        
        # Deduplicate within Remotive results
        seen = set()
        unique = []
        for job in all_results:
            if job["url"] not in seen:
                seen.add(job["url"])
                unique.append(job)
        return unique
        
    except Exception as e:
        print(f"    ⚠️  Remotive error: {e}")
        return []


def parse_remotive_job(job):
    """Parse a single Remotive job into our standard format."""
    try:
        pub_date = job.get("publication_date", "")
        date_str = safe_parse_date(pub_date)
        
        location = job.get("candidate_required_location", "Remote") or "Remote"
        salary = job.get("salary", "")
        if salary:
            location += f" | 💰 {salary}"
        
        title = html_lib.unescape(job.get("title", "Unknown"))
        
        return {
            "title": title,
            "company": job.get("company_name", "Unknown"),
            "date_posted": date_str,
            "source": "Remotive",
            "url": job.get("url", "#"),
            "location": location,
        }
    except Exception:
        return None


# ============================================================
# SOURCE 2: ARBEITNOW (Global Jobs — Free, No API Key)
#
# BUG FIX: created_at is a Unix timestamp INTEGER, not a string.
# Old code: created[:10]  ← CRASHES because int has no [:10]
# New code: safe_parse_date() handles int, str, None
# ============================================================
def search_arbeitnow_jobs(keyword):
    """Search Arbeitnow across multiple pages."""
    try:
        keyword_lower = keyword.lower()
        results = []
        
        for page in range(1, 4):
            url = "https://www.arbeitnow.com/api/job-board-api"
            response = requests.get(url, params={"page": page}, timeout=20)
            
            if response.status_code != 200:
                break
            
            data = response.json()
            jobs_list = data.get("data", [])
            if not jobs_list:
                break
            
            for job in jobs_list:
                parsed = parse_arbeitnow_job(job, keyword_lower, "Arbeitnow")
                if parsed:
                    results.append(parsed)
            
            # Stop if we've hit the last page
            meta = data.get("meta", {})
            if isinstance(meta, dict) and page >= meta.get("last_page", 1):
                break
            
            time.sleep(0.5)
        
        return results
    except Exception as e:
        print(f"    ⚠️  Arbeitnow error: {e}")
        return []


def search_arbeitnow_visa_jobs(keyword):
    """Same as Arbeitnow but only visa-sponsoring jobs."""
    try:
        keyword_lower = keyword.lower()
        results = []
        
        for page in range(1, 4):
            url = "https://www.arbeitnow.com/api/job-board-api"
            response = requests.get(
                url, params={"visa_sponsorship": "true", "page": page}, timeout=20
            )
            
            if response.status_code != 200:
                break
            
            data = response.json()
            jobs_list = data.get("data", [])
            if not jobs_list:
                break
            
            for job in jobs_list:
                parsed = parse_arbeitnow_job(job, keyword_lower, "Arbeitnow (Visa)")
                if parsed:
                    if "🟢 Visa Sponsor" not in parsed["location"]:
                        parsed["location"] += " | 🟢 Visa Sponsor"
                    results.append(parsed)
            
            meta = data.get("meta", {})
            if isinstance(meta, dict) and page >= meta.get("last_page", 1):
                break
            
            time.sleep(0.5)
        
        return results
    except Exception as e:
        print(f"    ⚠️  Arbeitnow Visa error: {e}")
        return []


def parse_arbeitnow_job(job, keyword_lower, source_name):
    """
    Parse a single Arbeitnow job.
    
    CRITICAL FIX: created_at can be:
      - int:    1740000000  (Unix timestamp in seconds)
      - string: "2026-02-21T10:00:00.000000Z"
      - None
    """
    try:
        title = job.get("title", "")
        description = job.get("description", "")
        
        tags_raw = job.get("tags", [])
        if isinstance(tags_raw, list):
            tags = " ".join(str(t) for t in tags_raw)
        else:
            tags = str(tags_raw)
        
        searchable = f"{title} {description} {tags}"
        if not keyword_matches(keyword_lower, searchable):
            return None
        
        # === THE BUG FIX — safe date parsing ===
        created = job.get("created_at", "")
        date_str = safe_parse_date(created)
        
        location = job.get("location", "") or "Not specified"
        
        visa = job.get("visa_sponsorship")
        if visa and visa != 0 and str(visa).lower() != "false":
            location += " | 🟢 Visa Sponsor"
        
        remote = job.get("remote")
        if remote and remote != 0 and str(remote).lower() != "false":
            location += " | 🌍 Remote"
        
        return {
            "title": html_lib.unescape(title) if title else "Unknown",
            "company": job.get("company_name", "Unknown"),
            "date_posted": date_str,
            "source": source_name,
            "url": job.get("url", "#"),
            "location": location,
        }
    except Exception:
        return None


# ============================================================
# SAFE DATE PARSING — Handles int, string, None, anything
# ============================================================
def safe_parse_date(value):
    """
    Safely convert ANY date format to "YYYY-MM-DD".
    
    Handles: int timestamps, float timestamps, millisecond timestamps,
    ISO strings, date strings, None, empty string.
    """
    if not value and value != 0:
        return datetime.now().strftime("%Y-%m-%d")
    
    # Integer or float → Unix timestamp
    if isinstance(value, (int, float)):
        try:
            if value > 1e12:  # Milliseconds
                value = value / 1000
            return datetime.fromtimestamp(value).strftime("%Y-%m-%d")
        except (ValueError, OSError, OverflowError):
            return datetime.now().strftime("%Y-%m-%d")
    
    # String
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return datetime.now().strftime("%Y-%m-%d")
        
        # Looks like YYYY-MM-DD...
        if len(value) >= 10 and value[4:5] == '-' and value[7:8] == '-':
            return value[:10]
        
        # Try common formats
        for fmt in ["%Y-%m-%dT%H:%M:%S", "%B %d, %Y", "%b %d, %Y",
                    "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"]:
            try:
                clean = value.replace("Z", "").split("+")[0].split(".")[0]
                parsed = datetime.strptime(clean[:19], fmt)
                return parsed.strftime("%Y-%m-%d")
            except (ValueError, IndexError):
                continue
    
    return datetime.now().strftime("%Y-%m-%d")


# ============================================================
# MASTER FUNCTION — Called by app.py
# ============================================================
def search_aggregator_jobs(keyword):
    """Search ALL aggregator APIs and combine results."""
    all_jobs = []
    
    print("    📡 Checking Remotive...")
    jobs = search_remotive_jobs(keyword)
    print(f"    ✅ Remotive: {len(jobs)} jobs")
    all_jobs.extend(jobs)
    
    time.sleep(1)
    
    print("    📡 Checking Arbeitnow...")
    jobs = search_arbeitnow_jobs(keyword)
    print(f"    ✅ Arbeitnow: {len(jobs)} jobs")
    all_jobs.extend(jobs)
    
    time.sleep(1)
    
    print("    📡 Checking Arbeitnow (Visa Sponsors only)...")
    jobs = search_arbeitnow_visa_jobs(keyword)
    print(f"    ✅ Arbeitnow Visa: {len(jobs)} jobs")
    all_jobs.extend(jobs)
    
    return all_jobs
