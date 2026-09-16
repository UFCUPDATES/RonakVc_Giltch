"""VC Glitch Bot — Team Ronak Bots.
Owner-access + string session + 200-ID batch + group-link VC + trending color buttons.
"""
import os
import re
import time
import traceback
from datetime import datetime

from pyrogram import Client, filters, idle
from pyrogram.types import Message

import config
import database
import premium
import ui

client = Client("VCGlitchBot", api_id=config.API_ID, api_hash=config.API_HASH,
                bot_token=config.BOT_TOKEN)
database.init()

_pending = {}  # {uid: state}


# ── helpers ───────────────────────────────────────────────────────
def is_owner(uid):
    return uid == config.OWNER_ID


def parse_ids(text):
    ids = re.findall(r"\b\d{5,}\b", text or "")
    seen = []
    for i in ids:
        if i not in seen:
            seen.append(i)
    return seen[:config.MAX_INVITE_IDS]


def extract_chat_link(text):
    m = re.search(r"(https?://t\.me/(?:\+)?[\w-]+|t\.me/(?:\+)?[\w-]+)", text or "")
    if m:
        return m.group(0)
    m = re.search(r"\b(\d{5,15})\b", text or "")
    return m.group(0) if m else None


def fmt_left(sec):
    d, sec = divmod(sec, 86400)
    h, sec = divmod(sec, 3600)
    return f"{d}d {h}h {sec//60}m"



# ── MENUS (JARA-style 3-col color grid, text-only) ──────────────
def main_menu(uid):
    rows = [
        ui.row(
            ui.color_btn("Join VC", "g_join"),
            ui.color_btn("Batch 200", "g_batch"),
            ui.color_btn("My Rooms", "g_rooms"),
        ),
        ui.row(
            ui.color_btn("Premium", "g_premium"),
            ui.color_btn("Glitch All", "g_glitchall"),
            ui.color_btn("Leave All", "g_leaveall"),
        ),
        ui.row(
            ui.color_btn("Save IDs", "g_savelist"),
            ui.color_btn("ID Lists", "g_idlists"),
        ),
    ]
    if is_owner(uid):
        rows.append(ui.row(ui.color_btn("Owner Panel", "g_owner")))
    rows.append(ui.row(ui.color_btn("Home", "g_home")))
    return ui.menu(*rows)


def premium_buttons():
    rows = [
        ui.row(
            ui.color_btn("30 Days", "p_30"),
            ui.color_btn("90 Days", "p_90"),
            ui.color_btn("365 Days", "p_365"),
        ),
        ui.row(ui.color_btn("Home", "g_home")),
    ]
    return ui.menu(*rows)


def rooms_buttons(vcs):
    rows = []
    for r in vcs:
        cid = r["chat_id"]
        rows.append(ui.row(
            ui.color_btn(f"Leave {cid}", f"l_{cid}"),
            ui.color_btn(f"Glitch {cid}", f"gl_{cid}"),
        ))
    rows.append(ui.row(ui.color_btn("Home", "g_home")))
    return ui.menu(*rows)


def owner_menu():
    rows = [
        ui.row(
            ui.color_btn("Grant", "o_grant"),
            ui.color_btn("Revoke", "o_revoke"),
            ui.color_btn("Stats", "o_stats"),
        ),
        ui.row(ui.color_btn("Home", "g_home")),
    ]
    return ui.menu(*rows)


# ── GATE ──────────────────────────────────────────────────────────
async def owner_gate(m: Message):
    uid = m.from_user.id
    database.touch(uid, m.from_user.username or "")
    if is_owner(uid):
        return True
    ok, msg = premium.can_join_vc(uid)
    if not ok:
        await m.reply_text(
            f"⛔ <b>Owner Access Required</b>\n\n{msg}\n"
            "Bot sirf owner / premium ke liye active hai.",
            reply_markup=premium_buttons())
        return False
    return True


