#!/usr/bin/env bash
# Module 2: build hello_ipc, time 1000 round trips in QNX, then catch the client in the
# SEND-blocked and REPLY-blocked states with pidin.
source "$(dirname "$0")/../scripts/qnx.sh"
build
deploy
run_on_qnx <<'QNX'
echo "=== 1000 timed round trips"
./hello_ipc
echo "=== Again, with the server holding the first message for 2 s at each stage"
./hello_ipc 2000 &
sleep 1; echo "--- t = 1 s: the server hasn't called MsgReceive() yet"; pidin -p hello_ipc
sleep 2; echo "--- t = 3 s: the server has the message but hasn't replied"; pidin -p hello_ipc
wait
QNX
echo "== Checks"
avg_us=$(awk '/round trips:/ { print $(NF - 4); exit }' "$LOG")
check "1000 round trips completed (avg ${avg_us} us)" grep -q "1000 round trips" "$LOG"
check "average round trip under 1 ms"        awk -v a="$avg_us" 'BEGIN { exit !(a > 0 && a < 1000) }'
check "client SEND-blocked before MsgReceive()" sh -c "awk '/t = 1 s/,/t = 3 s/' '$LOG' | grep -q ' SEND '"
check "client REPLY-blocked before MsgReply()"  sh -c "sed -n '/t = 3 s/,\$p' '$LOG' | grep -q ' REPLY '"
check "client exited cleanly (status 0)"        sh -c "[ \$(grep -c 'client exited with status 0' '$LOG') = 2 ]"
finish
