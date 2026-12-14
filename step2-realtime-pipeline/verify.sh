#!/usr/bin/env bash
# Module 3: run sensor -> controller -> actuator at 50 Hz, freeze the controller for 1 s,
# and check that the sensor kept its schedule and recovered on its own.
source "$(dirname "$0")/../scripts/qnx.sh"
build
deploy
run_on_qnx <<'QNX'
./actuator & A=$!
./controller & C=$!
sleep 0.5
echo "=== 5 s at 50 Hz; the controller is frozen (SIGSTOP) from t = 2 s to t = 3 s"
./sensor 5 & S=$!
sleep 2; kill -STOP $C; echo "[verify] t = 2 s: controller frozen (SIGSTOP)"
sleep 1; kill -CONT $C; echo "[verify] t = 3 s: controller resumed (SIGCONT)"
wait $S
echo "=== The servers' priorities afterwards: both inherited the sensor's 15"
pidin | grep -E "pid tid name|controller|actuator"
kill $C $A
QNX
echo "== Checks"
stalled=$(total stalled); late=$(total late); down=$(total down)
check "the sensor reported all 5 seconds: it never hung"      sh -c "[ \$(grep -c '^\[sensor\]' '$LOG') = 5 ]"
check "about 1 s of samples stalled during the freeze ($stalled)" sh -c "[ $stalled -ge 40 ] && [ $stalled -le 55 ]"
NOISE=5     # QEMU's emulated timer sometimes wakes the sensor late: allow 5 late samples per run
check "no samples lost, $late late (emulator noise allowance: $NOISE)" sh -c "[ $late -le $NOISE ] && [ $down = 0 ]"
check "no stalls before the freeze"     sh -c "! grep -E '^\[sensor\]  [12]s:.*stalled +[1-9]' '$LOG'"
check "no stalls in the last second"    grep -E '^\[sensor\]  5s:.*stalled  0' "$LOG"
check "the controller ran at the sensor's priority, 15"       grep -q 'controller ran at prio 15' "$LOG"
finish