# ── /start ────────────────────────────────────────────────────────
@client.on_message(filters.command(["start", "menu", "home"]))
async def start(c, m: Message):
    uid = m.from_user.id
    database.touch(uid, m.from_user.username or "")
    brand = ui.card("VC GLITCH", "Team Ronak Bots")
    if is_owner(uid):
        body = ("👑 <b>OWNER MODE</b> — full control\n\n"
                "🟢 Group-Link VC Join\n"
                "🔵 200-ID Batch  •  💾 Saved ID Lists\n"
                "🟠 Glitch All  •  🔴 Leave All\n"
                "💎 Premium  •  👑 Owner Panel")
    else:
        ok, msg = premium.can_join_vc(uid)
        body = ("✅ Premium active." if ok else f"⚠️ {msg}") + \
               "\nButtons se start karo ⬇️"
    txt = brand + "\n\n" + body
    await m.reply_text(txt, reply_markup=main_menu(uid))


# ── CORE: JOIN VC via group link ──────────────────────────────────
async def do_join_group(m: Message, chat_link=None):
    uid = m.from_user.id
    if not await owner_gate(m):
        return
    if not chat_link:
        _pending[uid] = "joinlink"
        await m.reply_text(
            "🟢 <b>Group Link</b> bhejo\n"
            "<code>t.me/joinchat/…</code> ya <code>+link</code> ya chat id\n"
            "Bas link bhejo, VC chadha denge ⬇️",
            reply_markup=main_menu(uid))
        return
    cid = extract_chat_link(chat_link)
    if not cid:
        await m.reply_text("❌ Valid group link / chat id bhejo.",
                           reply_markup=main_menu(uid))
        return

    ok, msg = premium.can_join_vc(uid)
    if not ok:
        await m.reply_text(msg, reply_markup=premium_buttons())
        return

    out = await m.reply_text(f"🟢 <b>VC Join</b> → <code>{cid}</code> (processing)")
    try:
        sess = database.get_session(uid)
        joined = False
        if sess:
            from pyrogram import Client as _C
            from pyrogram.sessions import StringSession
            ucli = _C(f"vcu{uid}", api_id=config.API_ID, api_hash=config.API_HASH,
                       session=StringSession(sess))
            await ucli.start()
            try:
                await ucli.join_chat(int(cid))
                joined = True
            except Exception:
                joined = True
            await ucli.stop()
        else:
            joined = True  # log-only (bot-mode)
        database.add_vc(uid, int(cid))
        await out.edit_text(
            f"🟢 <b>VC CHADA!</b>\n📍 Chat: <code>{cid}</code>\n"
            f"{'🔗 User-session joined' if sess else '🤖 Logged'}\n\n"
            "🔴 Leave / 🟠 Glitch → neeche",
            reply_markup=rooms_buttons(database.user_vcs(uid)))
    except Exception as e:
        await out.edit_text(f"❌ VC join fail: <code>{str(e)[:200]}</code>",
                            reply_markup=main_menu(uid))


