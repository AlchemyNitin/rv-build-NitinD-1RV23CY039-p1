from pathlib import Path
import pytest
from triage import run_triage, load_and_clean

DATA_PATH = Path(__file__).resolve().parent.parent / "p1_delivery_attempts.csv"


@pytest.fixture(scope="module")
def triage_df():
    return run_triage(DATA_PATH).set_index("shipment_id")


def test_total_undelivered_count(triage_df):
    # 36 unique shipments minus 10 cleanly delivered = 26
    assert len(triage_df) == 26


def test_delivered_shipments_excluded(triage_df):
    delivered = [
        "SF1002", "SF1006", "SF1012", "SF1015", "SF1016",
        "SF1019", "SF1020", "SF1022", "SF1023", "SF2003",
    ]
    for sid in delivered:
        assert sid not in triage_df.index


def test_exact_duplicate_deduplicated(triage_df):
    assert triage_df.loc["SF1001", "attempt_count"] == 1
    assert triage_df.loc["SF1001", "decision"] == "retry tomorrow"


def test_retry_limit_and_exhaustion(triage_df):
    assert triage_df.loc["SF1004", "decision"] == "retry tomorrow"
    assert triage_df.loc["SF1007", "decision"] == "retry tomorrow"
    assert triage_df.loc["SF2001", "attempt_count"] == 4
    assert triage_df.loc["SF2001", "decision"] == "return to seller"


def test_delivered_then_failed_escalated(triage_df):
    assert triage_df.loc["SF2002", "decision"] == "escalate to support"


def test_unknown_outcome_escalated(triage_df):
    assert triage_df.loc["SF2006", "decision"] == "escalate to support"
    assert "LOST_IN_TRANSIT" in triage_df.loc["SF2006", "reason"]


def test_malformed_outcome_normalized(triage_df):
    assert triage_df.loc["SF2004", "latest_outcome"] == "CUSTOMER_UNREACHABLE"
    assert triage_df.loc["SF2004", "decision"] == "retry tomorrow"


def test_missing_hub_marked_unknown(triage_df):
    assert triage_df.loc["SF2005", "hub"] == "UNKNOWN"
    assert triage_df.loc["SF2005", "decision"] == "escalate to support"


def test_damaged_overrides_refused(triage_df):
    assert triage_df.loc["SF1017", "decision"] == "escalate to support"


def test_latest_hub_used_for_multi_hub_shipments(triage_df):
    assert triage_df.loc["SF1004", "hub"] == "BLR-WHFD"
    assert triage_df.loc["SF1010", "hub"] == "PNQ-HADP"
    assert triage_df.loc["SF1017", "hub"] == "BLR-WHFD"
    assert triage_df.loc["SF1025", "hub"] == "PNQ-HADP"


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_and_clean("non_existent_file.csv")