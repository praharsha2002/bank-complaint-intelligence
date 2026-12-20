"""A reconciliation check passes only when expected and actual are exactly equal."""
from cfpb_pipeline.reconcile import INGEST_CHECK, LAYER_CHECKS, CheckResult


def test_equal_counts_pass():
    assert CheckResult("silver = fact", 18_101_749, 18_101_749).passed


def test_any_difference_fails():
    assert not CheckResult("silver = fact", 18_101_749, 18_101_748).passed


def test_every_layer_is_covered():
    names = " ".join(name for name, *_ in LAYER_CHECKS)
    for layer in ("silver", "fact", "gold", "snapshot"):
        assert layer in names
    assert "ingest" in INGEST_CHECK[0]