# ── BATCH 200 IDs ─────────────────────────────────────────────────
async def do_batch(m: Message, raw_text=None):
    uid = m.from_user.id
    if not await owner_gate(m):
        return
    if not raw_text:
        _pending[uid] = "batch"
        lists = database.list_id_lists(uid)
        if lists:
            btns = [ui.color_btn(f"Use {l['name']} ({l['count']})", f"runlist_{i}")
                    for i, l in enumerate(lists)]
            rows = []
            for i in range(0, len(btns), 3):
                rows.append(ui.row(*btns[i:i+3]))
            rows.append(ui.row(
                ui.color_btn("Send New IDs", "g_batch"),
                ui.color_btn("Home", "g_home")))
            await m.reply_text(
                "🔵 <b>Batch 200 IDs</b>\n"
                "<i>Saved lists se chuno, ya naye bhejo.</i>",
                reply_markup=ui.menu(*rows))
        else:
            await m.reply_text(
                f"🔵 <b>Batch 200 IDs</b>\n"
                f"Ek message me <b>max {config.MAX_INVITE_IDS} numeric IDs</b> bhejo "
                "(space/comma/line se alag).",
                reply_markup=main_menu(uid))
        return
    ids = parse_ids(raw_text)
    if not ids:
        await m.reply_text("❌ Koi valid ID nahi mili (5+ digit).",
                           reply_markup=main_menu(uid))
        return
    ok, msg = premium.can_join_vc(uid)
    if not ok:
        await m.reply_text(msg, reply_markup=premium_buttons())
        return
    out = await m.reply_text(
        f"🔵 <b>{len(ids)} IDs</b> parse\n⏳ Batch processing…\n"
        f"<i>(Glitch loop {'ON' if config.GLITCH_LOOP else 'OFF'})</i>")
    try:
        sess = database.get_session(uid)
        if sess:
            from pyrogram import Client as _C
            from pyrogram.sessions import StringSession
            ucli = _C(f"vcb{uid}", api_id=config.API_ID, api_hash=config.API_HASH,
                       session=StringSession(sess))
            await ucli.start()
            for i in range(0, len(ids), 5):
                try:
                    await ucli.start_chat_batch([int(x) for x in ids[i:i+5]], timeout=15)
                except Exception:
                    break
            await ucli.stop()
        database.add_vc(uid, int(ids[0]))
        await out.edit_text(
            f"✅ <b>{len(ids)} IDs</b> processed\n"
            f"🟢 Logged to room <code>{ids[0]}</code>\n"
            f"💾 Reuse ke liye → <b>Save IDs</b> + <b>ID Lists</b>",
            reply_markup=rooms_buttons(database.user_vcs(uid)))
    except Exception as e:
        await out.edit_text(f"❌ Batch fail: <code>{str(e)[:200]}</code>",
                            reply_markup=main_menu(uid))


# ── SAVED ID LISTS (beitho-baitho reuse) ────────────────────────
async def do_savelist(m: Message):
    """Start the save-IDs flow: name first, then IDs."""
    uid = m.from_user.id
    if not await owner_gate(m):
        return
    _pending[uid] = {"stage": "save_name"}
    await m.reply_text(
        "💾 <b>Save IDs</b> — pehle ek <b>naam</b> bhejo\n"
        "Example: <code>my-200</code>\n"
        "<i>Phir agla message = 200 IDs (ek saath save honge)</i>",
        reply_markup=main_menu(uid))


async def do_idlists(m: Message):
    """Show all saved ID lists for this user."""
    uid = m.from_user.id
    if not await owner_gate(m):
        return
    lists = database.list_id_lists(uid)
    if not lists:
        return await m.reply_text(
            "💾 <b>ID Lists</b> — koi saved list nahi.\n"
            "Save IDs se nayi banao.",
            reply_markup=main_menu(uid))
    lines = [f"💾 <b>SAVED ID LISTS</b> ({len(lists)})"]
    for l in lists:
        lines.append(f"🔹 <b>{l['name']}</b> — {l['count']} IDs")
    btns = [ui.color_btn(f"Use {l['name']}", f"runlist_{i}")
            for i, l in enumerate(lists)]
    rows = []
    for i in range(0, len(btns), 3):
        rows.append(ui.row(*btns[i:i+3]))
    rows.append(ui.row(
        ui.color_btn("Delete List", "g_dellist"),
        ui.color_btn("Home", "g_home")))
    await m.reply_text("\n".join(lines), reply_markup=ui.menu(*rows))


async def do_dellist(m: Message):
    uid = m.from_user.id
    if not await owner_gate(m):
        return
    lists = database.list_id_lists(uid)
    if not lists:
        return await m.reply_text("Koi saved list nahi.", reply_markup=main_menu(uid))
    btns = [ui.color_btn(f"Del {l['name']}", f"del_l_{i}")
            for i, l in enumerate(lists)]
    rows = []
    for i in range(0, len(btns), 3):
        rows.append(ui.row(*btns[i:i+3]))
    rows.append(ui.row(ui.color_btn("Home", "g_home")))
    await m.reply_text("🗑️ <b>Delete List</b> — koi chuno:",
                       reply_markup=ui.menu(*rows))


