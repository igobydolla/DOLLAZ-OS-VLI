#!/bin/bash
set -euo pipefail
umask 077
mkdir -p "$HOME/.dollaz-vli"
cd "$HOME/.dollaz-vli"
curl -fsSL https://raw.githubusercontent.com/igobydolla/DOLLAZ-OS-VLI/vli-mvp/vli/server.py -o server.py
python3 -m py_compile server.py
printf 'Starting local VLI; use the session token printed below.\n'
exec python3 server.py
