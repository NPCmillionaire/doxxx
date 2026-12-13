import types

from doxxx.core.helpers import ScanConfig, load_phone_categories
from doxxx.core.result import Result


def test_phone_result_exports_phone_key():
    r = Result.taken(username="+12125550143", site_name="Numberinfo", is_phone=True)
    data = r.to_dict()
    assert data["phone"] == "+12125550143"
    assert "username" not in data
    assert data["status"] == "Registered"


def test_run_phone_module_batch_marks_results_as_phone():
    from doxxx.core.phone_orchestrator import run_phone_module_batch

    mod = types.ModuleType("stubsite")
    mod.__file__ = "/path/to/phone_scan/stubcat/stubsite.py"

    async def validate_stubsite(phone):
        return Result.taken()

    setattr(mod, "validate_stubsite", validate_stubsite)

    results = run_phone_module_batch([mod], "+12125550143", ScanConfig(show_all=True))
    assert len(results) == 1
    assert results[0].is_phone is True
    assert results[0].is_email is False
    assert results[0].username == "+12125550143"
    assert results[0].category == "Phone"


def test_phone_categories_load_from_phone_scan():
    cats = load_phone_categories()
    assert all("phone_scan" in str(p) for p in cats.values())


def test_phone_result_csv_debug_and_skipped_reason():
    r = Result.taken(
        username="+12125550143",
        site_name="Numberinfo",
        category="Info",
        is_phone=True,
    )
    csv_line = r.to_csv()
    assert "Numberinfo" in csv_line
    assert "Registered" in csv_line
    assert 'is_phone: "True"' in r.debug()

    skipped = Result.skipped(is_phone=True)
    assert "SMS" in skipped.get_reason()
