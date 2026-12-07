#!/bin/sh
set -eu
umask 022
output=/var/lib/kalaxy3/gpu-metrics/kalaxy3-etcd.prom
tmp=$(mktemp "${output}.XXXXXX")
trap 'rm -f "$tmp"' EXIT HUP INT TERM
success=0
if payload=$(curl --noproxy '*' -fsS --max-time 8 http://127.0.0.1:2381/metrics); then
    if printf '%s\n' "$payload" | awk '
        $1 == "etcd_server_has_leader" && NF == 2 && ($2 == "0" || $2 == "1") {v=$2; n++}
        END {if (n != 1) exit 1; print "kalaxy3_etcd_has_leader " v}
    ' > "$tmp"; then
        success=1
    fi
fi
if [ "$success" = 0 ]; then
    : > "$tmp"
fi
printf 'kalaxy3_etcd_collection_success %s\n' "$success" >> "$tmp"
printf 'kalaxy3_etcd_collection_timestamp_seconds %s\n' "$(date +%s)" >> "$tmp"
chmod 0644 "$tmp"
mv -f "$tmp" "$output"