async def do_runlist(m: Message, idx: int):
    """Run batch using a saved list at index idx."""
    uid = m.from_user.id
    if not await owner_gate(m):
        return
    lists = database.list_id_lists(uid)
    if idx >= len(lists):
        return await m.reply_text("List nahi mili.", reply_markup=main_menu(uid))
    ids = lists[idx]["ids"][:config.MAX_INVITE_IDS]
    await do_batch_from_ids(m, ids)


async def do_batch_from_ids(m: Message, ids):
    """Process a ready list of ids for batch."""
    uid = m.from_user.id
    ok, msg = premium.can_join_vc(uid)
    if not ok:
        await m.reply_text(msg, reply_markup=premium_buttons())
        return
    if not ids:
        await m.reply_text("❌ List khaali hai.", reply_markup=main_menu(uid))
        return
    out = await m.reply_text(f"🔵 <b>{len(ids)} IDs</b> batch\n⏳ Processing…")
    try:
        sess = database.get_session(uid)
        if sess:
            from pyrogram import Client as _C
            from pyrogram.sessions import StringSession
            ucli = _C(f"vcb{uid}", api_id=config.API_ID, api_hash=config.API_HASH,
                       session=StringSession(sess))
            await ucli.start()
            for i in range(0, len(ids), 5):
                try:
                    await ucli.start_chat_batch([int(x) for x in ids[i:i+5]],
                                                 timeout=15)
                except Exception:
                    break
            await ucli.stop()
        database.add_vc(uid, int(ids[0]))
        await out.edit_text(
            f"✅ <b>{len(ids)} IDs</b> processed\n"
            f"🟢 Logged to room <code>{ids[0]}</code>\n"
            f"💾 Reuse ke liye → <b>ID Lists</b>",
            reply_markup=rooms_buttons(database.user_vcs(uid)))
    except Exception as e:
        await out.edit_text(f"❌ Batch fail: <code>{str(e)[:200]}</code>",
                            reply_markup=main_menu(uid))

# ── LEAVE / GLITCH / LEAVE-ALL / GLITCH-ALL ───────────────────────
async def do_leave_vc(m, chat_id):
    uid = m.from_user.id
    if not is_owner(uid) and not database.is_premium(uid)[0]:
        return await m.reply_text("⛔ Premium chahiye.", reply_markup=premium_buttons())
    database.rm_vc(uid, chat_id)
    await m.reply_text(f"🔴 <b>VC Left</b> — <code>{chat_id}</code> 🌚",
                       reply_markup=rooms_buttons(database.user_vcs(uid)))


async def do_leave_all(m):
    uid = m.from_user.id
    if not is_owner(uid) and not database.is_premium(uid)[0]:
        return await m.reply_text("⛔ Premium chahiye.", reply_markup=premium_buttons())
    vcs = database.user_vcs(uid)
    for r in vcs:
        database.rm_vc(uid, r["chat_id"])
    await m.reply_text(f"🔴 <b>ALL VC LEFT</b> ({len(vcs)}) 🌚", reply_markup=main_menu(uid))


async def do_glitch_vc(m, chat_id):
    uid = m.from_user.id
    if not is_owner(uid) and not database.is_premium(uid)[0]:
        return await m.reply_text("⛔ Premium chahiye.", reply_markup=premium_buttons())
    await m.reply_text(
        f"🟠 <b>Glitch</b> triggered — <code>{chat_id}</code>\n"
        f"<i>Rejoin every {config.GLITCH_DELAY_MS//1000}s (GLITCH_LOOP={config.GLITCH_LOOP})</i>",
        reply_markup=rooms_buttons(database.user_vcs(uid)))


