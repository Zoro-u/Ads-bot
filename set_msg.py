import html

from pyrogram import filters

from Nexa import keyboards, ui
from Nexa.bot import bot
from Nexa.core import state
from Nexa.database.users import get_ad_message, get_or_create_user, set_ad_message

PREVIEW_CHARS = 500


def _preview(text: str) -> str:
    clipped = text[:PREVIEW_CHARS] + ("…" if len(text) > PREVIEW_CHARS else "")
    return html.escape(clipped)


def _prompt(current) -> str:
    text = "✍️ <b>SET YOUR AD MESSAGE</b>\n\n<b>Current:</b>\n"
    text += f"<pre>{_preview(current)}</pre>\n" if current else "<i>No message set yet.</i>\n"
    text += (
        "\n• Keep it short and clear\n"
        "• Add a call to action\n"
        "• Avoid spammy wording\n\n"
        "<b>Send your new ad message now:</b>"
    )
    return text


@bot.on_callback_query(filters.regex("^set_msg$"))
async def set_message_ui(client, query):
    await query.answer()
    user_id = query.from_user.id
    await get_or_create_user(user_id)
    state.pending[user_id] = {"kind": "ad", "msg": query.message}
    await ui.show(query, _prompt(await get_ad_message(user_id)), keyboards.back_markup())


@bot.on_message(filters.private & filters.text & state.waiting_for("ad"), group=1)
async def receive_ad_message(client, message):
    user_id = message.from_user.id
    entry = state.pending.get(user_id)
    ad_text = (message.text or "").strip()

    if ad_text.startswith("/"):
        return
    try:
        await message.delete()  # keep the chat clean; the panel is edited instead
    except Exception:
        pass

    panel = entry["msg"]
    if not ad_text:
        return await ui.edit(panel, "⚠️ Ad message cannot be empty.\n\n" + _prompt(None), keyboards.back_markup())
    if len(ad_text) > 4096:
        return await ui.edit(
            panel, "⚠️ Too long. Keep it under 4096 characters.\n\n" + _prompt(None), keyboards.back_markup()
        )

    await set_ad_message(user_id, ad_text)
    state.pending.pop(user_id, None)
    await ui.edit(
        panel,
        "✅ <b>AD MESSAGE SAVED</b>\n\n"
        f"<pre>{_preview(ad_text)}</pre>\n"
        "Start your campaign from the dashboard.",
        keyboards.back_markup(),
    )
