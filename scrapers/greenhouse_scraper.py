"""
🏢 GREENHOUSE SCRAPER — EXPANDED (35 Companies)
==================================================
Each company below uses Greenhouse for hiring.
The "token" is the last part of their careers URL:
    https://boards.greenhouse.io/{token}

🟢 sponsors_visa: True  = Known to sponsor H-1B / work visas
⚪ sponsors_visa: False = Not confirmed or doesn't sponsor

HOW TO VERIFY A TOKEN WORKS:
Visit https://boards-api.greenhouse.io/v1/boards/{token}/jobs
If it returns JSON with jobs, the token is valid!

HOW TO ADD MORE:
1. Google: "companyname greenhouse jobs"
2. Look for: boards.greenhouse.io/SOMETHING  
3. SOMETHING = the token
4. Add it to the list below
"""

import requests
from datetime import datetime


# ============================================================
# 🏢 GREENHOUSE COMPANIES — 35 with visa sponsorship notes
# ============================================================
GREENHOUSE_COMPANIES = [
    # -------------------------------------------------------
    # 🟢 AI / ML COMPANIES (Most sponsor visas actively)
    # -------------------------------------------------------
    {"token": "anthropic", "name": "Anthropic", "sponsors_visa": True},
    {"token": "openai", "name": "OpenAI", "sponsors_visa": True},
    {"token": "deepmind", "name": "Google DeepMind", "sponsors_visa": True},
    {"token": "cohere", "name": "Cohere", "sponsors_visa": True},
    {"token": "huggingface", "name": "Hugging Face", "sponsors_visa": True},
    {"token": "scaleai", "name": "Scale AI", "sponsors_visa": True},
    {"token": "tempus", "name": "Tempus AI", "sponsors_visa": True},

    # -------------------------------------------------------
    # 🟢 BIG TECH / MAJOR COMPANIES (Strong H-1B history)
    # -------------------------------------------------------
    {"token": "stripe", "name": "Stripe", "sponsors_visa": True},
    {"token": "airbnb", "name": "Airbnb", "sponsors_visa": True},
    {"token": "coinbase", "name": "Coinbase", "sponsors_visa": True},
    {"token": "notion", "name": "Notion", "sponsors_visa": True},
    {"token": "figma", "name": "Figma", "sponsors_visa": True},
    {"token": "datadog", "name": "Datadog", "sponsors_visa": True},
    {"token": "cloudflare", "name": "Cloudflare", "sponsors_visa": True},
    {"token": "mongodb", "name": "MongoDB", "sponsors_visa": True},
    {"token": "lyft", "name": "Lyft", "sponsors_visa": True},
    {"token": "plaid", "name": "Plaid", "sponsors_visa": True},
    {"token": "duolingo", "name": "Duolingo", "sponsors_visa": True},

    # -------------------------------------------------------
    # 🟢 GROWTH-STAGE (Many sponsor visas)
    # -------------------------------------------------------
    {"token": "discord", "name": "Discord", "sponsors_visa": True},
    {"token": "airtable", "name": "Airtable", "sponsors_visa": True},
    {"token": "gusto", "name": "Gusto", "sponsors_visa": True},
    {"token": "brex", "name": "Brex", "sponsors_visa": True},
    {"token": "ramp", "name": "Ramp", "sponsors_visa": True},
    {"token": "Waymo", "name": "Waymo", "sponsors_visa": True},
    {"token": "aurorainnovation", "name": "Aurora Innovation", "sponsors_visa": True},
    {"token": "nuro", "name": "Nuro", "sponsors_visa": True},
    {"token": "watershedclimate", "name": "Watershed", "sponsors_visa": True},
    {"token": "verkada", "name": "Verkada", "sponsors_visa": True},

    # -------------------------------------------------------
    # 🔵 MORE COMPANIES (mix of sponsorship)
    # -------------------------------------------------------
    {"token": "TRMLabs", "name": "TRM Labs", "sponsors_visa": True},
    {"token": "netskope", "name": "Netskope", "sponsors_visa": True},
    {"token": "dbt-labs", "name": "dbt Labs", "sponsors_visa": True},
    {"token": "benchling", "name": "Benchling", "sponsors_visa": True},
    {"token": "relativityhq", "name": "Relativity", "sponsors_visa": True},
    {"token": "formlabs", "name": "Formlabs", "sponsors_visa": False},
    {"token": "anduril", "name": "Anduril", "sponsors_visa": False},
    {"token": "flexport", "name": "Flexport", "sponsors_visa": True},

    # -------------------------------------------------------
    # ADD YOUR OWN BELOW! Follow the same pattern.
    # To find tokens: Google "companyname greenhouse jobs"
    # -------------------------------------------------------
    # {"token": "yourcompany", "name": "Your Company", "sponsors_visa": True},
]


def search_greenhouse_jobs(keyword):
    """
    Search all configured Greenhouse companies for jobs matching the keyword.
    """
    all_jobs = []
    keyword_lower = keyword.lower()

    for company in GREENHOUSE_COMPANIES:
        try:
            jobs = fetch_greenhouse_board(
                company["token"],
                company["name"],
                keyword_lower,
                company.get("sponsors_visa", False),
            )
            all_jobs.extend(jobs)
        except Exception as e:
            print(f"    ⚠️  Greenhouse/{company['name']}: {e}")

    return all_jobs


def keyword_matches(keyword_lower, text):
    """
    Smart keyword matching — checks if ALL words in the keyword
    appear in the text, regardless of order or spacing.
    
    "data engineer" matches:
      ✅ "Data Engineer"
      ✅ "Data Engineering Lead"
      ✅ "Senior Data Platform Engineer"
      ✅ "Engineer, Data Infrastructure"
    """
    words = keyword_lower.split()
    text_lower = text.lower()
    return all(word in text_lower for word in words)


def fetch_greenhouse_board(board_token, company_name, keyword_lower, sponsors_visa):
    """
    Fetch jobs from ONE company's Greenhouse board.
    """
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"

    response = requests.get(url, timeout=20)

    if response.status_code != 200:
        return []

    data = response.json()
    jobs_data = data.get("jobs", [])

    matching_jobs = []

    for job in jobs_data:
        title = job.get("title", "")
        content = job.get("content", "")
        searchable = f"{title} {content}"

        if keyword_matches(keyword_lower, searchable):
            # Build a location string that includes visa info
            location = extract_location(job)
            if sponsors_visa:
                location += " | 🟢 Visa Sponsor"

            matching_jobs.append({
                "title": title,
                "company": company_name,
                "date_posted": parse_greenhouse_date(job.get("updated_at", "")),
                "source": "Greenhouse",
                "url": job.get("absolute_url", "#"),
                "location": location,
            })

    return matching_jobs


def parse_greenhouse_date(date_string):
    if not date_string:
        return ""
    try:
        return date_string[:10]
    except Exception:
        return ""


def extract_location(job):
    location = job.get("location", {})
    if isinstance(location, dict):
        return location.get("name", "Not specified")
    return str(location) if location else "Not specified"
