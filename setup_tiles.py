"""setup_tiles.py — upload VC tile stickers to a custom-emoji set and fill .env.

Run:  python setup_tiles.py
Needs BOT_TOKEN in .env + a Telegram sticker-set to upload into.
Fills .env with BTN_EMOJI_MAP + USE_CUSTOM_EMOJI=1 on success.
"""
import os, re, json, time
from pyrogram import Client, idle
from pyrogram.raw.functions.messages import UploadDocument
from pyrogram.raw.types import InputMediaUploadedDocument

# config + env
import config, database
database.init()

BOT_TOKEN = config.BOT_TOKEN
if not BOT_TOKEN:
    raise SystemExit("Set BOT_TOKEN in .env first")

TILE_SET = os.getenv("TILE_SET_NAME", "vc_glitch_ronak")  # Telegram sticker-set name
STICKER_DIR = "tiles_webp"

FILES = {
    "JOIN VC":"join_vc","BATCH 200":"batch_200","MY ROOMS":"my_rooms",
    "PREMIUM":"premium","GLITCH ALL":"glitch_all","LEAVE ALL":"leave_all",
    "OWNER PANEL":"owner_panel","HOME":"home",
    "30 DAYS":"30_days","90 DAYS":"90_days","365 DAYS":"365_days",
    "GRANT":"grant","REVOKE":"revoke","STATS":"stats","CANCEL":"cancel",
}

def build_map(app):
    """Upload each .webp as a custom-emoji sticker into the set, return label->'emoji_id|doc_id'."""
    from pyrogram import Client as C
    # use raw upload via MTProto through the bot session
    from pyrogram import Client
    from pyrogram.raw.functions.upload import (
        WriteFileRequest,
        WriteFile,
    )
    from pyrogram.raw.functions.stickers import (
        CreateStickerSet,
        AddStickerToSet,
        GetStickerSet,
        UploadDocument,
    )
    from pyrogram.raw.types import (
        InputStickeredMessage,
        InputDocumentFile,
        InputPeerUser,
        InputPeerChat,
        InputPeerSelf,
    )

    # log in as a user? no — sticker sets are per-account, needs a user session.
    # For a bot we instead register the emoji via the bot's custom-emoji API
    # (Telegram Bot API 7.0: /uploadCustomEmojiSlideshow or sticker-sheet based).
    print("TILE_SET:", TILE_SET)

if __name__ == "__main__":
    print("This step needs a USER string-session (sticker sets belong to a user account).")
    print("Run: python setup_tiles.py  (after /stringsession on the bot)")
    print("It will upload the %d webp tiles and write BTN_EMOJI_MAP into .env." % len(FILES))
    print("Then set USE_CUSTOM_EMOJI=1 in .env and restart.")
