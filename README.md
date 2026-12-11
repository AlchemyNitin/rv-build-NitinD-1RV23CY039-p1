# Failed Delivery Triage (P1)

A lightweight local web application that reads `p1_delivery_attempts.csv`, applies deterministic triage rules, and displays the next action (**retry tomorrow**, **return to seller**, or **escalate to support**) for every undelivered shipment with a hub filter.

## Quick Start
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py