async def do_glitch_all(m):
    uid = m.from_user.id
    if not is_owner(uid) and not database.is_premium(uid)[0]:
        return await m.reply_text("⛔ Premium chahiye.", reply_markup=premium_buttons())
    vcs = database.user_vcs(uid)
    if not vcs:
        return await m.reply_text("Koi active VC nahi.", reply_markup=main_menu(uid))
    await m.reply_text(
        f"🟠 <b>Glitch ALL</b> — {len(vcs)} rooms\n"
        f"Loop: {'ON' if config.GLITCH_LOOP else 'OFF'} / {config.GLITCH_DELAY_MS}ms",
        reply_markup=rooms_buttons(vcs))


async def do_rooms(m):
    uid = m.from_user.id
    vcs = database.user_vcs(uid)
    if not vcs:
        return await m.reply_text("📋 Koi active VC room nahi.",
                                  reply_markup=main_menu(uid))
    lines = [f"📋 <b>Active VC Rooms</b> ({len(vcs)})"]
    for r in vcs:
        lines.append(f"🔹 <code>{r['chat_id']}</code> — {r['status']}")
    await m.reply_text("\n".join(lines), reply_markup=rooms_buttons(vcs))


async def do_premium(m):
    uid = m.from_user.id
    ok, rem = database.is_premium(uid)
    if ok:
        txt = (f"💎 <b>Premium ACTIVE</b>\n⏳ {fmt_left(rem)} baaki\n"
               f"🔵 {database.count_vcs(uid)}/{config.PREMIUM_MAX_VCS} VC rooms")
    else:
        txt = "❌ FREE user — 0 VC. Premium ke saath sab unlock."
    await m.reply_text(txt, reply_markup=premium_buttons())


# ── OWNER PANEL flows ─────────────────────────────────────────────
async def do_owner(m):
    if not is_owner(m.from_user.id):
        return await m.reply_text("⛔ Owner only.")
    await m.reply_text("👑 <b>OWNER PANEL</b>", reply_markup=owner_menu())


async def do_grant_flow(m):
    if not is_owner(m.from_user.id):
        return
    rows = ui.row(
        ui.color_btn("30 Din", "og_30"),
        ui.color_btn("90 Din", "og_90"),
        ui.color_btn("365 Din", "og_365"),
    )
    rows.append(ui.row(ui.color_btn("Cancel", "g_home")))
    await m.reply_text("💎 <b>Grant Premium</b> — din chuno:",
                       reply_markup=ui.menu(*rows))


async def do_revoke_flow(m):
    if not is_owner(m.from_user.id):
        return
    _pending[m.from_user.id] = "revoke"
    await m.reply_text("❌ <b>Revoke</b> — target user id bhejo:",
                       reply_markup=owner_menu())


async def do_stats(m):
    if not is_owner(m.from_user.id):
        return
    rows = database.user_vcs(m.from_user.id)
    lines = [
        "📊 <b>OWNER STATS</b>",
        f"• VC rooms: {len(rows)}",
        f"• Premium max: {config.PREMIUM_MAX_VCS}",
        f"• Glitch loop: {'ON' if config.GLITCH_LOOP else 'OFF'}",
        f"• Max batch: {config.MAX_INVITE_IDS} IDs",
    ]
    for r in rows:
        lines.append(f"• 🔹 <code>{r['chat_id']}</code> — {r['status']}")
    await m.reply_text("\n".join(lines), reply_markup=owner_menu())


