from pathlib import Path
import streamlit as st
from triage import run_triage

DATA_PATH = Path(__file__).resolve().parent / "p1_delivery_attempts.csv"

st.set_page_config(page_title="Failed Delivery Triage", layout="wide")
st.title("Failed Delivery Triage")
st.caption("Next actions for all undelivered shipments based on delivery attempt logs.")

try:
    triage_df = run_triage(DATA_PATH)
except (FileNotFoundError, ValueError) as exc:
    st.error(f"Failed to load delivery data: {exc}")
    st.stop()

if triage_df.empty:
    st.info("No undelivered shipments require action.")
    st.stop()

# Hub filter (includes UNKNOWN for missing hubs like SF2005)
hubs = ["All"] + sorted(triage_df["hub"].unique().tolist())
selected_hub = st.selectbox("Filter by Hub", options=hubs)

filtered_df = (
    triage_df if selected_hub == "All" else triage_df[triage_df["hub"] == selected_hub]
)

# Summary metrics for the current view
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Shipments", len(filtered_df))
col2.metric("Retry Tomorrow", int((filtered_df["decision"] == "retry tomorrow").sum()))
col3.metric("Return to Seller", int((filtered_df["decision"] == "return to seller").sum()))
col4.metric("Escalate to Support", int((filtered_df["decision"] == "escalate to support").sum()))

# Main triage table
display_cols = [
    "shipment_id",
    "hub",
    "attempt_count",
    "latest_outcome",
    "decision",
    "reason",
    "payment_mode",
    "cod_amount",
]
st.dataframe(filtered_df[display_cols], use_container_width=True, hide_index=True)