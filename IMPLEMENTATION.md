# Native HighLevel implementation blueprint

## Configuration and ownership
Client supplies administrator access to a client-owned GHL location, Meta business/page/forms, Google Workspace, Zoom, Apollo, RingCentral, DocuSign, ClickUp, Make and legacy Sheets/Calendly. Record actual user IDs, pipeline/stage IDs, OAuth scopes and field IDs in a client-owned configuration register. Use least privilege; never store secrets in this repository. Establish timezone, business hours, industry taxonomy, consent rules, suppression lists, routing capacity, and ownership rules before enabling workflows.

## Workflow build sheet
| ID | Native trigger / integration | Actions | Guard and acceptance |
|---|---|---|---|
| W01 | Facebook Lead Form Submitted | Map form fields; capture Meta IDs/UTMs where available; upsert contact; create opportunity; assign sales pod | Confirm attribution against actual Meta test lead; no duplicate opportunity; flag unavailable attribution rather than inventing it |
| W02 | Eligible new contact | Industry branch, client-provided nurture email, delay, follow-up | Migration hold absent; valid permission; not suppressed; stop on reply/booked/won/lost/unsubscribe; one active enrollment |
| W03 | Discovery calendar booking | Assign closer, Google calendar sync, Zoom link, confirmations and reminders | Confirm timezone, conflicts, cancellation and reschedule behavior; no duplicate reminders |
| W04 | Appointment status no-show | Send approved rebooking link, notify setter, update follow-up | Once per appointment; stop on rebook or opt-out |
| W05 | Appointment attended / qualified | Assign closer, preserve setter and closer custom fields, notify and create task | Setter immutable after handoff unless authorized correction; audit trail |
| W06 | Agreement stage | Human-approved DocuSign envelope using client template via connector/API | Unique opportunity+agreement version; avoid repeat envelope on retry |
| W07 | Verified DocuSign completion | Mark won; stop nurture; create ClickUp onboarding task | Verify envelope and opportunity association; only completed status; unique task key |
| W08 | Apollo/RingCentral activity | Normalize provider event; resolve contact; log call or SMS activity | Provider event ID dedup, direction/time/status, quarantine ambiguous contacts; no resend |
| W09 | Closed lost or opt-out | Stop applicable sequences, update suppression, reason capture | Test negative paths, prevent re-enrollment |

## External activity logging
Keep Apollo and RingCentral initially to avoid disrupting sales and established numbers. Validate Apollo export/webhook/API availability with actual subscription; do not assume call events exist. If unavailable, use approved export or supported integration with a documented refresh cadence. RingCentral supports message-store notifications; validate inbound and outbound history access and webhook authenticity. Log external calls using the supported HighLevel conversations outbound-call API after testing contact association. For SMS, validate supported inbound/outbound conversation-provider behavior for the client account; if external SMS cannot be represented accurately, log a note/activity with provider ID, direction, timestamp and delivery status instead of issuing a send-message request. Never use a sending endpoint merely to log a historical message. Compare consolidation into HighLevel calling after a pilot measuring costs, number portability, deliverability, compliance and sales adoption.

## Migration and cutover SOP
1. Inventory existing Make triggers, schedules, pending delayed sends, contact identifiers, opt-outs, last send and next scheduled step. Export encrypted snapshots and record a high-water mark. Map fields and identify ambiguous identity matches; do not auto-merge conflicts.
2. Create GHL fields and pipeline. Keep nurture disabled. Import a small canary batch with migration hold; preserve consent and suppression explicitly. Reconcile source rows to imported, merged, rejected and quarantined counts; reconcile opportunity stage and attribution.
3. Import remaining leads on hold. Run shadow event capture with no new outbound messages. Keep legacy Make as sole sending authority until changeover; preserve stable source event IDs and a durable ledger of messages already sent.
4. Agree a cutover window; pause legacy send workflows, drain or reconcile pending jobs and in-flight sends, capture final delta, reconcile counts, and verify there is no second active sender. Switch routing and enable GHL workflows only for approved eligible cohorts with correct sequence position. Canary test before full enablement.
5. Monitor lead intake, duplicates, errors, suppressed contacts, appointment counts and sending logs. Rollback: disable GHL outbound first, reconcile events and sent messages, then resume legacy with updated checkpoints. Do not blindly replay sends. Preserve all new lead records.

## Production reliability and acceptance
Native workflows first. If middleware is required, use client-owned Make/Zapier or a narrowly scoped service with authenticated webhooks, provider-scoped event IDs, persistent deduplication, retry with backoff for transient errors, dead-letter/manual review, redacted logs and reconciliation. For ambiguous write timeout, reconcile before retrying. Production metrics: unique leads by cohort, booked and attended unique leads and appointment counts separately, show rate, conversion to won, setter booked/attended and closer won, attribution coverage and unknown bucket. Validate date ranges and denominators. No claim of live integration until acceptance tests pass.

## Proposed milestones (subject to attached scope and account access)
| Business days | Milestone | Amount |
|---|---|---:|
| 1–3 | Discovery, field mapping, pipeline, pods, Meta intake, migration dry run | $600 |
| 4–7 | Nurture, calendars, activity integrations, agreements, tasks and reports | $900 |
| 8–10 | Migration cutover, UAT, SOP, recorded walkthrough and training | $500 |
Total $2,000; 14 days post-launch defect support included in proposed scope. Start date must be confirmed by freelancer; 10 business days assumes access, timely copy/templates and client sign-off. No guarantee that every requested provider supports native activity sync. Subscription, API usage, carrier registration, calling/SMS/email, connector fees and ad spend are client-paid. New feature requests outside confirmed Phase 1 are separate. Attached technical scope was not provided in this conversation, so review it before committing.

## Official reference starting points
- HighLevel contact upsert: https://marketplace.gohighlevel.com/docs/ghl/contacts/upsert-contact/index.html
- Opportunity upsert: https://marketplace.gohighlevel.com/docs/ghl/opportunities/upsert-opportunity/
- External outbound calls: https://marketplace.gohighlevel.com/docs/ghl/conversations/add-an-outbound-message/
- Conversation providers: https://marketplace.gohighlevel.com/docs/marketplace-modules/ConversationProviders/
- Meta lead forms: https://help.gohighlevel.com/support/solutions/articles/48001157632-facebook-integration-step-by-step
- Round robin: https://help.gohighlevel.com/support/solutions/articles/155000002044/
- RingCentral notifications: https://developers.ringcentral.com/guide/messaging/sms/receiving-sms-mms
