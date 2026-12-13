#!/bin/sh
# Creates .venv with pyserial and a patched pyuarm that runs on Python 3.13.
set -eu
cd "$(dirname "$0")"
if [ ! -d vendor/pyuarm ]; then
  git clone -q https://github.com/uArm-Developer/pyuarm.git vendor/pyuarm
  git -C vendor/pyuarm checkout -q 17dc08c
  git -C vendor/pyuarm apply "$PWD/patches/pyuarm-py313.patch"
fi
PYTHON=${PYTHON:-$(command -v python3.13 || command -v python3)}
"$PYTHON" -m venv .venv
.venv/bin/pip install -q setuptools pyserial ./vendor/pyuarm
echo "Ready: .venv/bin/python smoke_test.py"
