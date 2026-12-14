#!/usr/bin/env bash
# verify-all.sh - build every step, run it on the QNX target, check the results, print a summary.
# Takes the same settings as the steps (see scripts/qnx.sh), e.g.:  QNX_DOCKER=qnx-sdp ./verify-all.sh
cd "$(dirname "$0")"
results=()
for step in step1-hello-ipc step2-realtime-pipeline step3-ham-recovery step4-chaos-verification step5-hostage-rescue; do
    echo; echo "########## $step"
    if "./$step/verify.sh"; then results+=("PASS  $step"); else results+=("FAIL  $step"); fi
done
echo; echo "########## Summary"
printf '  %s\n' "${results[@]}"
! printf '%s\n' "${results[@]}" | grep -q FAIL
