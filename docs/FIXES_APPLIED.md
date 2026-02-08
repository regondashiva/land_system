# Project Fixes Applied

## Issues Found and Resolved

### 1. **Celery on Windows – PermissionError**
- **Problem:** Celery worker crashed with `PermissionError: [WinError 5] Access is denied` when using the default prefork pool (multiprocessing).
- **Fix:** Added Windows detection in `land_registry/celery.py` to use `solo` pool instead of `prefork`.
- **Alternative:** Run manually with `celery -A land_registry worker -l info --pool=solo`

### 2. **CSRF for SPA API Requests**
- **Problem:** Login/register POST requests can fail with 403 if the CSRF cookie is not set on first page load.
- **Fix:** Added `ensure_csrf_cookie` to the main page view so the CSRF cookie is always set when the page loads.
- **File:** `land_registry/urls.py`

### 3. **API Client – CSRF Header**
- **Problem:** Sending `X-CSRFToken: undefined` when the cookie is missing could cause issues.
- **Fix:** Only include the `X-CSRFToken` header when the cookie exists.
- **File:** `frontend/js/api.js`

### 4. **Static Files**
- **Problem:** `STATIC_URL = 'static/'` could lead to incorrect static paths.
- **Fix:** Set `STATIC_URL = '/static/'` for correct absolute URLs.

### 5. **URL Routing Order**
- **Problem:** `/api/land-records/statistics/` and `/api/land-records/search/` could conflict with `<uuid:pk>/` if matched in the wrong order.
- **Fix:** Placed specific paths (`statistics/`, `search/`) before UUID paths in `land_records/urls.py`.

---

## Running the Project

### Prerequisites
- Python 3.x
- Redis (for Celery; optional – tasks fall back to sync if Celery is unavailable)

### Start Everything

**Option 1 – Run script (Windows):**
```batch
run.bat
```

**Option 2 – Manual:**
```bash
# Terminal 1 – Django server
python manage.py runserver

# Terminal 2 – Celery worker (requires Redis)
celery -A land_registry worker -l info --pool=solo
```

### Access
- **App:** http://127.0.0.1:8000/
- **Admin:** http://127.0.0.1:8000/admin/

---

## Notes
- **Redis:** OTP emails and notifications use Celery when Redis is running; otherwise they run synchronously.
- **MongoDB:** Audit logs use MongoDB when available, otherwise a file fallback (`logs/audit_log.jsonl`).
- **Tesseract:** Needed for OCR features (install separately if you use them).
