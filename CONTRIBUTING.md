# Contributing

Create a branch from the current development branch and install the locked test profile in an isolated environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r test/requirements-suite.lock
python -m pip check
./test/run
```

Use synthetic scan records and mocked services in automated tests. The core runner restricts Python network access to loopback and excludes legacy module integration tests. It does not sandbox third-party executables. Keep coverage of optional executables at mocked process boundaries.

When changing dependencies, follow the lock refresh procedure in [MODERNIZATION.md](MODERNIZATION.md) and record the reason and any compatibility changes in the pull request. Preserve the upstream MIT license and attribution.
