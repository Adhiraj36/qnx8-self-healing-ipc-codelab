#!/usr/bin/env bash
# recheck.sh - judge every saved run in runs/ with the steps' own checks. No QNX target needed:
# scripts/qnx.sh skips build, deploy and run when QNX_LOG points at a saved log.
cd "$(dirname "$0")/.."
fail=0
for run in runs/*/; do
    for log in "$run"*.log; do
        step=$(basename "$log" .log)
        [ -x "$step/verify.sh" ] || continue
        if QNX_LOG="$log" "./$step/verify.sh" >/dev/null 2>&1; then r=PASS; else r=FAIL; fail=1; fi
        printf '  %s  %-22s %s\n' "$r" "$(basename "$run")" "$step"
    done
done
exit $fail
