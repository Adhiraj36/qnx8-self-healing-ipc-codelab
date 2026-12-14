#!/usr/bin/env bash
# Module 4: put the controller under QNX HAM, SIGKILL it twice while the sensor runs, and
# time each recovery. Then rerun hamwatch without its fix to reproduce the priority-253 pitfall.
source "$(dirname "$0")/../scripts/qnx.sh"
build
deploy
run_on_qnx <<'QNX'
export LD_LIBRARY_PATH=$PWD            # hamctrl needs libham.so.2, which we shipped next to it
start_ham() {
    ./ham > /tmp/ham.log 2>&1 < /dev/null &
    for i in 1 2 3 4 5 6 7 8 9 10; do [ -e /proc/ham ] && break; sleep 0.2; done
}
stop_all() { ./hamctrl -stop; sleep 0.5; slay -f -Q hamwatch controller; }

echo "=== HAM is running"
start_ham; pidin | grep -E "pid tid name|ham" | grep -v grep | awk '!seen[$1]++'
./actuator & A=$!
./hamwatch & sleep 1
echo "=== 6 s at 50 Hz; the controller is SIGKILLed at t = 2 s and t = 4 s"
./sensor 6 & S=$!
sleep 2; slay -s KILL controller; echo "[verify] t = 2 s: kill -9 controller"
sleep 2; slay -s KILL controller; echo "[verify] t = 4 s: kill -9 controller"
wait $S
stop_all

echo "=== The pitfall: hamwatch --pitfall (its channel without _NTO_CHF_FIXED_PRIORITY)"
start_ham
./hamwatch --pitfall & sleep 1
slay -s KILL controller; sleep 1
pidin | grep -E "pid tid name|hamwatch"
stop_all
kill $A
QNX
echo "== Checks"
main="6 s at 50 Hz"
ms=$(section "$main" | sed -n 's/.*serving again in \([0-9.]*\) ms.*/\1/p' | tr '\n' ' ')
check "HAM started the controller for us"   grep -q 'HAM started the controller (pid [0-9]' "$LOG"
check "HAM restarted it after both kills (${ms}ms)" sh -c "[ \$(echo $ms | wc -w) = 2 ]"
check "each recovery took under 100 ms"     sh -c "for m in $ms; do awk -v m=\$m 'BEGIN { exit !(m < 100) }' || exit 1; done"
check "the sensor lost at most 3 samples per kill ($(total down "$main") down)" sh -c "[ $(total down "$main") -ge 1 ] && [ $(total down "$main") -le 6 ]"
check "the sensor never stalled: a dead server fails fast" sh -c "[ $(total stalled "$main") = 0 ]"
check "no samples lost in the last second"   grep -E '^\[sensor\]  6s:.*down 0' "$LOG"
check "with the fix, hamwatch stays at prio 10" sh -c "! awk '/pitfall/ { exit } /died;/' '$LOG' | grep -v 'prio 10)'"
check "without it (--pitfall), hamwatch is stuck at prio 253" grep -q 'hamwatch runs at prio 253' "$LOG"
finish
