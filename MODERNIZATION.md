# SpiderFoot modernization

The fork starts from upstream commit `0f815a20`, 138 commits after v4.0. The runtime, core test, and browser profiles retain the pip installation workflow and use hash-locked dependency files.

## Dependency changes

| Change | Reason and compatibility impact |
| --- | --- |
| cryptography 51.0.1 and pyOpenSSL 26.5.1 | Replaces the vulnerable certificate stack. The parser retains its OpenSSL text representation and reads expiry from the certificate's UTC timestamp. |
| lxml 6.2.1 and Soup Sieve 4.1.5 | Resolves the reported XML and CSS-selector advisories. The Python 3.12–3.14 Linux test environments installed wheels. |
| pypdf 6.21.4 and python-docx 1.2.0 | Moves PDF metadata parsing to the maintained reader and uses an installable Office library release. |
| python-whois 0.9.6 | Replaces the source-only baseline candidate with a wheel. The module continues using the same top-level lookup API. Live providers require separate service validation. |
| Dropped ipaddr and pygexf | Active address and graph paths use the standard library, netaddr, and NetworkX. |
| pytest 9.2.0 | Replaces the affected development pin. The wheel-only suite includes compatible pytest plugins and remains installable separately from the legacy linter collection. |

## Refresh the locks

Use uv 0.13.15 from the repository root. Review proposed versions, install the locks on each target interpreter, and audit the resulting profiles before accepting a refresh.

```sh
uv pip compile --no-build --universal --python-version 3.12 --generate-hashes requirements.txt -o requirements.lock
uv pip compile --no-build --universal --python-version 3.12 --generate-hashes -c requirements.lock test/requirements-suite.txt -o test/requirements-suite.lock
uv pip compile --no-build --universal --python-version 3.12 --generate-hashes -c requirements.lock test/acceptance/requirements.txt -o test/acceptance/requirements.lock
```

The original Python 3.14 test baseline stopped before collection because the declared dependencies did not install from wheels. An intermediate run on the modernized stack exposed 17 failures caused by a missing public suffix fixture or DNS and HTTP calls made with external networking disabled. The locked core profile now seeds its own suffix cache and mocks the DNS and HTTP assertions. The core suite uses disposable SQLite, log, and cache directories.

The shutdown diagnosis also found two worker leaks. Starting a pool twice replaced the references to its first workers, and a scan with no usable modules could exit before its pool reached the usual shutdown path. Both paths now stop their workers.

On Linux, CPython 3.12, 3.13, and 3.14 each passed 1,587 core tests with 34 existing skips. The locked runtime, core suite, and browser dependency profiles each returned zero known vulnerabilities in the Python advisory audit. Headless Chromium verified the home, new scan, and settings pages, then completed a scan with a reserved target and a local module and verified its JSON, CSV, and XLSX exports.

## Frontend asset provenance

The six top-level vendored scripts were matched byte-for-byte to their npm packages before remediation. The advisory lookup flagged Bootstrap 3.4.1 for CVE-2024-6485 and CVE-2025-1647. The served Bootstrap JavaScript now comes from Debian's fixed `libjs-bootstrap_3.4.1+dfsg-6_all.deb`. Its package SHA-256 is `dacafd3beff19e49bcc797cde6e87fe748658eead796f2a9dd41e220d29c764a`. The copied script SHA-256 is `24b7b1d5c5b54d4a44a460bf669b759c9c29ecedca1da996d1fcf1adfcd4cd8c`. Keep the Debian redistribution notices with the asset. [Debian package](https://packages.debian.org/trixie/all/libjs-bootstrap/download) · [CVE-2024-6485](https://security-tracker.debian.org/tracker/CVE-2024-6485) · [CVE-2025-1647](https://security-tracker.debian.org/tracker/CVE-2025-1647)

## Release checks still open

- GitHub-hosted Linux and macOS jobs, CodeQL, and Gitleaks require verification on the repository. The local runner uses Linux.
- The Robot browser suite and module integration suite require offline fixtures before they can be part of the release gate. The legacy suites include live-service cases.
- The built container images and the optional tools in the full image require a dedicated build, inventory, and audit. Several optional sources still use upstream refs or package ranges.
- Review nested and bundled JavaScript and plan the longer-term migration from Bootstrap 3. Preserve the Debian backport when refreshing the vendor assets.
- Exercise a sanitized database copy from an actual earlier installation. A synthetic database written with the base revision was verified for scan history, configuration, a stored log record, and SQLite integrity.
- Validate authorization and settings redaction for remote or multi-user deployments. The current UI and CLI share the same administrative privileges.

The dependency and application changes are available for validation. These release checks are required before operational use.
