"""
Handlers اصلی بات تلگرام
اسکلت کامل جریان ثبت گزارش عملکرد کارگاه
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Optional

from aiogram import Router, F, Bot
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from bot.keyboards import (
    main_menu_kb, category_kb, location_kb, after_entry_kb,
    confirm_kb, close_confirm_kb, skip_kb, cancel_reply_kb, remove_kb,
)
from bot.messages import (
    WELCOME, HELP, MAIN_MENU, SELECT_CATEGORY, ENTER_QUANTITY,
    ENTER_LOCATION, ENTER_REMARK, ENTRY_SAVED, MANPOWER_INTRO,
    MANPOWER_ROLE_PROMPT, WORKER_INTRO, WORKER_NAMES_PROMPT,
    WORKER_ITEM_PROMPT, WORKER_QTY_PROMPT, WORKER_SAVED,
    DAILY_SUMMARY, CLOSE_CONFIRM, REPORT_CLOSED, PROGRESS_HEADER,
    PROGRESS_LINE, ERROR_INVALID_NUMBER, ERROR_GENERIC,
    STATUS_MAP, ROLE_FA, CATEGORY_FA, make_progress_bar, progress_icon,
)
from bot.states import WorkEntryStates, ManpowerStates, WorkerStates, ReportStates

logger = logging.getLogger(__name__)
router = Router(name="main")


# ─── Helpers ─────────────────────────────────────────────────

def today_fa() -> str:
    """تبدیل ساده تاریخ میلادی به نمایش شمسی‌گونه (در نسخه واقعی از jdatetime استفاده شود)"""
    d = date.today()
    # Placeholder — در پروداکشن: jdatetime.date.fromgregorian(date=d).strftime("%Y/%m/%d")
    return d.strftime("%Y/%m/%d")


def make_report_no(seq: int = 457) -> str:
    return f"EL/INS--{seq}"


# ─── Start & Menu ────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    # در نسخه واقعی: کاربر از دیتابیس خوانده/ساخته می‌شود
    full_name = message.from_user.full_name or "کاربر"
    role = "foreman"
    text = WELCOME.format(full_name=full_name, role_fa=ROLE_FA.get(role, role))
    await message.answer(text, reply_markup=main_menu_kb())


@router.message(Command("help"))
@router.callback_query(F.data == "action:help")
async def cmd_help(event: Message | CallbackQuery):
    target = event.message if isinstance(event, CallbackQuery) else event
    await target.answer(HELP)
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.callback_query(F.data == "action:main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    status_emoji, status_fa = STATUS_MAP["draft"]
    text = MAIN_MENU.format(
        date_fa=today_fa(),
        report_no=make_report_no(),
        status_emoji=status_emoji,
        status_fa=status_fa,
    )
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer()


# ─── ثبت کار ─────────────────────────────────────────────────

@router.callback_query(F.data == "action:add_work")
async def start_add_work(callback: CallbackQuery, state: FSMContext):
    await state.set_state(WorkEntryStates.choosing_category)
    await callback.message.edit_text(SELECT_CATEGORY, reply_markup=category_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("cat:"), StateFilter(WorkEntryStates.choosing_category))
async def category_chosen(callback: CallbackQuery, state: FSMContext):
    cat = callback.data.split(":")[1]
    await state.update_data(category=cat)
    # در نسخه واقعی: آیتم‌های کاتالوگ از DB خوانده می‌شوند
    # اینجا مستقیماً به ورود مقدار می‌رویم
    cat_fa = CATEGORY_FA.get(cat, cat)
    await state.set_state(WorkEntryStates.entering_quantity)
    await state.update_data(item_name=cat_fa, unit="M" if "cable" in cat or "tray" in cat or "tubing" in cat else "PCS")
    data = await state.get_data()
    text = ENTER_QUANTITY.format(
        item_name=data["item_name"],
        unit=data.get("unit", "PCS"),
    )
    await callback.message.edit_text(text)
    await callback.answer()


@router.message(StateFilter(WorkEntryStates.entering_quantity))
async def quantity_entered(message: Message, state: FSMContext):
    if message.text and message.text.strip() == "انصراف":
        await state.clear()
        await message.answer("لغو شد.", reply_markup=remove_kb())
        await message.answer("منوی اصلی:", reply_markup=main_menu_kb())
        return

    try:
        qty = float(message.text.strip().replace(",", ""))
        if qty < 0:
            raise ValueError
    except (ValueError, AttributeError):
        await message.answer(ERROR_INVALID_NUMBER)
        return

    await state.update_data(quantity=qty)
    await state.set_state(WorkEntryStates.entering_location)
    data = await state.get_data()
    text = ENTER_LOCATION.format(
        item_name=data["item_name"],
        qty=qty,
        unit=data.get("unit", ""),
    )
    await message.answer(text, reply_markup=location_kb())


@router.callback_query(F.data.startswith("loc:"), StateFilter(WorkEntryStates.entering_location))
async def location_chosen(callback: CallbackQuery, state: FSMContext):
    loc_code = callback.data.split(":")[1]
    loc_map = {
        "AREA_04": "AREA 04",
        "AREA_12": "AREA 12",
        "SUBSTATION": "سابستیشن",
        "DIESEL_GENERATOR": "دیزل ژنراتور",
        "HVAC": "HVAC-Cable Gallery",
        "OTHER": None,
    }
    location = loc_map.get(loc_code)

    if location is None:
        await state.update_data(location_pending=True)
        await callback.message.edit_text("محل را تایپ کنید:")
        await callback.answer()
        return

    await state.update_data(location=location)
    await state.set_state(WorkEntryStates.entering_remark)
    data = await state.get_data()
    await callback.message.edit_text(ENTER_REMARK, reply_markup=skip_kb())
    await callback.answer()


@router.message(StateFilter(WorkEntryStates.entering_location))
async def location_typed(message: Message, state: FSMContext):
    await state.update_data(location=message.text.strip())
    await state.set_state(WorkEntryStates.entering_remark)
    await message.answer(ENTER_REMARK, reply_markup=skip_kb())


@router.callback_query(F.data == "skip:remark", StateFilter(WorkEntryStates.entering_remark))
async def remark_skipped(callback: CallbackQuery, state: FSMContext):
    await _save_work_entry(callback.message, state, remark="—")
    await callback.answer()


@router.message(StateFilter(WorkEntryStates.entering_remark))
async def remark_entered(message: Message, state: FSMContext):
    await _save_work_entry(message, state, remark=message.text.strip())


async def _save_work_entry(target: Message, state: FSMContext, remark: str):
    data = await state.get_data()
    # در نسخه واقعی: ذخیره در دیتابیس
    logger.info("Work entry saved: %s", data)

    text = ENTRY_SAVED.format(
        item_name=data.get("item_name", "—"),
        qty=data.get("quantity", 0),
        unit=data.get("unit", ""),
        location=data.get("location", "—"),
        remark=remark or "—",
    )
    await state.clear()
    await target.answer(text, reply_markup=after_entry_kb())


# ─── آمار نفرات ──────────────────────────────────────────────

@router.callback_query(F.data == "action:manpower")
async def start_manpower(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ManpowerStates.entering_role_counts)
    await state.update_data(manpower={}, role_index=0)
    roles = ["ستادی", "سینی‌کار", "کانکشن‌کار", "مونتاژکار", "کمکی", "جوشکار"]
    await state.update_data(roles=roles)
    await callback.message.edit_text(MANPOWER_INTRO)
    await callback.message.answer(
        MANPOWER_ROLE_PROMPT.format(role_name=roles[0]),
        reply_markup=cancel_reply_kb(),
    )
    await callback.answer()


@router.message(StateFilter(ManpowerStates.entering_role_counts))
async def manpower_role_entered(message: Message, state: FSMContext):
    if message.text and message.text.strip() == "انصراف":
        await state.clear()
        await message.answer("لغو شد.", reply_markup=remove_kb())
        await message.answer("منوی اصلی:", reply_markup=main_menu_kb())
        return

    parts = message.text.strip().split()
    if len(parts) != 2:
        await message.answer("فرمت: <code>کل حاضر</code>\nمثال: <code>3 2</code>")
        return
    try:
        total, present = int(parts[0]), int(parts[1])
        if present > total or total < 0 or present < 0:
            raise ValueError
    except ValueError:
        await message.answer(ERROR_INVALID_NUMBER)
        return

    data = await state.get_data()
    roles = data["roles"]
    idx = data["role_index"]
    manpower = data.get("manpower", {})
    manpower[roles[idx]] = {"total": total, "present": present}
    idx += 1

    if idx >= len(roles):
        total_all = sum(v["total"] for v in manpower.values())
        present_all = sum(v["present"] for v in manpower.values())
        pct = round(present_all / total_all * 100) if total_all else 0
        await state.clear()
        await message.answer(
            f"✅ آمار نفرات ذخیره شد.\nحاضر: <b>{present_all}</b> از <b>{total_all}</b> ({pct}%)",
            reply_markup=remove_kb(),
        )
        await message.answer("منوی اصلی:", reply_markup=main_menu_kb())
        return

    await state.update_data(manpower=manpower, role_index=idx)
    await message.answer(MANPOWER_ROLE_PROMPT.format(role_name=roles[idx]))


# ─── عملکرد نفرات ────────────────────────────────────────────

@router.callback_query(F.data == "action:workers")
async def start_workers(callback: CallbackQuery, state: FSMContext):
    await state.set_state(WorkerStates.entering_names)
    await callback.message.edit_text(WORKER_INTRO)
    await callback.message.answer(WORKER_NAMES_PROMPT, reply_markup=cancel_reply_kb())
    await callback.answer()


@router.message(StateFilter(WorkerStates.entering_names))
async def worker_names_entered(message: Message, state: FSMContext):
    if message.text and message.text.strip() == "انصراف":
        await state.clear()
        await message.answer("لغو شد.", reply_markup=remove_kb())
        await message.answer("منوی اصلی:", reply_markup=main_menu_kb())
        return
    await state.update_data(names=message.text.strip())
    await state.set_state(WorkerStates.entering_item)
    await message.answer(WORKER_ITEM_PROMPT.format(names=message.text.strip()))


@router.message(StateFilter(WorkerStates.entering_item))
async def worker_item_entered(message: Message, state: FSMContext):
    await state.update_data(work_item=message.text.strip())
    await state.set_state(WorkerStates.entering_qty)
    await message.answer(WORKER_QTY_PROMPT)


@router.message(StateFilter(WorkerStates.entering_qty))
async def worker_qty_entered(message: Message, state: FSMContext):
    parts = message.text.strip().split()
    if len(parts) != 2:
        await message.answer("فرمت: <code>معقول واقعی</code>\nمثال: <code>50 40</code>")
        return
    try:
        reasonable, actual = float(parts[0]), float(parts[1])
    except ValueError:
        await message.answer(ERROR_INVALID_NUMBER)
        return

    data = await state.get_data()
    sat = round(actual / reasonable * 100, 1) if reasonable else 0
    text = WORKER_SAVED.format(
        names=data.get("names", "—"),
        item=data.get("work_item", "—"),
        actual=actual,
        reasonable=reasonable,
        satisfaction=sat,
    )
    await state.clear()
    await message.answer(text, reply_markup=remove_kb())
    await message.answer("منوی اصلی:", reply_markup=main_menu_kb())


# ─── خلاصه روز ───────────────────────────────────────────────

@router.callback_query(F.data == "action:summary")
async def show_summary(callback: CallbackQuery):
    # داده نمونه — در نسخه واقعی از DB خوانده می‌شود
    work_lines = "\n".join([
        "• سینی و لدر: <b>9 M</b>",
        "• نصب ساپورت: <b>31.44 KG</b>",
        "• پیش‌ساخت ساپورت: <b>31.44 KG</b>",
        "• فیکسچر روشنایی: <b>2 PCS</b>",
    ])
    status_emoji, status_fa = STATUS_MAP["draft"]
    text = DAILY_SUMMARY.format(
        date_fa=today_fa(),
        report_no=make_report_no(),
        status_emoji=status_emoji,
        status_fa=status_fa,
        work_lines=work_lines,
        present=13,
        total=29,
        presence_pct=45,
        satisfaction=72,
    )
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer()


# ─── پیشرفت پروژه ────────────────────────────────────────────

@router.callback_query(F.data == "action:progress")
async def show_progress(callback: CallbackQuery):
    # داده نمونه
    items = [
        ("سینی و لدر HDG", 8909, 11510, "M"),
        ("کاور سینی/لدر", 9728, 7000, "M"),
        ("نصب ساپورت", 31544, 22000, "KG"),
        ("پیش‌ساخت ساپورت", 28059, 22000, "KG"),
        ("فیکسچر روشنایی", 222, 500, "PCS"),
        ("کابل برق", 27179, 117672, "M"),
        ("کابل ابزار دقیق", 55684, 99386, "M"),
    ]
    lines = []
    for name, cum, total, unit in items:
        pct = round(cum / total * 100, 1) if total else 0
        remain = total - cum
        lines.append(PROGRESS_LINE.format(
            status_icon=progress_icon(pct),
            name=name,
            bar=make_progress_bar(pct),
            pct=pct,
            cum=f"{cum:,.0f}",
            total=f"{total:,.0f}",
            unit=unit,
            remain=f"{remain:,.0f}",
        ))
    text = PROGRESS_HEADER.format(date_fa=today_fa()) + "\n".join(lines)
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer()


# ─── بستن گزارش ──────────────────────────────────────────────

@router.callback_query(F.data == "action:close_report")
async def close_report_ask(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ReportStates.confirming_close)
    text = CLOSE_CONFIRM.format(date_fa=today_fa())
    await callback.message.edit_text(text, reply_markup=close_confirm_kb())
    await callback.answer()


@router.callback_query(F.data == "confirm:close_report", StateFilter(ReportStates.confirming_close))
async def close_report_confirm(callback: CallbackQuery, state: FSMContext):
    # در نسخه واقعی: وضعیت گزارش در DB به closed تغییر می‌کند
    await state.clear()
    text = REPORT_CLOSED.format(report_no=make_report_no(), date_fa=today_fa())
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer("گزارش بسته شد")
