"""The API and the bulk download spell headers differently; both must map onto one schema."""
import pytest

from cfpb_pipeline.transform import CANONICAL, MissingColumnsError, map_columns, normalise

BULK_HEADERS = ["Date received", "Product", "Sub-product", "Issue", "Sub-issue", "Company public response",
                "Company", "State", "ZIP code", "Tags", "Submitted via", "Date sent to company",
                "Company response to consumer", "Timely response?", "Complaint ID"]


@pytest.mark.parametrize("raw, expected", [
    ("Timely response?", "timely_response"),
    ("Sub-product", "sub_product"),
    ("  ZIP code ", "zip_code"),
    ("Company response to consumer", "company_response_to_consumer"),
])
def test_normalise(raw, expected):
    assert normalise(raw) == expected


def test_bulk_headers_map_to_themselves():
    renames = map_columns(BULK_HEADERS)
    assert all(src == dst for src, dst in renames.items())


def test_api_style_headers_are_mapped():
    api_headers = ["date_received", "product", "sub_product", "issue", "sub_issue", "company_public_response",
                   "company", "state", "zip_code", "tags", "submitted_via", "date_sent_to_company",
                   "company_response", "timely", "complaint_id", "complaint_what_happened"]
    renames = map_columns(api_headers)
    assert renames["timely"] == "Timely response?"
    assert renames["company_response"] == "Company response to consumer"
    assert "complaint_what_happened" not in renames          # extra columns are ignored
    assert set(renames.values()) == set(CANONICAL.values())


def test_missing_column_fails_loudly():
    with pytest.raises(MissingColumnsError, match="Timely response"):
        map_columns([h for h in BULK_HEADERS if h != "Timely response?"])