import html

from pyrogram import filters

from Nexa import keyboards, ui
from Nexa.bot import bot
from Nexa.core.account_status import check_many
from Nexa.core.clients import drop_client, get_client
from Nexa.core.logger import logger
from Nexa.core.session_manager import digits, remove_session_file, session_name
from Nexa.database.users import get_or_create_user, users_db


async def _show_list(query, title: str):
    user_id = query.from_user.id
    user = await get_or_create_user(user_id)
    phones = user.get("accounts", []) if user else []

    if not phones:
        return await ui.show(
            query,
            "<b>No accounts yet.</b>\n\nAdd an account to start advertising.",
            keyboards.accounts_empty(),
        )

    statuses = await check_many(user_id, phones)
    text = f"<b>{title}</b>\n\n"
    for i, (phone, ok) in enumerate(zip(phones, statuses), start=1):
        text += f"{i}. <code>{html.escape(phone)}</code> — {'Active ✅' if ok else 'Inactive ❌'}\n"
    text += "\nTap an account to delete it."
    await ui.show(query, text, keyboards.accounts_list(phones, digits))


@bot.on_callback_query(filters.regex("^view_accounts$"))
async def view_accounts(client, query):
    await query.answer()
    await _show_list(query, "HOSTED ACCOUNTS")


@bot.on_callback_query(filters.regex("^delete_accounts$"))
async def delete_accounts_menu(client, query):
    await query.answer()
    await _show_list(query, "DELETE ACCOUNTS")


@bot.on_callback_query(filters.regex(r"^delask_(\d+)$"))
async def delete_confirm(client, query):
    await query.answer()
    number = query.data.split("_", 1)[1]
    await ui.show(
        query,
        f"Delete <code>+{number}</code>?\n\n"
        "The session is logged out from Telegram and removed from the bot.",
        keyboards.delete_confirm(number),
    )


@bot.on_callback_query(filters.regex(r"^deldo_(\d+)$"))
async def delete_account(client, query):
    await query.answer()
    user_id = query.from_user.id
    phone = "+" + query.data.split("_", 1)[1]
    name = session_name(user_id, phone)

    # revoke the login on Telegram's side too (also removes the session file)
    try:
        tg = await get_client(name)
        if await tg.is_user_authorized():
            await tg.log_out()
    except Exception as e:
        logger.warning("log_out failed for %s: %s", name, e)
    await drop_client(name)
    remove_session_file(user_id, phone)

    await users_db.update_one(
        {"_id": user_id},
        {
            "$pull": {"accounts": {"$in": [phone, digits(phone)]}},
            "$unset": {f"account_status.{digits(phone)}": ""},
        },
    )
    await ui.show(query, f"✅ <code>{phone}</code> removed.", keyboards.back_markup("view_accounts"))
