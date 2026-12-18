from pyrogram import filters

from config import FORCE_JOIN_IMAGE, FORCE_JOIN_TARGETS, START_IMAGE
from Nexa import keyboards, ui
from Nexa.bot import bot
from Nexa.core.forcejoin import clear_cache, missing_targets
from Nexa.texts import FORCE_JOIN_TEXT, START_TEXT


# Screen 2: "Access denied" photo. Runs before every other handler (group -1).
@bot.on_message(filters.private & filters.incoming, group=-1)
async def gate_message(client, message):
    if not FORCE_JOIN_TARGETS or not message.from_user:
        return
    if not await missing_targets(client, message.from_user.id):
        return
    await ui.open_panel(message, FORCE_JOIN_TEXT, keyboards.gate(), image=FORCE_JOIN_IMAGE)
    message.stop_propagation()


@bot.on_callback_query(group=-1)
async def gate_callback(client, query):
    if not FORCE_JOIN_TARGETS or query.data == "fj_retry":
        return
    if not await missing_targets(client, query.from_user.id):
        return
    await query.answer("Join the required chats first.", show_alert=True)
    await ui.show(query, FORCE_JOIN_TEXT, keyboards.gate(), image=FORCE_JOIN_IMAGE)
    query.stop_propagation()


@bot.on_callback_query(filters.regex("^fj_retry$"))
async def retry_callback(client, query):
    clear_cache(query.from_user.id)
    if await missing_targets(client, query.from_user.id, fresh=True):
        return await query.answer("❌ You haven't joined everything yet.", show_alert=True)
    await query.answer("✅ Access granted!")
    await ui.show(query, START_TEXT, keyboards.welcome(), image=START_IMAGE)
