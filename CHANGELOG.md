# Changelog

## Unreleased

- Added hash-locked Python runtime, core test, and browser acceptance dependency profiles.
- Updated the TLS, XML, document, and test dependencies. Migrated PDF metadata extraction to pypdf and retained the certificate report format.
- Added Python 3.12–3.14 CI coverage, dependency auditing, CodeQL, and secret scanning. Reworked core tests to use isolated data and local fixtures.
- Limited the default Compose port publication to loopback, enabled outbound certificate checks by default, added a browser origin guard on state-changing endpoints, and set an explicit read-only mode for CLI SQL queries.
- Removed unsigned package installation and the downloaded Node.js setup script from the full Docker build recipe.
- Replaced the served Bootstrap JavaScript with Debian's security backport while retaining Bootstrap 3 integration.
- Exported event strings as literal XLSX text so spreadsheet readers preserve the original data.
- Fixed worker leaks when reusing a thread pool and when a scan exits before loading a usable module.
