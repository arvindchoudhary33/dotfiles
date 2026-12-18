#!/usr/bin/env bash
if [ "$(dunstctl is-paused 2>/dev/null)" = "true" ]; then
    echo '{"text":"󰂛","class":"on","tooltip":"Do not disturb on — click to disable"}'
else
    echo '{"text":"󰂚","class":"off","tooltip":"Notifications on — click to mute"}'
fi
