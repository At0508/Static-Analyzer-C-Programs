name: ci

on:
  push:
  pull_request:

jobs:
  build-and-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Python test dependencies
        run: python -m pip install --upgrade pip pytest
      - name: Configure and build C++ analyzer
        run: |
          cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
          cmake --build build -j2
      - name: Run analyzer smoke test
        run: |
          ./build/c-static-analyzer examples/buggy.c > /tmp/findings.json || true
          python -m json.tool /tmp/findings.json > /dev/null
      - name: Run Python tests
        run: python -m pytest -q
