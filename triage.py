from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = {
    "shipment_id",
    "attempted_at",
    "outcome",
    "hub",
    "payment_mode",
    "cod_amount",
}
RETRYABLE_OUTCOMES = {"CUSTOMER_UNREACHABLE", "ADDRESS_ISSUE"}
MAX_ATTEMPTS = 4  # 1 initial attempt + 3 retries


def load_and_clean(csv_path: str | Path) -> pd.DataFrame:
    """Load delivery attempts CSV and apply data hygiene rules."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")

    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    if df.empty:
        return df

    # Assumption 6: Drop exact duplicate rows before counting attempts (e.g., SF1001)
    df = df.drop_duplicates().copy()

    # Assumption 4: Normalize malformed outcome strings (e.g., SF2004)
    df["outcome"] = (
        df["outcome"]
        .astype(str)
        .str.strip()
        .str.upper()
        .str.replace(" ", "_", regex=False)
    )

    # Assumption 5: Replace missing/blank hub values with UNKNOWN (e.g., SF2005)
    df["hub"] = df["hub"].fillna("UNKNOWN").astype(str).str.strip()
    df.loc[df["hub"] == "", "hub"] = "UNKNOWN"

    # Parse timestamps for chronological sorting
    df["attempted_at"] = pd.to_datetime(df["attempted_at"], errors="coerce")
    return df


def evaluate_shipment(group: pd.DataFrame) -> dict | None:
    """Determine the next action and reason for a single shipment."""
    g = group.sort_values("attempted_at", kind="mergesort")
    shipment_id = str(g["shipment_id"].iloc[0])
    outcomes = g["outcome"].tolist()
    latest = g.iloc[-1]

    # Assumption 9: Use hub from the latest chronological attempt
    latest_hub = latest["hub"]
    latest_outcome = latest["outcome"]
    attempt_count = len(g)

    # Assumption 11: Keep payment fields for reference only (unused in decisions)
    base_record = {
        "shipment_id": shipment_id,
        "hub": latest_hub,
        "attempt_count": attempt_count,
        "latest_outcome": latest_outcome,
        "payment_mode": latest["payment_mode"],
        "cod_amount": latest["cod_amount"],
    }

    # Assumptions 10 & 2: Delivered checks
    if "DELIVERED" in outcomes:
        if latest_outcome == "DELIVERED":
            return None  # Exclude successfully delivered shipments
        return {
            **base_record,
            "decision": "escalate to support",
            "reason": f"Conflicting status: {latest_outcome} logged after DELIVERED",
        }

    # Assumption 7: DAMAGED takes priority over REFUSED (e.g., SF1017)
    if "DAMAGED" in outcomes:
        return {
            **base_record,
            "decision": "escalate to support",
            "reason": "Parcel reported DAMAGED",
        }

    # Standard rule: REFUSED -> return to seller
    if "REFUSED" in outcomes:
        return {
            **base_record,
            "decision": "return to seller",
            "reason": "Parcel REFUSED by customer",
        }

    # Assumption 3: Unknown outcomes -> escalate to support (e.g., SF2006)
    unknown_outcomes = [o for o in outcomes if o not in RETRYABLE_OUTCOMES]
    if unknown_outcomes:
        unique_unknown = ", ".join(dict.fromkeys(unknown_outcomes))
        return {
            **base_record,
            "decision": "escalate to support",
            "reason": f"Unknown outcome: {unique_unknown}",
        }

    # Assumptions 1 & 8: Retryable outcomes capped at 4 total attempts
    if attempt_count >= MAX_ATTEMPTS:
        return {
            **base_record,
            "decision": "return to seller",
            "reason": f"Max retry limit reached ({attempt_count}/{MAX_ATTEMPTS} attempts)",
        }

    remaining = MAX_ATTEMPTS - attempt_count
    plural = "retry" if remaining == 1 else "retries"
    return {
        **base_record,
        "decision": "retry tomorrow",
        "reason": f"Attempt {attempt_count}/{MAX_ATTEMPTS} ({latest_outcome}); {remaining} {plural} remaining",
    }


def run_triage(csv_path: str | Path) -> pd.DataFrame:
    """Run triage across all shipments and return a sorted DataFrame."""
    df = load_and_clean(csv_path)
    results = []
    for _, group in df.groupby("shipment_id", sort=True):
        record = evaluate_shipment(group)
        if record is not None:
            results.append(record)

    if not results:
        return pd.DataFrame(
            columns=[
                "shipment_id",
                "hub",
                "attempt_count",
                "latest_outcome",
                "decision",
                "reason",
                "payment_mode",
                "cod_amount",
            ]
        )

    return pd.DataFrame(results)[
        [
            "shipment_id",
            "hub",
            "attempt_count",
            "latest_outcome",
            "decision",
            "reason",
            "payment_mode",
            "cod_amount",
        ]
    ]