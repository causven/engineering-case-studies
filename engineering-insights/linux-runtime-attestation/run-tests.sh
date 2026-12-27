#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
for name in lab temporal exec_transition thread_state; do
  gcc -std=gnu11 -Wall -Wextra -Werror -O2 -pthread "$name.c" -o "$build/$name"
  timeout 20 "$build/$name"
done
for name in evidence verify_process identity_probe live_evidence test_freshness test_multiprocess; do
  timeout 90 python3 "$name.py"
done