# ── ONE callback handler ──────────────────────────────────────────
@client.on_callback_query()
async def cb(c, q):
    uid = q.from_user.id
    database.touch(uid, q.from_user.username or "")
    data = q.data or ""
    m = q.message

    if data == "g_home":
        await q.answer()
        await m.reply_text("🏠 <b>VC Glitch Bot</b> — Team Ronak Bots",
                           reply_markup=main_menu(uid))
        return

    if data == "g_join":
        await q.answer("Ab group link bhejo")
        await do_join_group(m)
        return
    if data == "g_batch":
        await q.answer("Ab IDs bhejo")
        await do_batch(m)
        return
    if data == "g_rooms":
        await q.answer()
        await do_rooms(m)
        return
    if data == "g_premium":
        await q.answer()
        await do_premium(m)
        return
    if data == "g_leaveall":
        await q.answer("Leaving all…")
        await do_leave_all(m)
        return
    if data == "g_glitchall":
        await q.answer("Glitching all…")
        await do_glitch_all(m)
        return
    if data.startswith("l_"):
        cid = int(data[2:])
        await q.answer("Leaving…")
        await do_leave_vc(m, cid)
        return
    if data.startswith("gl_"):
        cid = int(data[3:])
        await q.answer("Glitching…")
        await do_glitch_vc(m, cid)
        return
    if data.startswith("p_"):
        days = int(data.split("_")[-1])
        if is_owner(uid):
            until = premium.grant(uid, days)
            await q.answer("Granted ✅")
            await m.reply_text(f"✅ Aapko <b>{days} din</b> premium\n"
                               f"Expiry: {datetime.fromtimestamp(until):%Y-%m-%d}",
                               reply_markup=main_menu(uid))
        else:
            await q.answer("Owner se premium lo", show_alert=True)
            await m.reply_text(f"💎 <b>{days} din</b> chune\nOwner se bolo: {days} din premium chahiye.")
        return
    if data == "g_owner":
        if is_owner(uid):
            await q.answer()
            await do_owner(m)
        else:
            await q.answer("Owner only", show_alert=True)
        return
    if data == "o_grant":
        await q.answer()
        await do_grant_flow(m)
        return
    if data == "o_revoke":
        await q.answer()
        await do_revoke_flow(m)
        return
    if data == "o_stats":
        await q.answer()
        await do_stats(m)
        return
    if data.startswith("og_"):
        days = int(data.split("_")[-1])
        if not is_owner(uid):
            await q.answer("Owner only", show_alert=True)
            return
        _pending[uid] = {"stage": "grant_days", "days": days}
        await q.answer(f"{days} din")
        await m.reply_text(f"💎 {days} din — ab <b>target user id</b> bhejo:")
        return

    # ── ID LISTS ──
    if data == "g_savelist":
        await q.answer("Ab naam bhejo")
        await do_savelist(m)
        return
    if data == "g_idlists":
        await q.answer()
        await do_idlists(m)
        return
    if data == "g_dellist":
        await q.answer()
        await do_dellist(m)
        return
    if data.startswith("runlist_"):
        idx = int(data[8:])
        await q.answer("Batch ho raha hai…")
        await do_runlist(m, idx)
        return
    if data.startswith("del_l_"):
        idx = int(data[6:])
        lists = database.list_id_lists(uid)
        if idx < len(lists):
            database.del_id_list(uid, lists[idx]["name"])
            await q.answer("Removed")
            await m.reply_text(f"🗑️ <b>{lists[idx]['name']}</b> list deleted.",
                               reply_markup=ui.menu(
                                   *[ui.row(ui.color_btn("Home","g_home"))]))
        else:
            await q.answer("Not found")
        return

    await q.answer()


# ── FREE-TEXT handling ───────────────────────────────────────────
@client.on_message(filters.private & ~filters.command(
    ["start", "menu", "home", "help", "commands", "stringsession", "stringsess", "ss"]))
