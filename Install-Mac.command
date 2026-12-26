#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3.14 setup-router.py install
python3.14 setup-router.py status
