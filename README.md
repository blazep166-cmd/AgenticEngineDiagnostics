
# Agentic AI for Accessible Vehicle Diagnostics and Maintenance Assistance — V4

A personal vehicle assistance prototype for nontechnical owners. No language model or generative AI is used.

## Workflow

1. Diagnostic agent: reads owner-provided information, selects actions, looks up OBD-II codes, compares supplied sensor readings against the reference dataset, updates competing hypotheses, and escalates unresolved cases. Missing information is skipped, not fabricated. Detailed fault evaluation is limited to cooling and lubrication incidents.
2. Research agent: after the owner authorizes a search, queries Google Places Text Search (New) for relevant repair providers and, where necessary, towing services; filters operational listings by category; deduplicates and ranks directory results; broadens searches when too few results are returned; replans when a provider is rejected.
3. Service coordination agent: selects a service category and transport recommendation, carries diagnostic evidence forward, prepares an appointment request using the owner's preferred time, and permits local export after approval. No provider is contacted and no appointment is booked.

The separate monitoring demonstration uses synthetic telemetry and technician records. It retrieves simulated evidence without user intervention. Live provider search is disabled for simulation cases.

## Run locally

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Configure live provider search (optional)

In a Google Cloud project, enable Places API (New), configure billing and create an appropriately restricted API key. Use a server-side environment variable `GOOGLE_MAPS_API_KEY` or enter the following in Streamlit Community Cloud's app secrets:

```toml
GOOGLE_MAPS_API_KEY = "your_key_here"
```

Never put the real key in GitHub, client-side code, or a committed secrets file. The directory requests may incur charges. Review Google's current API documentation, pricing, display, attribution and data-use requirements before production use. The app sends only the entered city/state or ZIP and service category to the directory. It does not transmit the complaint, contact details or diagnostic evidence. Without a key or when the directory fails, the owner can use the manual search link and prepare a local request.

## Verification

```sh
python -m unittest -v test_agent test_owner test_research
```

The 20 backend tests cover monitoring, owner evidence, escalation, directory filtering/ranking, fallback queries, rejection/replanning, API failure and request approval. Directory tests use mock responses, not live businesses. Live API and full Streamlit UI have not been verified in the build environment.

## Limitations

Diagnostic thresholds and evidence weights are illustrative, not calibrated or manufacturer-validated. Reference data is not chronological vehicle telemetry; units are inferred. Real service capability, location distance, hours, costs and appointment availability are not verified by directory listings. Rankings are heuristic, not a guarantee of repair quality. No real vehicle control, physical inspection, booking or message sending is performed. The owner must confirm arrangements with a professional.
