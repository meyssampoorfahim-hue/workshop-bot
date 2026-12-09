"""
FSM States برای جریان ثبت گزارش
"""

from aiogram.fsm.state import State, StatesGroup


class WorkEntryStates(StatesGroup):
    choosing_category = State()
    choosing_item = State()
    entering_quantity = State()
    entering_location = State()
    entering_remark = State()


class ManpowerStates(StatesGroup):
    entering_role_counts = State()   # برای هر نقش یکی‌یکی


class WorkerStates(StatesGroup):
    entering_names = State()
    entering_item = State()
    entering_qty = State()
    entering_location = State()


class ReportStates(StatesGroup):
    confirming_close = State()
