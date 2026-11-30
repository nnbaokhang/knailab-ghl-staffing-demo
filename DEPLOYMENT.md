# Lightsail deployment

This is a synthetic data demonstration. Never enter real contact data. It sends no external messages.

## Prepare

1. Confirm `crm-demo.knailab.com` resolves to the Lightsail public IP and ports 80/443 reach the existing Caddy service.
2. On the server, inspect `docker ps`, `docker network ls`, `docker compose ls`, the existing Caddy configuration and its Docker mounts. Identify the live Caddy configuration file and validate its current state before editing. Preserve existing site blocks.
3. Clone this repository to `/opt/knailab-ghl-staffing-demo` and run `cd /opt/knailab-ghl-staffing-demo`.
4. Create `.env` locally from `.env.example`. Set `DEMO_PASSWORD` to a unique, long random value. Never commit `.env` or print the password in logs.
5. Run `python3 -m unittest -v` and `docker compose config --quiet`, then `docker compose up -d --build`. This compose project only manages `staffing-demo`; it publishes port 18080 on the host loopback interface. Check that port is unused first.

## Existing Caddy proxy

Add this site block to the existing Caddy configuration, retaining every other block:

```caddyfile
crm-demo.knailab.com {
    reverse_proxy 127.0.0.1:18080
}
```

If Caddy runs in Docker, host loopback is not necessarily reachable from its container. Use the existing Caddy network and route to the app container by its service name, or the established host gateway pattern; check the live network topology first. Do not replace or restart unrelated compose projects. Run `caddy validate --config /path/to/Caddyfile` using the live Caddy binary or `docker exec <caddy-container> caddy validate --config <mounted-path>` before `caddy reload` or the equivalent container exec reload command.

## Verify

- Without credentials, `https://crm-demo.knailab.com/api/state` returns 401. With credentials it returns 200 and JSON.
- A browser visit over HTTPS can load the dashboard and submit a synthetic lead without an origin rejection.
- Submit the same event ID twice: the second response has `duplicate: true`. Submit the same email with a new event ID: the lead count remains one.
- Restart only this service with `docker compose restart staffing-demo`; confirm the synthetic lead remains in `/api/state`.
- Confirm excessive requests return 429. The rate limit is per connecting IP and per Python process; when Caddy proxies requests, its IP may be shared among visitors. Tune `DEMO_RATE_LIMIT` as needed.
- Confirm Caddy has a valid certificate and HTTPS response. A database backup is a copy of the Docker volume's `demo.db` made with SQLite's backup API or while the service is stopped.

No real GHL integration is connected. Keep `.env` and SQLite data outside Git.
