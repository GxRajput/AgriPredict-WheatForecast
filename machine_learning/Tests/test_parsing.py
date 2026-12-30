"""Collector parsing tests using synthetic HTML fixtures (no network)."""
from Machine_Learning.Data_Collection.Web_Collectors.amis_collector import (
    hidden_fields, parse_number, parse_wheat_row, wheat_checkbox_name,
)

GOOD_HTML = """
<html><body><form>
<input type="hidden" name="__VIEWSTATE" value="abc123">
<input type="hidden" name="__EVENTVALIDATION" value="xyz">
<input type="checkbox" name="ctl00$cphPage$ListBox2$2" value="1" />
<table><tr><td colspan=7><h2>Grains</h2></td></tr>
<tr><td>&nbsp;<b>1&nbsp<a href='#'>Wheat</a></b></td><td>&nbsp; <a href="#">Graph</a></td>
<td>&nbsp;10500</td><td>&nbsp;11200</td><td>&nbsp;10850</td><td>&nbsp;440</td></tr>
<tr><td>&nbsp;2 Rice</td><td>Graph</td><td>27000</td><td>27000</td><td>27000</td><td>-</td></tr>
</table><span>Dated:08-09-2026</span></form></body></html>
"""

MISSING_ROWS = "<html><body><table><tr><td>Nothing here</td></tr></table></body></html>"


def test_hidden_fields_extracted():
    fields = hidden_fields(GOOD_HTML)
    assert fields["__VIEWSTATE"] == "abc123"
    assert "__EVENTVALIDATION" in fields


def test_wheat_checkbox_found():
    assert wheat_checkbox_name(GOOD_HTML) == "ctl00$cphPage$ListBox2$2"
    assert wheat_checkbox_name(MISSING_ROWS) is None


def test_parse_wheat_row_ok():
    dated, wheat = parse_wheat_row(GOOD_HTML)
    assert dated == "08-09-2026"
    assert wheat == {"min_price": 10500.0, "max_price": 11200.0, "modal_price": 10850.0, "quantity": 440.0}


def test_parse_wheat_row_missing_table():
    dated, wheat = parse_wheat_row(MISSING_ROWS)
    assert dated is None and wheat is None


def test_parse_wheat_row_dash_is_none():
    html = GOOD_HTML.replace("&nbsp;10500", "&nbsp;-").replace("&nbsp;11200", "&nbsp;-").replace("&nbsp;10850", "&nbsp;-")
    _, wheat = parse_wheat_row(html)
    assert wheat is not None and wheat["modal_price"] is None


def test_parse_number_variants():
    assert parse_number("&nbsp;10500") == 10500.0
    assert parse_number(" 1,250.5 ") == 1250.5
    assert parse_number("-") is None
    assert parse_number("abc") is None
