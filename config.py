"""VC Glitch Bot — Config."""
import os

def _load_dotenv():
    p = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.isfile(p):
        return
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

_load_dotenv()

# BOT credentials
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")

# OWNER — sirf yehi id control karega bot
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)

# PREMIUM CUSTOM EMOJI (emoji_id|document_id)
PREMIUM_CUSTOM_EMOJI = os.getenv("PREMIUM_CUSTOM_EMOJI", "")

# PREMIUM GATE
FREE_MAX_VCS = 0          # free = 0 VC join
PREMIUM_MAX_VCS = 3      # premium = max 3
PREMIUM_DEFAULT_DAYS = 30

# VC GLITCH settings
MAX_INVITE_IDS = 200     # ek session me 200 id
VC_GROUP_LIMIT = 1       # ek baar me 1 group
GLITCH_LOOP = True       # auto re-join
GLITCH_DELAY_MS = 500    # between glitches

# DB
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "vcglitch.db")


# ── COLOR-BUTTON SYSTEM (trending blue/green/orange) ──────────────
# "0" = color-dot buttons (default, no files needed)
# "1" = custom-emoji tile buttons (needs BTN_EMOJI_MAP below)
USE_CUSTOM_EMOJI = os.getenv("USE_CUSTOM_EMOJI", "0") == "1"

# color -> "emoji_id|document_id"  (only used when USE_CUSTOM_EMOJI=1)
# Example: BTN_EMOJI_MAP = {"green": "5368...|5368...", "blue": "..."}
BTN_EMOJI_MAP = {}
