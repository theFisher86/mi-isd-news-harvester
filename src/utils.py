from datetime import timezone
from dateutil import parser as dtparse
def safe_dtparse(s):
    if not s: return None
    try:
        dt = dtparse.parse(s)
        if not dt.tzinfo:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None
