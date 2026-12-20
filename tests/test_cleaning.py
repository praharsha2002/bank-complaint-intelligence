"""Business rules of the CF-3 cleaning SQL, each tested on a handful of hand-made complaints."""
import pandas as pd
from conftest import load_raw, raw_row

from cfpb_pipeline.transform import clean


def run_clean(duck, rows, window=("2021-01-01", "2026-12-31")):
    load_raw(duck, rows)
    clean(duck, "raw", *window)
    return {r["complaint_id"]: r for r in duck.execute("SELECT * FROM delta").df().to_dict("records")}


def test_2023_product_renames_map_to_one_group(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", product="Credit card or prepaid card"),
        raw_row(complaint_id="2", product="Credit card"),
        raw_row(complaint_id="3", product="Credit reporting, credit repair services, or other personal consumer reports"),
        raw_row(complaint_id="4", product="Credit reporting or other personal consumer reports"),
        raw_row(complaint_id="5", product="Mortgage"),
    ])
    assert out[1]["product_group"] == out[2]["product_group"] == "Credit or prepaid card"
    assert out[3]["product_group"] == out[4]["product_group"] == "Credit reporting"
    assert out[5]["product_group"] == "Mortgage"                      # unmapped products keep their name


def test_company_groups_and_flags(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", company="CAPITAL ONE FINANCIAL CORPORATION"),
        raw_row(complaint_id="2", company="EQUIFAX, INC."),
        raw_row(complaint_id="3", company="SYNCHRONY FINANCIAL"),
    ])
    assert (out[1]["company_group"], out[1]["is_peer_bank"], out[1]["is_credit_bureau"]) == ("Capital One", True, False)
    assert (out[2]["company_group"], out[2]["is_peer_bank"], out[2]["is_credit_bureau"]) == ("Credit bureau", False, True)
    assert (out[3]["company_group"], out[3]["is_peer_bank"], out[3]["is_credit_bureau"]) == ("Other", False, False)


def test_tampa_bay_needs_florida_and_a_tampa_zip_prefix(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", state="FL", zip_code="33612"),
        raw_row(complaint_id="2", state="FL", zip_code="336XX"),          # masked ZIP still counts
        raw_row(complaint_id="3", state="FL", zip_code="33101"),          # Miami
        raw_row(complaint_id="4", state="GA", zip_code="33612"),          # right prefix, wrong state
    ])
    assert [out[i]["is_tampa_bay"] for i in (1, 2, 3, 4)] == [True, True, False, False]
    assert out[2]["zip3"] == "336"


def test_negative_days_to_company_are_blanked_not_dropped(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", date_received="2026-03-10", date_sent_to_company="2026-03-12"),
        raw_row(complaint_id="2", date_received="2026-03-10", date_sent_to_company="2026-03-08"),
    ])
    assert out[1]["days_to_company"] == 2
    assert pd.isna(out[2]["days_to_company"])          # blanked (NULL) ...
    assert len(out) == 2                               # ... but the complaint is still kept


def test_relief_and_closed_flags(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", company_response_to_consumer="Closed with monetary relief"),
        raw_row(complaint_id="2", company_response_to_consumer="Closed with non-monetary relief"),
        raw_row(complaint_id="3", company_response_to_consumer="Closed with explanation"),
        raw_row(complaint_id="4", company_response_to_consumer="In progress"),
    ])
    assert [(out[i]["is_closed"], out[i]["got_relief"], out[i]["got_monetary_relief"]) for i in (1, 2, 3, 4)] == [
        (True, True, True), (True, True, False), (True, False, False), (False, False, False)]


def test_both_date_formats_are_parsed(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", date_received="2026-03-10"),
        raw_row(complaint_id="2", date_received="03/10/2026"),
    ])
    assert str(out[1]["received_date"])[:10] == str(out[2]["received_date"])[:10] == "2026-03-10"


def test_rows_outside_the_window_are_excluded(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", date_received="2020-12-31"),
        raw_row(complaint_id="2", date_received="2021-01-01"),
    ])
    assert list(out) == [2]


def test_tags_flags(duck):
    out = run_clean(duck, [
        raw_row(complaint_id="1", tags="Older American, Servicemember"),
        raw_row(complaint_id="2", tags=""),
    ])
    assert (out[1]["is_older_american"], out[1]["is_servicemember"]) == (True, True)
    assert (out[2]["is_older_american"], out[2]["is_servicemember"]) == (False, False)


def test_duplicate_complaints_are_kept_once(duck):
    out = run_clean(duck, [raw_row(complaint_id="7"), raw_row(complaint_id="7")])
    assert list(out) == [7]