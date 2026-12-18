#!/usr/bin/env bash
if [ -f /tmp/night-mode-on ]; then
    echo '{"text":"󰖔","class":"on","tooltip":"Night mode on (3500K) — click to disable"}'
else
    echo '{"text":"󰖙","class":"off","tooltip":"Night mode off — click to enable"}'
fi
