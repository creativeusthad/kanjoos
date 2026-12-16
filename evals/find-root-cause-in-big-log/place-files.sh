#!/usr/bin/env bash
set -eu
python3 "$(dirname "$0")/make_log.py" server.log 40000
