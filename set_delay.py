from pyrogram import filters

from config import MAX_DELAY, MIN_DELAY
from Nexa import keyboards, ui
from Nexa.bot import bot
from Nexa.core import state
from Nexa.core.broadcast_engine import set_user_delay
from Nexa.database.users import get_or_create_user, set_delay


def get_mode(delay: int) -> str:
    if delay <= 300:
        return "Aggressive 🔴"
    if delay <= 600:
        return "Safe & Balanced 🟡"
    return "Conservative 🟢"


def _updated_text(delay: int) -> str:
    return (
        "✅ <b>CYCLE INTERVAL UPDATED</b>\n\n"
        f"New interval: <b>{delay} seconds</b>\n"
        f"Mode: <b>{get_mode(delay)}</b>"
    )


def _prompt(current: int, note: str = "") -> str:
    return (
        f"{note}"
        "⏱ <b>SET BROADCAST CYCLE INTERVAL</b>\n\n"
        f"Current: <b>{current} seconds</b>\n\n"
        "• 300s — Aggressive (5 min) 🔴\n"
        "• 600s — Safe &amp; Balanced (10 min) 🟡\n"
        "• 1200s — Conservative (20 min) 🟢\n\n"
        f"Or send a number of seconds ({MIN_DELAY}–{MAX_DELAY}).\n"
        "Very short intervals put your accounts at risk."
    )


@bot.on_callback_query(filters.regex("^set_delay$"))
async def set_delay_ui(client, query):
    await query.answer()
    user_id = query.from_user.id
    user = await get_or_create_user(user_id)
    current = user.get("delay", 300) if user else 300
    state.pending[user_id] = {"kind": "delay", "msg": query.message}
    await ui.show(query, _prompt(current), keyboards.delay_presets())


@bot.on_callback_query(filters.regex(r"^delay_(\d+)$"))
async def preset_delay(client, query):
    await query.answer()
    user_id = query.from_user.id
    delay = int(query.data.split("_")[1])

    await set_delay(user_id, delay)
    set_user_delay(user_id, delay)
    state.pending.pop(user_id, None)
    await ui.show(query, _updated_text(delay), keyboards.back_markup())


@bot.on_message(filters.private & filters.text & state.waiting_for("delay"), group=2)
async def custom_delay(client, message):
    user_id = message.from_user.id
    entry = state.pending.get(user_id)
    raw = (message.text or "").strip()

    if raw.startswith("/"):
        return
    try:
        await message.delete()
    except Exception:
        pass

    panel = entry["msg"]
    user = await get_or_create_user(user_id)
    current = user.get("delay", 300) if user else 300

    if not raw.isdigit():
        return await ui.edit(panel, _prompt(current, "⚠️ Send a valid number of seconds.\n\n"), keyboards.delay_presets())
    delay = int(raw)
    if delay < MIN_DELAY:
        return await ui.edit(panel, _prompt(current, f"⚠️ Minimum is {MIN_DELAY} seconds.\n\n"), keyboards.delay_presets())
    if delay > MAX_DELAY:
        return await ui.edit(panel, _prompt(current, f"⚠️ Maximum is {MAX_DELAY} seconds.\n\n"), keyboards.delay_presets())

    await set_delay(user_id, delay)
    set_user_delay(user_id, delay)
    state.pending.pop(user_id, None)
    await ui.edit(panel, _updated_text(delay), keyboards.back_markup())
