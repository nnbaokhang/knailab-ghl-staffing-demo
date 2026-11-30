# Lightsail deployment

This is a synthetic staffing CRM demonstration. It does not connect to HighLevel or send real email, SMS, calls, documents, or tasks. Never enter real contact data.

## Prerequisites

- Ubuntu Lightsail host with Docker Compose v2 and the existing Caddy container.
- DNS A record `crm-demo.knailab.com` pointing to `52.24.1.231` in the authoritative `knailab.com` DNS zone.
- Existing Docker network `budgetpalai_budgetpal`, shared with Caddy. The Compose file joins this network and also uses its own private default network.
- Host loopback port `18081` free. Port `18080` belongs to the separate voice demo.

Inspect first: `docker ps`, `docker network ls`, `docker compose ls`, `ss -ltn`, and the live Caddyfile and its mount in `docker inspect budgetpalai-caddy-1`. Preserve unrelated containers, site blocks, and volumes.

## Install

```sh
sudo install -d -o ubuntu -g ubuntu /opt/knailab-ghl-staffing-demo
git clone https://github.com/nnbaokhang/knailab-ghl-staffing-demo.git /opt/knailab-ghl-staffing-demo
cd /opt/knailab-ghl-staffing-demo
python3 -m unittest -v
umask 077
printf 'DEMO_USER=demo\nDEMO_PASSWORD=%s\nDEMO_RATE_LIMIT=60\n' "$(openssl rand -hex 32)" > .env
docker compose config --quiet
docker compose up -d --build
```

The password is generated on the host in ignored `.env`; keep it out of Git, logs, and screenshots. The app listens on `0.0.0.0:8080` inside its container, while Compose exposes only `127.0.0.1:18081` on the host. The named `demo-data` volume holds `/data/demo.db` across container restarts and image updates. The app refuses network listening without a password. Authentication covers the dashboard and API; rate limiting includes failed authentication attempts and uses Caddy's forwarded client IP when `DEMO_TRUST_PROXY=true`. Only enable that setting behind a trusted reverse proxy.

## Caddy

Append a dedicated block to the existing mounted Caddyfile. Keep all other blocks:

```caddyfile
crm-demo.knailab.com {
    encode gzip
    reverse_proxy staffing-demo:8080
}
```

The `staffing-demo` service name resolves on the external `budgetpalai_budgetpal` Docker network. Validate the live file **before** reloading:

```sh
docker exec budgetpalai-caddy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker exec budgetpalai-caddy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
```

If validation or reload fails, restore the backup of the Caddyfile and leave unrelated site blocks intact. Caddy handles HTTPS and sends the dashboard, API, and forwarded `Origin` header to the app. Compose sets `DEMO_ORIGIN=https://crm-demo.knailab.com` so browser POST requests from that site pass origin validation.

## Verify

1. Public `GET /` and `GET /api/state` return `401` without Basic authentication and `200` with the host-generated credentials.
2. From the authenticated page, submit a synthetic lead. The browser's HTTPS `Origin` must be accepted.
3. POST the same synthetic event ID twice. The second response must contain `"duplicate":true`. POST the same synthetic email under a new ID; the lead count must remain one.
4. Repeated bad passwords must return `429` at the configured limit. The response includes `Retry-After`.
5. Restart only this service with `docker compose restart staffing-demo`; the synthetic lead must remain in `/api/state`.
6. Verify HTTPS certificate validation with `curl -fsS https://crm-demo.knailab.com/` using credentials. Do not use `curl -k`.

Back up SQLite with its backup API or while the service is stopped. Do not copy a live database file without coordinating writes. Keep `.env` and the volume outside Git. To update, pull the intended commit in `/opt/knailab-ghl-staffing-demo`, rerun tests, and run `docker compose up -d --build` for this Compose project only.
