# Knailab | Staffing Sales Automation Lab

Independent portfolio demonstration using synthetic data. Not a completed client engagement, a GHL snapshot, or a live integration. The local application illustrates the proposed business rules; the actual implementation should use native HighLevel wherever feasible.

## Run locally
Requires Python 3.10+; no dependencies or credentials.

```sh
python -m unittest -v
python app.py
```
Open http://127.0.0.1:8080. The database is created on first run. Stop the app and delete `demo.db` to reset. Use synthetic data only. For protected HTTPS deployment, see `DEPLOYMENT.md`.

## Five-minute demonstration
1. Select **Run simulation**. Capture a fictional hiring inquiry in **Capture a sample lead**.
2. Follow the single suggested action in **Selected opportunity**: book discovery, mark attended, send an agreement, then mark signed.
3. Review the pipeline, simulated follow-up actions, and separate setter and closer attribution below the lead.
4. Open **Advanced tools** to show the sample Sheets import dry run, duplicate prevention, and event history.
5. Select **Hold** when finished. All contacts, messages, meetings, and outcomes in this demonstration are synthetic.

## Files
- `crm.py`: transactional SQLite event processor, migration dry run, deduplication and simulated outbox.
- `app.py` / `index.html`: localhost API and browser dashboard.
- `test_crm.py`: five automated regression tests.
- `IMPLEMENTATION.md`: client-owned GHL configuration, integration boundaries, cutover and milestone plan.
- `SCREENING.md`: truthful answers to the client's questions.

## Limitations
All integration actions are simulations; no API calls, actual email sequences, Zoom meetings, documents, phone calls or SMS are created. No GHL tenant or attached technical scope was supplied. Email is the local contact key; real migration must reconcile normalized phone, provider ID and conflicting identities. Event IDs are local/global strings rather than provider-scoped signed IDs. Appointment metrics count unique leads ever booked/attended, not appointments; the demo uses a single sample appointment ID per lead. Out-of-order events, multi-opportunity accounts, queued retries, suppression synchronization and full delivery reconciliation need production-specific implementation and testing. The local outbox is a ledger, not a delivery worker. The HTTP demo supports Basic authentication and request rate limiting for a protected synthetic-data deployment. The native configuration plan is not an importable GHL snapshot. All UI data is synthetic.
