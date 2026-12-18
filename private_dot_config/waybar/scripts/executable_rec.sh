#!/usr/bin/env bash
if pgrep -x wf-recorder >/dev/null; then
    echo '{"text":"󰑊 REC","tooltip":"Recording — click to stop"}'
else
    echo '{"text":""}'
fi
