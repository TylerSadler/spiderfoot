# Tests

Install the hash-locked core test profile in a fresh virtual environment.

```sh
python -m pip install --require-hashes --only-binary=:all: -r test/requirements-suite.lock
./test/run
```

Run from the repository root. The runner executes the unit and core integration suites with temporary database, cache, and log directories. Python networking is restricted to loopback, including in Python subprocesses. Pass additional pytest arguments to `./test/run` to select a subset or change reporting.

## Legacy integration and browser acceptance

The legacy module integration suite in `test/integration/modules` and the Robot suite in `test/acceptance` include public service and DNS cases. Automated execution requires replacement fixtures and local services. The browser profile is installable from `test/acceptance/requirements.lock`. It requires a browser and driver.

Use the core integration tests to verify loopback web startup and shutdown, the CLI, and state-changing request protection without external services.
