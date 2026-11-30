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
1. Leave workflows on hold; dry-run the sample Sheets CSV (2 new, 1 duplicate). Import and verify no nurture actions.
2. Enable simulated workflows. Load sample leads or create a new Meta lead with consent; verify campaign/ad set and round-robin sales pod.
3. Submit the same email again and confirm only one contact and one nurture action.
4. Book a discovery appointment, simulate an Apollo call and RingCentral SMS, then mark attended. Confirm setter and closer stay separately attributed.
5. Set stage to Agreement sent, then click signed. Verify Closed won and one ClickUp onboarding action.
6. Show funnel and per-pod reporting. Demonstrate unsubscribe and no-show on another lead.

## Files
- `crm.py`: transactional SQLite event processor, migration dry run, deduplication and simulated outbox.
- `app.py` / `index.html`: localhost API and browser dashboard.
- `test_crm.py`: five automated regression tests.
- `IMPLEMENTATION.md`: client-owned GHL configuration, integration boundaries, cutover and milestone plan.
- `SCREENING.md`: truthful answers to the client's questions.

## Limitations
All integration actions are simulations; no API calls, actual email sequences, Zoom meetings, documents, phone calls or SMS are created. No GHL tenant or attached technical scope was supplied. Email is the local contact key; real migration must reconcile normalized phone, provider ID and conflicting identities. Event IDs are local/global strings rather than provider-scoped signed IDs. Appointment metrics count unique leads ever booked/attended, not appointments; the demo uses a single sample appointment ID per lead. Out-of-order events, multi-opportunity accounts, queued retries, suppression synchronization and full delivery reconciliation need production-specific implementation and testing. The local outbox is a ledger, not a delivery worker. The HTTP demo supports Basic authentication and request rate limiting for a protected synthetic-data deployment. The native configuration plan is not an importable GHL snapshot. All UI data is synthetic.
