# Security

## Deployment

Run the web server on loopback for local use. Core Compose publishes port 5001 on `127.0.0.1`. For remote access, configure a deliberate private binding, TLS, and authentication or place the server behind an authenticated reverse proxy. If TLS terminates at the proxy, start SpiderFoot with `--public-origin https://scanner.example` using the exact browser-facing scheme, host, and port. Forwarded headers do not set this policy.

State-changing requests require a matching browser origin or an explicit request header from the bundled CLI. With `--public-origin` set, browsers that send same-origin fetch metadata with a missing or null `Origin` must also reach SpiderFoot with the configured public host and port. Preserve `Host` through the proxy for this fallback. If the proxy rewrites `Host`, browser requests must send a matching `Origin`. The CLI header works alongside any configured server authentication and is not itself a credential.

The application reads web credentials from the `passwd` file in its data directory. Restrict permissions on that file and on SQLite data, backups, logs, and settings exports. Configuration export is intended for administrators and may contain API credentials. Treat the CLI query feature as an administrative read interface.

XLSX exports preserve event strings as text. If you open a CSV export in spreadsheet software, import its fields as text so the spreadsheet retains the original event data.

Outbound HTTPS verifies certificates by default. Global settings include an explicit compatibility option for modules that request unverified TLS. Enable it only for a controlled deployment with a documented requirement. Use network segmentation and egress controls to protect internal services and metadata endpoints when processing external data. The scanner can intentionally work with internal targets, so its deployment network defines the reachable boundary.

## Reporting

Use the fork's private security advisory reporting channel when available. Include the affected revision, deployment context, and a description of the affected component. Keep real credentials and investigation data out of reports and fixtures.
