from doxxx.core.formatter import CSV_HEADER, PHONE_CSV_HEADER, into_csv, into_json
from doxxx.core.result import Result


def test_get_result_output_formats():
    res = Result.available(username="alice", site_name="ExampleSite", category="Cat")
    res2 = Result.available(username="bob", site_name="ExampleSite", category="Cat")

    out_console = res.get_console_output()
    assert "Not Found" in out_console
    assert "ExampleSite" in out_console
    assert "alice" in out_console

    out_json = into_json([res])
    assert '"username": "alice"' in out_json
    assert '"site_name": "ExampleSite"' in out_json

    # Test CSV output with header included(Default behavior)
    out_csv = into_csv([res])
    assert "alice" in out_csv
    assert "ExampleSite" in out_csv

    # Test CSV output with header excluded
    out_csv_no_header = into_csv([res], include_header=False)
    assert "alice" in out_csv_no_header
    assert "ExampleSite" in out_csv_no_header
    assert out_csv_no_header.count(CSV_HEADER) == 0

    # Test CSV output with multiple results and header included
    first = into_csv([res], include_header=True)
    second = into_csv([res2], include_header=False)

    full = first + "\n" + second
    
    assert full.count(CSV_HEADER) == 1
    assert "alice" in full
    assert "bob" in full


def test_into_csv_uses_phone_header_for_phone_only_results():
    phone_res = Result.taken(
        username="+12125550143",
        site_name="Numberinfo",
        category="Info",
        is_phone=True,
    )
    out = into_csv([phone_res], include_header=True)
    first_line = out.splitlines()[0]
    assert first_line == PHONE_CSV_HEADER
    assert first_line.startswith("phone,")
