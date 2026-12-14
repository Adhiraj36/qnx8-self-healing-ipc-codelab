#!/usr/bin/env bash
# Module 5: four chaos experiments against the pipeline, 4 s each (chaos from t = 1 s to 3 s):
#   A. IPC flood below the sensor's priority   B. IPC flood above it
#   C. CPU hog, priority inheritance on         D. CPU hog, inheritance off (controller -F)
source "$(dirname "$0")/../scripts/qnx.sh"
build
deploy
run_on_qnx <<'QNX'
scenario() {    # scenario "<title>" "<controller options>" "<chaos arguments>" [snapshot]
    echo "=== $1"
    ./actuator & A=$!
    ./controller $2 & C=$!
    sleep 0.5
    ./sensor 4 & S=$!
    # A snapshot halfway through the chaos, from a shell already waiting at prio 40 (above the hog)
    [ -n "$4" ] && on -p 40f sh -c 'sleep 1.5; echo "--- pidin at t = 1.5 s, from prio 40"
        pidin | grep -E "pid tid|sensor|controller|actuator"' &
    sleep 1; echo "[verify] t = 1 s: chaos $3"
    ./chaos $3
    wait $S
    kill $C $A; wait $C $A 2>/dev/null
}
scenario "A. IPC flood BELOW the sensor: 8 threads at prio 8"     ""   "flood 8"
scenario "B. IPC flood ABOVE the sensor: 8 threads at prio 20"    ""   "flood 20"
scenario "C. CPU hog at prio 12, priority inheritance ON"         ""   "hog 12"
scenario "D. CPU hog at prio 12, inheritance OFF (controller -F)" "-F" "hog 12" snapshot
QNX
echo "== Checks"
NOISE=5     # QEMU's emulated timer sometimes wakes the sensor late: allow 5 late samples per run
missed() { echo $(( $(total late "$1") + $(total stalled "$1") + $(total down "$1") )); }
sent=$(section "A." | sed -n 's/.* sent \([0-9]*\) messages.*/\1/p')
check "A: the flood got through: $sent messages in 2 s"          sh -c "[ ${sent:-0} -gt 1000 ]"
check "A: the controller served the flood at the flood's prio 8"  sh -c "grep -q 'served them at prio 8$' '$LOG'"
check "A: ...and the sensor at the sensor's prio 15"             sh -c "[ \$(awk '/^=== A/,/^=== B/' '$LOG' | grep -c 'controller ran at prio 15') = 4 ]"
check "A: the sensor kept its deadlines, nothing stalled ($(missed "A.") missed)" sh -c "[ $(total stalled "A.") = 0 ] && [ $(missed "A.") -le $NOISE ]"
check "B: a flood above the sensor starves it ($(total stalled "B.") stalled)" sh -c "[ $(total stalled "B.") -ge 50 ]"
check "C: inheritance lifts the controller over the hog ($(missed "C.") missed)" sh -c "[ $(total stalled "C.") = 0 ] && [ $(missed "C.") -le $NOISE ]"
check "C: the controller ran at 15 during the hog"               sh -c "[ \$(awk '/^=== C/,/^=== D/' '$LOG' | grep -c 'controller ran at prio 15') = 4 ]"
worst_d=$(section "D." | awk '/^\[sensor\]/ { for (i = 1; i < NF; i++) if ($i == "worst" && $(i+1) > w) w = $(i+1) } END { printf "%d", w / 1000 }')
check "D: without inheritance, priority inversion ($(missed "D.") deadlines missed)" sh -c "[ $(missed "D.") -ge 50 ]"
check "D: the 10 ms timeout didn't save the sensor (worst ${worst_d} ms)" sh -c "[ $worst_d -ge 500 ]"
check "D: mid-hog, sensor REPLY-blocked on a READY controller" sh -c "awk '/^=== D/,0' '$LOG' | grep -E 'controller +10r READY' && awk '/^=== D/,0' '$LOG' | grep -E 'sensor +15f REPLY'"
check "D: the controller stayed at its own prio 10"              sh -c "awk '/^=== D/,0' '$LOG' | grep -q 'controller ran at prio 10'"
finish
