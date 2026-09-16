"""Premium gating for VC Glitch Bot."""
import time
import config
import database

def can_join_vc(uid):
    """Owner always. Premium: up to PREMIUM_MAX_VCS. Free: 0."""
    if uid == config.OWNER_ID:
        return True, "Owner access"
    ok, rem = database.is_premium(uid)
    if not ok:
        return False, "❌ Bina premium ke VC join nahi kar sakte. Admin se premium lo."
    count = database.count_vcs(uid)
    if count >= config.PREMIUM_MAX_VCS:
        return False, f"❌ Limit {config.PREMIUM_MAX_VCS} VC full hai. Pehle ek chhodna hoga."
    return True, f"✅ Premium active — {rem // 86400} din baaki"

def fmt_left(sec):
    d, sec = divmod(sec, 86400)
    h, sec = divmod(sec, 3600)
    return f"{d}d {h}h {sec//60}m"

def grant(uid, days):
    database.set_premium(uid, days)
    return time.time() + days * 86400

def revoke(uid):
    database.set_premium(uid, 0)
