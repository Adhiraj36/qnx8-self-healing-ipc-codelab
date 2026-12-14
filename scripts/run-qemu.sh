#!/usr/bin/env bash
# run-qemu.sh - boot the QNX 8.0 ARM64 image from Module 1 in QEMU.
#
#   scripts/run-qemu.sh          boot with the QNX console in this terminal (quit: Ctrl-A, then X)
#   scripts/run-qemu.sh --bg     boot in the background (console goes to vm/console.log)
#   scripts/run-qemu.sh --stop   stop a background VM
#
# Expects the mkqnximage output in vm/output/ (ifs.bin + disk-qemu). Settings:
#   QNX_VM_DIR      where the image lives          (default: <repo>/vm)
#   QNX_SSH_PORT    host port forwarded to QNX :22 (default: 2222)
#   QEMU_ACCEL      tcg works everywhere; see README Module 1 before trying hvf or kvm
#   QEMU_MACHINE    default virt-8.2 (see below)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VM="${QNX_VM_DIR:-$ROOT/vm}"
PIDFILE="$VM/qemu.pid"

if [ "${1:-}" = "--stop" ]; then
    if [ -f "$PIDFILE" ] && kill "$(cat "$PIDFILE")" 2>/dev/null; then echo "QNX VM stopped."
    else echo "No background QNX VM is running."; fi
    rm -f "$PIDFILE"
    exit 0
fi

for f in ifs.bin disk-qemu; do
    [ -f "$VM/output/$f" ] || { echo "Missing $VM/output/$f: build the image first (README, Module 1)."; exit 1; }
done
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "A QNX VM is already running (pid $(cat "$PIDFILE")). Stop it with: $0 --stop"
    exit 1
fi

# mkqnximage's own preset, virt-4.2, is gone from QEMU 11; virt-8.2 boots the same image.
# A QEMU older than 8.2 doesn't know virt-8.2 yet, so there we use its newest "virt".
MACHINE="${QEMU_MACHINE:-virt-8.2}"
qemu-system-aarch64 -machine help | grep -q "^$MACHINE " || MACHINE=virt

args=(
    -machine "$MACHINE" -accel "${QEMU_ACCEL:-tcg}" -cpu cortex-a57 -smp 2 -m 1G
    # The disk MUST be the first virtio device: the image's disk driver looks for it at
    # the first virtio-mmio slot (smem=0xa003e00, irq=79).
    -drive "file=$VM/output/disk-qemu,format=raw,if=none,id=drv0"
    -device virtio-blk-device,drive=drv0
    # User-mode networking works on every host; forward a host port to QNX's sshd.
    -netdev "user,id=net0,hostfwd=tcp:127.0.0.1:${QNX_SSH_PORT:-2222}-:22"
    -device virtio-net-device,netdev=net0
    -object rng-random,filename=/dev/urandom,id=rng0
    -device virtio-rng-device,rng=rng0
    -kernel "$VM/output/ifs.bin"
    -pidfile "$PIDFILE"
)

if [ "${1:-}" = "--bg" ]; then
    rm -f "$VM/console.log"
    qemu-system-aarch64 "${args[@]}" -display none -monitor none \
        -serial "file:$VM/console.log" -daemonize
    echo "QNX is booting in the background (console: vm/console.log)."
    echo "Wait for 'Startup complete' there, then: ssh -p ${QNX_SSH_PORT:-2222} -i ~/.ssh/qnx_codelab root@localhost"
else
    echo "Booting QNX... (quit with Ctrl-A, then X)"
    qemu-system-aarch64 "${args[@]}" -nographic -serial mon:stdio
    rm -f "$PIDFILE"
fi
