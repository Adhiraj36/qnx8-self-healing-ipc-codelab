#!/usr/bin/env bash
# qnx.sh - sourced by every stepN-*/verify.sh: build for QNX, copy to the target, run, check.
#
# Settings (environment variables), all optional:
#   QNX_SSH       user@host of the QNX target       default root@localhost
#   QNX_SSH_PORT  its ssh port                      default 2222 (scripts/run-qemu.sh forwards it)
#   QNX_SSH_KEY   private key the image trusts      default ~/.ssh/qnx_codelab
#   QNX_ARCH      aarch64le or x86_64               default aarch64le
#   QNX_DOCKER    a container that has the QNX SDP; used when qcc isn't on this machine (macOS)
#   QNX_SDP       the SDP folder inside it          default ~/qnx800
set -euo pipefail

STEP_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$STEP_DIR")"
STEP="$(basename "$STEP_DIR")"
QNX_SSH="${QNX_SSH:-root@localhost}"
QNX_ARCH="${QNX_ARCH:-aarch64le}"
PORT="${QNX_SSH_PORT:-2222}"
REMOTE="/data/home/root/codelab/$STEP"
LOG="$STEP_DIR/build/verify.log"
FAILED=0
# A rebuilt image gets new host keys, so don't pin them: this is a local test VM.
SSH_OPTS=(-i "${QNX_SSH_KEY:-$HOME/.ssh/qnx_codelab}" -o StrictHostKeyChecking=no
          -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=10)

qnx() { ssh -p "$PORT" "${SSH_OPTS[@]}" "$QNX_SSH" "$@"; }

build() {
    echo "== Building $STEP for $QNX_ARCH"
    if command -v qcc >/dev/null; then
        make -C "$STEP_DIR" ARCH="$QNX_ARCH"
    elif [ -n "${QNX_DOCKER:-}" ]; then
        # Copy the sources (not the VM image) into the container, make there, copy build/ back.
        COPYFILE_DISABLE=1 tar -C "$ROOT" --exclude=vm --exclude=.git --exclude=build -cf - . |
            docker exec -i "$QNX_DOCKER" bash -c 'rm -rf /tmp/codelab && mkdir /tmp/codelab &&
                tar --warning=no-unknown-keyword -C /tmp/codelab -xf -'
        docker exec "$QNX_DOCKER" bash -c "source ${QNX_SDP:-\$HOME/qnx800}/qnxsdp-env.sh >/dev/null &&
            make -C /tmp/codelab/$STEP ARCH=$QNX_ARCH"
        rm -rf "$STEP_DIR/build"
        docker cp "$QNX_DOCKER:/tmp/codelab/$STEP/build" "$STEP_DIR/build"
    else
        echo "qcc not found: run 'source ~/qnx800/qnxsdp-env.sh' first, or set QNX_DOCKER (README, Module 1)."
        exit 1
    fi
}

deploy() {
    echo "== Copying build/ to $REMOTE on the QNX target"
    # Stop whatever an earlier run left behind (HAM first, or it restarts what we kill):
    # QNX won't overwrite a program file that is running.
    qnx "H=/data/home/root/codelab/step3-ham-recovery
         if [ -e /proc/ham ]; then LD_LIBRARY_PATH=\$H \$H/hamctrl -stop; sleep 0.5; fi
         for p in hello_ipc sensor controller actuator hamwatch chaos; do slay -f -Q -s KILL \$p; done
         mkdir -p $REMOTE" 2>/dev/null || true
    local files=()
    for f in "$STEP_DIR"/build/*; do [[ $f == *.log ]] || files+=("$f"); done
    scp -q -P "$PORT" "${SSH_OPTS[@]}" "${files[@]}" "$QNX_SSH:$REMOTE/"
}

# Run the shell script on stdin inside QNX (in $REMOTE). Output is shown and kept in build/verify.log.
run_on_qnx() {
    echo "== Running on QNX"
    qnx "cd $REMOTE && sh -s" | tee "$LOG" || true      # the checks judge the run, not ssh's exit code
}

# section TEXT: the log lines from the "=== ...TEXT..." header up to the next "=== " header.
section() { awk -v s="$1" '/^=== / { on = index($0, s) > 0 } on' "$LOG"; }

# total WORD [SECTION]: add up the number after WORD on every [sensor] line.
total() {
    { if [ -n "${2:-}" ]; then section "$2"; else cat "$LOG"; fi; } |
        awk -v w="$1" '/^\[sensor\]/ { for (i = 1; i < NF; i++) if ($i == w) s += $(i + 1) } END { print s + 0 }'
}

# check "what should be true" COMMAND...: PASS if the command succeeds.
check() {
    local what="$1"; shift
    if "$@" >/dev/null 2>&1; then echo "  PASS  $what"; else echo "  FAIL  $what"; FAILED=1; fi
}

finish() {
    if [ "$FAILED" = 0 ]; then echo "== $STEP: all checks passed"
    else echo "== $STEP: some checks FAILED (full output in $LOG)"; exit 1; fi
}

# QNX_LOG=<file>: re-check a saved run offline. Nothing is built and no QNX target is needed:
# the step's own checks judge that log (e.g. the run records in runs/).
if [ -n "${QNX_LOG:-}" ]; then
    [ -f "$QNX_LOG" ] || { echo "QNX_LOG: no such file: $QNX_LOG"; exit 1; }
    LOG="$(cd "$(dirname "$QNX_LOG")" && pwd)/$(basename "$QNX_LOG")"
    build()      { echo "== Re-checking a saved run of $STEP: ${QNX_LOG} (no build, no QNX target)"; }
    deploy()     { :; }
    run_on_qnx() { cat >/dev/null; cat "$LOG"; }
fi
