#!/usr/bin/env bash
# Module 6: a server freezes while it holds a client's message (3 s per run, freeze on message 25,
# thaw 2.5 s after the client starts). The client waits at most 50 ms for any answer.
#   A. plain channel     B. _NTO_CHF_UNBLOCK channel     C. B, with QNX's server-monitor running
source "$(dirname "$0")/../scripts/qnx.sh"
build
deploy
run_on_qnx <<'QNX'
scenario() {    # scenario "<title>" "<holder options>" [monitor]
    echo "=== $1"
    if [ -n "$3" ]; then ./server-monitor -f -v 100 holder SIGKILL & M=$!; sleep 0.5; fi
    ./holder $2 & H=$!
    sleep 0.3
    ./client 3 & C=$!
    on -p 40f sh -c 'sleep 1; echo "--- pidin at t = 1 s, from prio 40"
        pidin -F "%a %b %N %p %J %B" | grep -E "pid tid|holder|client"' &
    sleep 2.5; kill -CONT $H 2>/dev/null && echo "[verify] t = 2.5 s: SIGCONT holder"
    wait $C
    kill $H ${M:-} 2>/dev/null; wait 2>/dev/null; M=
}
scenario "A. plain channel: the server freezes holding message 25" ""
scenario "B. _NTO_CHF_UNBLOCK channel: the same freeze" "unblock"
scenario "C. _NTO_CHF_UNBLOCK channel + server-monitor -v 100 holder SIGKILL" "unblock" monitor
QNX
echo "== Checks"
waited() { section "$1" | sed -n 's/^\[client\] message 25: .* after \([0-9]*\) ms$/\1/p' | head -1; }
a=$(waited "A."); b=$(waited "B."); c=$(waited "C.")
check "A: plain channel, the 50 ms timeout freed the client (${a:-?} ms)" sh -c "awk '/^=== A/,/^=== B/' '$LOG' | grep -q 'message 25: ETIMEDOUT' && [ ${a:-9999} -lt 100 ]"
check "B: _NTO_CHF_UNBLOCK, the frozen server held the client past its timeout (${b:-?} ms)" sh -c "[ ${b:-0} -ge 1000 ]"
check "B: mid-freeze, client REPLY-blocked on a STOPPED holder" sh -c "awk '/^=== B/,/^=== C/' '$LOG' | grep -E 'client +15f REPLY' && awk '/^=== B/,/^=== C/' '$LOG' | grep -E 'holder +[0-9]+r STOPPED'"
check "C: server-monitor freed the client in ${c:-?} ms (no timeout, no answer)" sh -c "awk '/^=== C/,0' '$LOG' | grep 'message 25:' | grep -vq -e ETIMEDOUT -e answered && [ ${c:-9999} -lt 500 ]"
check "C: ...by killing the frozen server" sh -c "awk '/^=== C/,0' '$LOG' | grep -qE ' [1-9][0-9]* server gone' && ! awk '/^=== C/,0' '$LOG' | grep -q 'SIGCONT holder'"
finish
