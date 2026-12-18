from datetime import datetime

from pyrogram import filters

from Nexa import keyboards, ui
from Nexa.bot import bot
from Nexa.database.users import get_or_create_user


@bot.on_callback_query(filters.regex("^detailed_report$"))
async def detailed_report_callback(client, query):
    await query.answer()
    user_id = query.from_user.id
    user = await get_or_create_user(user_id)

    accounts = user.get("accounts", [])
    status_map = user.get("account_status", {}) or {}
    inactive = sum(1 for v in status_map.values() if v == "inactive")
    active = max(len(accounts) - inactive, 0)

    text = (
        "🧾 <b>DETAILED REPORT</b>\n\n"
        f"Date: {datetime.now().strftime('%d/%m/%y')}\n"
        f"User ID: <code>{user_id}</code>\n\n"
        "<b>Broadcast</b>\n"
        f"• Sent: {int(user.get('messages_sent', 0))}\n"
        f"• Failed: {int(user.get('messages_failed', 0))}\n"
        f"• Rounds: {int(user.get('broadcast_completed', 0))}\n\n"
        "<b>Accounts</b>\n"
        f"• Total: {len(accounts)}\n"
        f"• Active: {active} 🟢\n"
        f"• Inactive: {inactive} 🔴\n\n"
        f"Interval: <code>{int(user.get('delay', 300))}s</code>"
    )
    await ui.show(query, text, keyboards.back_markup("analytics"))
