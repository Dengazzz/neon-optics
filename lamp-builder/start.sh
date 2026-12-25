#!/bin/sh
# Lamp Builder: starts the local server and opens the page. It stops by itself half an hour after the page is closed.
cd "$(dirname "$0")" && exec python3 server.py --auto
