"""Uzum BTP Attendance Bot — ishga tushirish nuqtasi."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import config
from database.database import close_db, init_db, session_factory
from handlers import attendance, breaks, common, employee, fallback, reports, staff, superadmin
from middlewares import DbSessionMiddleware, MenuResetMiddleware, UserMiddleware
from utils.i18n import variants
from scheduler.tasks import setup_scheduler, sync_job, tick


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config.validate()
    await init_db()

    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    menu_keys = ("a_btn_pending", "a_btn_employees", "a_btn_btp", "a_btn_btp_admins", "a_btn_breaks",
                 "a_btn_leaves", "a_btn_reports", "a_btn_correct", "a_btn_settings", "a_btn_sheets",
                 "btn_settings", "btn_checkin", "btn_checkout", "btn_break", "btn_report", "btn_schedule",
                 "btn_leave")
    # Outer middleware: filtrlar ishlashidan oldin sessiya va rol aniqlanadi
    for observer in (dp.message, dp.callback_query):
        observer.outer_middleware(DbSessionMiddleware(session_factory))
        observer.outer_middleware(UserMiddleware())
    dp.message.outer_middleware(MenuResetMiddleware({v for k in menu_keys for v in variants(k)}))

    # Tartib muhim: fallback eng oxirida
    dp.include_routers(common.router, superadmin.router, staff.router, reports.router, breaks.router,
                       employee.router, attendance.router, fallback.router)

    scheduler = setup_scheduler(bot)
    scheduler.start()
    # Qayta ishga tushganda: ochiq smenalar, eslatmalar va sinxronizatsiya navbati darhol tiklanadi
    startup_tasks = {asyncio.create_task(tick(bot)), asyncio.create_task(sync_job())}

    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        for task in startup_tasks:
            task.cancel()
        scheduler.shutdown(wait=False)
        await bot.session.close()
        await close_db()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
