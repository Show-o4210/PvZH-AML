# core_utils.py
from typing import Any
from contextlib import contextmanager

@contextmanager
def signal_blocker(*widgets):
    """
    上下文管理器：安全地阻塞和恢复 UI 组件的信号，防止互相触发陷入死循环。
    用法: 
        with signal_blocker(self.cb_attack, self.cb_health):
            self.cb_attack.setChecked(True)
    """
    states = []
    try:
        for widget in widgets:
            if widget is not None:
                states.append((widget, widget.blockSignals(True)))
        yield
    finally:
        for widget, blocked in reversed(states):
            widget.blockSignals(blocked)

def safe_get(data: dict, *keys, default: Any = None) -> Any:
    """
    深层字典的安全提取器。
    用法: val = safe_get(data, 'Counters', 'Counters', 0, 'Value', default=1)
    """
    val = data
    try:
        for key in keys:
            val = val[key]
        return val if val is not None else default
    except (KeyError, IndexError, TypeError):
        return default

def same_json(left, right):
    """Object order is irrelevant, list order and scalar types are significant."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_json(v, right[k]) for k, v in left.items())
    if isinstance(left, list):
        return len(left) == len(right) and all(same_json(a, b) for a, b in zip(left, right))
    return left == right


def checked_values(previous, checkboxes):
    """Keep order, unknown entries and duplicates unless explicitly unchecked."""
    values = [key for key in previous or [] if key not in checkboxes or checkboxes[key].isChecked()]
    values.extend(key for key, cb in checkboxes.items() if cb.isChecked() and key not in values)
    return values