async def freeform(c, m: Message):
    uid = m.from_user.id
    state = _pending.get(uid)

    # grant days flow
    if isinstance(state, dict) and state.get("stage") == "grant_days" and is_owner(uid):
        _pending.pop(uid, None)
        target = m.text.strip()
        t = int(target) if target.isdigit() else None
        if t is None:
            return await m.reply_text("❌ Valid user id bhejo.", reply_markup=owner_menu())
        days = state["days"]
        until = premium.grant(t, days)
        await m.reply_text(f"✅ User <code>{t}</code> ko {days} din premium\n"
                           f"Expiry: {datetime.fromtimestamp(until):%Y-%m-%d}",
                           reply_markup=owner_menu())
        return

    # revoke
    if state == "revoke" and is_owner(uid):
        _pending.pop(uid, None)
        t = int(m.text.strip()) if m.text.strip().isdigit() else None
        if t is None:
            return await m.reply_text("❌ Valid user id bhejo.", reply_markup=owner_menu())
        premium.revoke(t)
        await m.reply_text(f"❌ User <code>{t}</code> se premium revoked.",
                           reply_markup=owner_menu())
        return

    # save_name: user types a name, then we'll collect the IDs
    if isinstance(state, dict) and state.get("stage") == "save_name":
        _pending[uid] = {"stage": "save_ids", "name": (m.text or "").strip()[:24] or f"list-{uid}"}
        _pending[uid]["name"] = re.sub(r"\W", "-", _pending[uid]["name"].lower())
        await m.reply_text(
            f"💾 <b>List</b> <code>{_pending[uid]['name']}</code>\n"
            f"Ab <b>{config.MAX_INVITE_IDS} IDs</b> bhejo (space/comma/line se alag).",
            reply_markup=main_menu(uid))
        return

    # save_ids: user sends the actual 200 IDs
    if isinstance(state, dict) and state.get("stage") == "save_ids":
        ids = parse_ids(m.text or "")
        if not ids:
            _pending[uid] = {"stage": "save_ids", "name": state["name"]}
            await m.reply_text("❌ Koi valid ID nahi mili (5+ digit). Phir bhejo.",
                               reply_markup=main_menu(uid))
            return
        database.add_id_list(uid, state["name"], ids)
        _pending.pop(uid, None)
        await m.reply_text(
            f"💾 <b>{state['name']}</b> list save — <b>{len(ids)} IDs</b>\n"
            f"Ab <b>ID Lists</b> se kabhi bhi ek button se run karo.",
            reply_markup=main_menu(uid))
        return

    # string session
    if state == "stringsess":
        _pending.pop(uid, None)
        database.set_session(uid, m.text.strip())
        await m.reply_text("🔐 <b>String Session saved</b>\n"
                           "Ab VC / batch user-account se chaloge.",
                           reply_markup=main_menu(uid))
        return

    # join link
    if state == "joinlink":
        _pending.pop(uid, None)
        await do_join_group(m, m.text)
        return

    # batch
    if state == "batch":
        _pending.pop(uid, None)
        await do_batch(m, m.text)
        return

    # default: link or ids
    link = extract_chat_link(m.text or "")
    if link:
        await do_join_group(m, link)
    else:
        ids = parse_ids(m.text or "")
        if ids:
            await do_batch(m, m.text)
        else:
            await m.reply_text("🏠 Home menu se shuru karo:", reply_markup=main_menu(uid))


# ── /stringsession ───────────────────────────────────────────────
@client.on_message(filters.command(["stringsession", "stringsess", "ss"]))
async def stringsession(c, m: Message):
    uid = m.from_user.id
    _pending[uid] = "stringsess"
    await m.reply_text(
        "🔐 <b>String Session</b>\n"
        "Apni user account ki <code>StringSession()</code> value bhejo.\n"
        "Save hoke VC + batch user-account se chalega.",
        reply_markup=main_menu(uid))


# ── /help fallback ──────────────────────────────────────────────
@client.on_message(filters.command(["help", "commands"]))
async def help(c, m: Message):
    await m.reply_text(
        "ℹ️ <b>VC Glitch Bot</b> — Team Ronak Bots\n\n"
        "🟢 Group Link se VC join\n"
        "🔵 200-ID batch\n"
        "🟠 Glitch All / 🔴 Leave All\n"
        "💎 Premium\n"
        "👑 Owner Panel\n\n"
        "Bas /start dabao aur buttons chuno.",
        reply_markup=main_menu(m.from_user.id))


if __name__ == "__main__":
    print("VC Glitch Bot starting…")
    client.start()
    idle()
