# 🚀 JobLens Pro — Production Upgrade Guide

## System Architecture (Updated)

```
                        ┌──────────────────────────────┐
                        │     FRONTEND (SPA)           │
                        │  Single HTML + CSS + JS      │
                        │                              │
                        │  Pages (client-side routed): │
                        │  • Homepage      • Pricing   │
                        │  • Search/Dashboard          │
                        │  • How It Works  • Reviews   │
                        │  • About                     │
                        └──────────┬───────────────────┘
                                   │
                    GET /api/search?keyword=X&company=Y&time_filter=3h
                                   │
                        ┌──────────▼───────────────────┐
                        │     FLASK BACKEND (app.py)   │
                        │                              │
                        │  1. Parse filters            │
                        │  2. Call all scrapers         │
                        │  3. Normalize datetimes       │
                        │  4. Filter by company         │
                        │  5. Filter by time (1h-7d)   │
                        │  6. Deduplicate              │
                        │  7. Sort newest-first         │
                        │  8. Paginate                  │
                        │  9. Return JSON               │
                        └──────────┬───────────────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              │                    │                     │
     ┌────────▼─────┐   ┌────────▼──────┐   ┌─────────▼────────┐
     │  ATS APIs    │   │  RSS Feeds    │   │  Aggregator APIs │
     │              │   │              │    │                  │
     │  Greenhouse  │   │  WWR (12)    │   │  Remotive        │
     │  (35 co.)    │   │  Python.org  │   │  Arbeitnow       │
     │  Lever       │   │  Django Gigs │   │  Arbeitnow Visa  │
     │  (20 co.)    │   │  Drupal Jobs │   │  (thousands of   │
     │              │   │              │   │   companies)     │
     └──────────────┘   └──────────────┘   └──────────────────┘
         ~55 named              15 feeds        ~5000+ companies
         companies                              (auto-discovered)
```

## Key Backend Changes

### Time-Based Filtering — How It Works

**The Problem:**
Different sources return dates in different formats:
- Greenhouse: `"2026-02-21T14:30:00-05:00"` (ISO with timezone)
- Lever: `1740000000000` (Unix milliseconds)  
- RSS: `time.struct_time` (Python struct)
- Remotive: `"2026-02-21T10:23:26"` (ISO without timezone)
- Arbeitnow: `"2026-02-21T10:00:00.000000Z"` (ISO with Z)

**The Solution:**
All dates are normalized to: `"YYYY-MM-DDTHH:MM:SS"` (no timezone, local time).

If a source only gives a date (no time), we assume noon: `"2026-02-21T12:00:00"`.

Then filtering is a simple string comparison:
```python
cutoff = (datetime.now() - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%S")
filtered = [job for job in jobs if job["date_posted"] >= cutoff]
```

### API Endpoint Spec

```
GET /api/search
  ?keyword=Data+Scientist     (required)
  &company=stripe              (optional, partial match)
  &time_filter=3h              (optional: 1h|3h|6h|24h|3d|7d|all)
  &page=1                      (optional, default: 1)
  &per_page=30                 (optional, default: 50, max: 100)

Response:
{
  "keyword": "Data Scientist",
  "company_filter": "stripe",
  "time_filter": "3h",
  "total": 142,
  "page": 1,
  "per_page": 30,
  "total_pages": 5,
  "jobs": [...],
  "available_companies": ["Airbnb", "Anthropic", ...],
  "available_sources": ["Greenhouse", "Lever", ...]
}
```

## Pricing Model — Business Logic

### Free Tier (always free)
- 10 searches/day (track by IP or session)
- Only ATS sources (Greenhouse + Lever)
- Time filters: 3d and 7d only
- No company filter
- No aggregator APIs

### Pro Tier ($12/month)
- Unlimited searches
- All 70+ sources including aggregator APIs
- Hourly time filters (1h, 3h, 6h)
- Company name filter
- Visa sponsorship filter
- JSON/CSV export
- Daily email alerts

### Why $12/month?
- Below pain threshold for active job seekers
- Active job search lasts ~3 months on average
- Total cost: ~$36 vs. value of landing a job faster
- Competitive with: LinkedIn Premium ($30/mo), Resume services ($50+)

### Payment Integration (high-level)
1. Use **Stripe Checkout** for payments
2. Create two Stripe Products: Free (no charge), Pro ($12/mo)
3. On successful payment, set a `pro_user` flag in session/DB
4. Backend checks this flag before allowing pro-only features
5. Stripe handles billing, receipts, cancellation

## What Is Still Left To Implement

### 🟢 Ready to use right now
- [x] Multi-page website with all sections
- [x] Advanced search with keyword + company + time filters
- [x] All scraper modules (Greenhouse, Lever, RSS, Aggregators)
- [x] Data normalization pipeline
- [x] Deduplication engine
- [x] Pagination
- [x] Professional UI with animations
- [x] Homepage with trust signals and copy
- [x] How It Works page
- [x] Reviews/testimonials
- [x] Pricing page layout
- [x] About page
- [x] Footer with all links

### 🟡 Needs manual setup (1-2 hours each)
- [ ] **Rate limiting** — Add `flask-limiter` to restrict free tier to 10 searches/day
- [ ] **User accounts** — Add Flask-Login or Auth0 for sign up/login
- [ ] **Stripe integration** — Create Stripe account, add Checkout session
- [ ] **Email alerts** — Use SendGrid or Mailgun API for daily job alerts
- [ ] **Database** — Move from JSON files to SQLite for user data + search history
- [ ] **Caching** — Add Redis or simple file caching (15-min TTL per search)
- [ ] **Deploy** — Push to Render.com, Railway, or PythonAnywhere

### 🔴 Future improvements
- [ ] Saved searches / bookmarks
- [ ] Application tracking (applied, interview, rejected)
- [ ] Salary data integration
- [ ] Company reviews from Glassdoor API
- [ ] Chrome extension for quick search
- [ ] Mobile app (React Native or PWA)
