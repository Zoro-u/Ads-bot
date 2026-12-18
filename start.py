from pyrogram import filters
from pyrogram.types import CallbackQuery

from config import DASHBOARD_IMAGE, MAX_ACCOUNTS, START_IMAGE
from Nexa import keyboards, ui
from Nexa.bot import bot
from Nexa.core import state
from Nexa.core.broadcast_engine import is_running
from Nexa.database.users import get_or_create_user
from Nexa.texts import DASHBOARD_TEXT, START_TEXT


@bot.on_message(filters.command("start") & filters.private)
async def start_cmd(client, message):
    # Screen 1: welcome photo. The command and any old panel are removed.
    await ui.open_panel(message, START_TEXT, keyboards.welcome(), image=START_IMAGE)


async def render_dashboard(query: CallbackQuery):
    """Draw the dashboard (screen 3) in place of the tapped message."""
    user_id = query.from_user.id
    user = await get_or_create_user(user_id)
    if not user:
        return await query.answer("❌ Could not load your data.", show_alert=True)

    running = bool(user.get("advertising") or is_running(user_id))
    text = DASHBOARD_TEXT.format(
        account_count=len(user.get("accounts", [])),
        max_accounts=MAX_ACCOUNTS,
        ad_status="Set ✅" if user.get("ad_message") else "Not set ⭕",
        delay=user.get("delay", 300),
        running_status="Running 🚀" if running else "Paused ⏸️",
    )
    await ui.show(query, text, keyboards.dashboard(running), image=DASHBOARD_IMAGE)


@bot.on_callback_query(filters.regex("^dashboard$"))
async def dashboard_callback(client, query: CallbackQuery):
    await query.answer()
    user_id = query.from_user.id

    # leave any half-finished input / login flow
    state.pending.pop(user_id, None)
    from Nexa.plugins.host_account import cleanup as cleanup_host

    await cleanup_host(user_id)
    await render_dashboard(query)


@bot.on_callback_query(filters.regex("^back$"))
async def back_callback(client, query: CallbackQuery):
    await query.answer()
    state.pending.pop(query.from_user.id, None)
    await ui.show(query, START_TEXT, keyboards.welcome(), image=START_IMAGE)
