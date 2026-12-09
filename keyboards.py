"""
کیبوردهای Inline و Reply بات
"""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from bot.messages import CATEGORY_FA


# ─── منوی اصلی ───────────────────────────────────────────────

def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔧 ثبت کار امروز", callback_data="action:add_work"),
        InlineKeyboardButton(text="👷 آمار نفرات", callback_data="action:manpower"),
    )
    builder.row(
        InlineKeyboardButton(text="⭐ عملکرد نفرات", callback_data="action:workers"),
        InlineKeyboardButton(text="📊 خلاصه روز", callback_data="action:summary"),
    )
    builder.row(
        InlineKeyboardButton(text="📈 پیشرفت پروژه", callback_data="action:progress"),
        InlineKeyboardButton(text="🔒 بستن گزارش", callback_data="action:close_report"),
    )
    builder.row(
        InlineKeyboardButton(text="ℹ️ راهنما", callback_data="action:help"),
    )
    return builder.as_markup()


# ─── انتخاب دسته فعالیت ──────────────────────────────────────

def category_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    # دسته‌های پرکاربرد اول
    priority = [
        "tray_ladder", "tray_cover", "support_install", "support_prefab",
        "lighting_fixture", "cable_ele", "cable_inst", "gland_ele",
        "gland_inst", "tubing", "device_inst", "conduit", "earthing", "other",
    ]
    for cat in priority:
        label = CATEGORY_FA.get(cat, cat)
        builder.row(InlineKeyboardButton(text=label, callback_data=f"cat:{cat}"))
    builder.row(InlineKeyboardButton(text="◀️ بازگشت", callback_data="action:main"))
    return builder.as_markup()


def catalog_items_kb(items: list[dict]) -> InlineKeyboardMarkup:
    """items: [{'id': 1, 'code': 'TRAY-HDG', 'name_fa': '...'}]"""
    builder = InlineKeyboardBuilder()
    for item in items:
        text = f"{item['code']} — {item['name_fa']}"
        builder.row(InlineKeyboardButton(text=text, callback_data=f"item:{item['id']}"))
    builder.row(InlineKeyboardButton(text="◀️ بازگشت", callback_data="action:add_work"))
    return builder.as_markup()


# ─── محل‌های پرتکرار ─────────────────────────────────────────

def location_kb() -> InlineKeyboardMarkup:
    locations = [
        ("AREA 04", "loc:AREA_04"),
        ("AREA 12", "loc:AREA_12"),
        ("سابستیشن", "loc:SUBSTATION"),
        ("دیزل ژنراتور", "loc:DIESEL_GENERATOR"),
        ("HVAC / Cable Gallery", "loc:HVAC"),
        ("سایر (دستی بنویس)", "loc:OTHER"),
    ]
    builder = InlineKeyboardBuilder()
    for text, data in locations:
        builder.row(InlineKeyboardButton(text=text, callback_data=data))
    builder.row(InlineKeyboardButton(text="◀️ انصراف", callback_data="action:main"))
    return builder.as_markup()


# ─── تأیید / لغو ─────────────────────────────────────────────

def confirm_kb(yes_data: str, no_data: str = "action:main") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ تأیید", callback_data=yes_data),
        InlineKeyboardButton(text="❌ انصراف", callback_data=no_data),
    )
    return builder.as_markup()


def after_entry_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="➕ آیتم بعدی", callback_data="action:add_work"),
        InlineKeyboardButton(text="🏠 منوی اصلی", callback_data="action:main"),
    )
    return builder.as_markup()


def skip_kb(callback: str = "skip:remark") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⏭ رد کردن", callback_data=callback))
    builder.row(InlineKeyboardButton(text="❌ انصراف", callback_data="action:main"))
    return builder.as_markup()


# ─── بستن گزارش ──────────────────────────────────────────────

def close_confirm_kb() -> InlineKeyboardMarkup:
    return confirm_kb("confirm:close_report", "action:main")


# ─── Reply keyboard ساده (برای ورود عدد) ─────────────────────

def cancel_reply_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="انصراف"))
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()
