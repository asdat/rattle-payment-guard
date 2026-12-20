#!/bin/sh
set -eu
cd "$(dirname "$0")"
./compile.sh
python3 proof/verify.py
python3 tests/mutations.py
python3 -m unittest discover -s tests
