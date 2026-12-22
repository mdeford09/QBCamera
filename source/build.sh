#!/bin/sh
set -eu
python -m ziglang rc /fo camera.res source/version.rc
python -m ziglang cc -target x86_64-windows-gnu -O2 -Wall -Wextra -Werror -shared -s source/camera.c camera.res -o QBCamera.asi -luser32 -lbcrypt
