#!/usr/bin/env sh
# Passive baseline scan. Only scan targets you are allowed to test.
mkdir -p reports
docker run --rm -u root -v "$(pwd)/reports:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t "${1:-https://www.saucedemo.com}" -r zap.html -I
