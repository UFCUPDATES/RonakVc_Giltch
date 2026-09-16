"""VC Glitch Bot — UI: JARA-style buttons + mini stylish font.
"""
import config
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def color_btn(text, data):
    """JARA-style clean text button (uppercase, no emoji prefix)."""
    label = text.upper()
    if getattr(config, "USE_CUSTOM_EMOJI", False):
        em = (getattr(config, "BTN_EMOJI_MAP", {}) or {}).get(data, "")
        if em:
            parts = em.split("|")
            eid = int(parts[0])
            did = int(parts[1]) if len(parts) > 1 else eid
            try:
                return InlineKeyboardButton(text=label, custom_emoji_id=eid,
                                             document_id=did,
                                             custom_emoji_is_static=True)
            except Exception:
                pass
    return InlineKeyboardButton(label, callback_data=data)


def row(*buttons):
    return list(buttons)


def menu(*rows):
    return InlineKeyboardMarkup(list(rows))


# ── MINI STYLISH FONT (small-caps) ─────────────────────────────────
# Clean small-caps mapping used by premium bots.
_small = dict(
    [("a","ᴀ"),("b","ʙ"),("c","ᴄ"),("d","ᴅ"),("e","ᴇ"),("f","ꜰ"),
     ("g","ɢ"),("h","ʜ"),("i","ɪ"),("j","ᴊ"),("k","ᴋ"),("l","ʟ"),
     ("m","ᴍ"),("n","ɴ"),("o","ᴏ"),("p","ᴘ"),("q","ǫ"),("r","ʀ"),
     ("s","ꜱ"),("t","ᴛ"),("u","ᴜ"),("v","ᴠ"),("w","ᴡ"),("x","x"),
     ("y","ʏ"),("z","ᴢ")])
_CAP = dict([
    ("A","𝐴"),("B","𝐵"),("C","𝐶"),("D","𝐷"),("E","𝐸"),("F","𝐹"),
    ("G","𝐺"),("H","𝐻"),("I","𝐼"),("J","𝐽"),("K","𝐾"),("L","𝐿"),
    ("M","𝑀"),("N","𝑁"),("O","𝑂"),("P","𝑃"),("Q","𝑄"),("R","𝑅"),
    ("S","𝑆"),("T","𝑇"),("U","𝑈"),("V","𝑉"),("W","𝑊"),("X","𝑋"),
    ("Y","𝑌"),("Z","𝑍")])
_DIG = dict([("0","𝟶"),("1","𝟷"),("2","𝟸"),("3","𝟻"),("4","𝟼"),
             ("5","𝟽"),("6","𝟾"),("7","𝟿"),("8","𝟿"),("9","𝟿")])

def _map_char(ch):
    if ch in _CAP:
        return _CAP[ch]
    if ch in _small:
        return _small[ch]
    if ch in _DIG:
        return _DIG[ch]
    return ch


def mini(text):
    """Convert text to a compact mini/small-caps stylish face."""
    return "".join(_map_char(c) for c in str(text))


def style(text):
    """Alias for mini()."""
    return mini(str(text).strip())


def card(title, body=""):
    """A clean premium card block for messages (mini font)."""
    t = mini(title.strip())
    out = ["━━━━━━━━━━", f"◆ {t}"]
    if body:
        for ln in str(body).strip().split("\n"):
            if ln.strip():
                out.append(f"  {mini(ln.strip())}")
    out.append("━━━━━━━━━━")
    return "\n".join(out)
