# Field notes for the QNX team

We built this codelab and its companion project, [FaultLab](https://github.com/Adhiraj36/faultlab), on QNX 8.0 over a few weeks, and we enjoyed it: message passing, HAM and priority inheritance did exactly what the docs promised in almost every experiment. These are the few places where we lost time. For each one: what we saw, why it happened (as far as we can tell), how to reproduce it from this repository, and a fix we'd suggest for the docs or tools.

Everything here was observed by us. Numbers and messages are copied from our runs; where we don't know the cause, we say so.

**Our setup:** QNX SDP 8.0 (qcc 12.2.0), `aarch64le` image built with `mkqnximage`, kernel `procnto-smp-instr`, QEMU 11.1.4 with TCG (software emulation) and 2 × Cortex-A57 on an Apple M3 Mac. The SDP ran in an x86_64 Ubuntu 22.04 Docker container. Emulation keeps behaviour but not timing, so treat our absolute numbers as emulator numbers.

| # | Area | In one line | Kind |
|---|---|---|---|
| 1 | Kernel: `TimerTimeout` | A client REPLY-blocked on a READY but starved server wasn't released by its timeout; every control case was | question |
| 2 | Docs: `name_attach()` | Its default channel holds clients past their `TimerTimeout`, and the two facts live on different pages | docs |
| 3 | Docs / API: HAM | `ham_action_notify_pulse()` pulses arrive at priority 253, and the receiver inherits it | docs, API |
| 4 | Tools: `mkqnximage` | The default ARM64 machine `virt-4.2` no longer exists in QEMU 11 | tools |
| 5 | Tools: `mkqnximage` | The disk must be the first virtio device, because `devb-virtio`'s slot is hard-coded | tools |
| 6 | Docs: QEMU on Apple Silicon | `-accel hvf` aborts with `Assertion failed: (isv)` | docs |
| 7 | Tools: Software Center CLI | An error suggests `-activateLicenseKey`, which doesn't exist | tools |

---

## 1. `TimerTimeout()` didn't release a client REPLY-blocked on a READY but starved server

**Symptom.** In Module 5, experiment D, the sensor (`SCHED_FIFO` 15) sends to the controller with a 10 ms `TimerTimeout(_NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY)`. The controller's channel is fixed-priority, so it stays at 10, and a CPU hog at `SCHED_FIFO` 12 holds both CPUs for 2 s. We expected the sensor's timeouts to fire every period. Instead its sample came back **1.98 s** after its release, when the hog ended:

```text
[sensor]  2s: ok  1  late 48  stalled  1  down 0 | worst 1978024 us | controller ran at prio 10
```

A `pidin` taken at t = 1.5 s from priority 40 shows the state:

```text
 8515606   1 ./controller                  10r READY
 8531991   1 ./sensor                      15f REPLY          8515606
```

A second full run on 14 December reproduced it exactly: worst response 1968 ms, and the same `pidin` picture, `sensor 15f REPLY` on `controller 10r READY` ([runs/2026-12-14-2044/step4-chaos-verification.log](runs/2026-12-14-2044/step4-chaos-verification.log)). In a separate test that logged every `MsgSend()` with a 15 ms timeout, every send to a *frozen* (`SIGSTOP`) controller timed out after 15–20 ms, while a single send to the *starved* one took 994 ms.

**Control runs.** We re-ran it on FaultLab's QNX 8.0 VM (same QEMU and SDP setup) with the codelab's own binaries and the same 10 ms timeout ([script](https://github.com/Adhiraj36/faultlab/blob/v2/docs/evidence/a3-experiment-d-control.sh), [output](https://github.com/Adhiraj36/faultlab/blob/v2/docs/evidence/a3-experiment-d-control.txt)), plus FaultLab's hostage fault with a 50 ms timeout:

| Case | Sensor's state | Released by its timeout? |
|---|---|---|
| D: hog at 12, controller `-F` (READY, starved) | REPLY-blocked | **no**: `late 48`, worst 1973959 us, freed when the hog ended and the controller replied |
| E: hog at 12, controller `SIGSTOP`ped | SEND-blocked | yes: `stalled 50` in each hog second, `late 0` |
| F: no hog, controller `SIGSTOP`ped | SEND-blocked | yes: `stalled 50` per second |
| Controller frozen *while holding* the message, channel flags 0 | REPLY-blocked | yes: after 51–53 ms ([output](https://github.com/Adhiraj36/faultlab/blob/v2/docs/evidence/a3-hostage-plain-channel.txt)) |
| Same, channel `_NTO_CHF_FIXED_PRIORITY` | REPLY-blocked | yes: after 51–52 ms ([output](https://github.com/Adhiraj36/faultlab/blob/v2/docs/evidence/a3-hostage-fixed-channel.txt)) |

**What that rules out.**
- The timer itself: under the same hog at 12, the timeout fires and frees a SEND-blocked client every period (E).
- REPLY-blocked in general: a client REPLY-blocked on a *stopped* server is released at its timeout, with or without `_NTO_CHF_FIXED_PRIORITY`.
- `_NTO_CHF_UNBLOCK`: the controller's channel doesn't have it. `attach()` in `step2-realtime-pipeline/pipeline.h` creates it with `ChannelCreate(_NTO_CHF_FIXED_PRIORITY)` and no other flags, so the `_NTO_CHF_UNBLOCK` note on the `TimerTimeout()` page shouldn't apply.
- A starved sensor: it runs at 15, above the hog's 12.

So the observed rule, on QNX 8.0 in QEMU TCG, is narrow: the timeout did not free a client that was REPLY-blocked on a server that was **READY but kept off the CPU** by higher-priority work. The client was freed only when the server ran and replied.

**Cause.** We don't know the mechanism. It could be intended (for example, if releasing the client needs the server's side to run), or specific to TCG or the instrumented kernel. We haven't captured a kernel trace.

**Repro.** `QNX_DOCKER=qnx-sdp ./step4-chaos-verification/verify.sh` (Module 5), experiment D. The pieces: `step2-realtime-pipeline/sensor.c` (the timed `MsgSend()`), `controller.c -F` (fixed-priority channel), `step4-chaos-verification/chaos.c` (`chaos hog 12`: one `SCHED_FIFO` 12 busy loop per CPU).

**Suggestion.** If this is expected, a sentence on the `TimerTimeout()` page next to the `_NTO_CHF_UNBLOCK` note would help: which conditions keep a REPLY-blocked client from being released. If it isn't, we're happy to capture a System Profiler trace of experiment D on request.

---

## 2. `name_attach()`'s default channel holds clients past their `TimerTimeout()`

**Symptom.** A client with a **100 ms** `TimerTimeout()` sent to a server that held its message for 2 s before replying. On the channel `name_attach(NULL, name, 0)` creates, the client got its answer after **2004 ms**. On a channel we created ourselves, it got `ETIMEDOUT` after **107 ms**. In a real-time client that's the difference between a missed sample and a missed two seconds.

**Cause.** This is documented, but in two places that a client author is unlikely to connect:
- the `name_attach()` page says that with a NULL `dpp` the channel is created with `_NTO_CHF_COID_DISCONNECT`, `_NTO_CHF_UNBLOCK` and `_NTO_CHF_DISCONNECT`;
- the `TimerTimeout()` page says `MsgSend*()` doesn't unblock once the server has received the message on a channel with `_NTO_CHF_UNBLOCK`.

The person who writes the client (with the timeout) is often not the person who wrote the server (with `name_attach()`), and a frozen server never answers the unblock pulse.

**Repro.** Module 3, "Pitfall: `name_attach()`'s default channel can hold your clients hostage". Our fix is `attach()` in `step2-realtime-pipeline/pipeline.h`: create the channel with `ChannelCreate()` and pass it in with `dispatch_create_channel()`. The 2004 ms / 107 ms measurement came from a small standalone test that we didn't keep in the repository.

**Suggestion.**
- On the `name_attach()` page, add one sentence after the flag list: "Because of `_NTO_CHF_UNBLOCK`, a client's `TimerTimeout()` won't release it from REPLY-blocked until this server replies or calls `MsgError()`. Handle `_PULSE_CODE_UNBLOCK`, or create the channel yourself with `dispatch_create_channel()`."
- On the `name_open()` page (the client side), a "see also" pointing at the same note.
- Optionally, a `name_attach()` flag that leaves `_NTO_CHF_UNBLOCK` off, for servers that don't handle unblock pulses.

---

## 3. HAM's notification pulses arrive at priority 253, and the receiver inherits it

**Symptom.** After its first HAM death pulse, our watchdog thread ran at **253** and stayed there, even while it was RECEIVE-blocked waiting for the next pulse:

```text
     pid tid name                         prio STATE          Blocked
 8929303   1 ./hamwatch                   253r RECEIVE        1
```

Any work it did after a crash would have preempted almost everything on the system, the real-time sensor included. We found it in FaultLab's live process table, where the watchdog showed 253 after every restart.

**Cause.** A thread that receives a pulse takes on the pulse's priority, like a message. HAM's `ham_action_notify_pulse()` takes no priority argument, and its pulses arrived at 253. The `ham_action_notify_pulse()` page doesn't mention the pulse's priority.

**Repro.** Module 4: `step3-ham-recovery/verify.sh` runs `hamwatch --pitfall` (its channel without `_NTO_CHF_FIXED_PRIORITY`) and checks that it ends at 253, then the fixed version and checks that it stays at 10. The fix is one line in `step3-ham-recovery/hamwatch.c`: `ChannelCreate(_NTO_CHF_FIXED_PRIORITY)`. FaultLab has the same fix in `qnx/watchdog.c`.

**Suggestion.**
- Document the priority of HAM's pulses on the `ham_action_notify_pulse()` page, with a note to receive them on a `_NTO_CHF_FIXED_PRIORITY` channel (or `MsgReceivePulse()` and then `SchedSet()` back).
- Longer term, a priority argument (or `-1` for "the receiver's own priority"), in the spirit of `SIGEV_PULSE_INIT()`'s priority field.

---

## 4. `mkqnximage`'s default ARM64 machine, `virt-4.2`, is gone in QEMU 11

**Symptom.** `mkqnximage --type=qemu --arch=aarch64le --run` fails on QEMU 11.1.4 (Homebrew) with:

```text
unsupported machine type: "virt-4.2"
```

**Cause.** `host/common/mkqnximage/qemu/runimage` (line 124 in our SDP) uses `-machine virt-4.2` for the default `--aarch64-version 8`. QEMU only keeps versioned machine types for a limited time, and QEMU 11 no longer has `virt-4.2`. The same image boots fine on `virt-8.2`, and on QEMU 11's plain `virt`.

**Repro.** Build the image as in Module 1.2, then boot it with `mkqnximage --run` on QEMU 11. Our workaround is `scripts/run-qemu.sh`: `-machine virt-8.2`, falling back to plain `virt` on a QEMU that doesn't know `virt-8.2`.

**Suggestion.** In `runimage`, check `qemu-system-aarch64 -machine help` and fall back to plain `virt` (or the newest `virt-*`) when the preset is missing, the same way it already checks the QEMU version for the CPU count.

---

## 5. The disk must be the first virtio device on the QEMU command line

**Symptom.** With our own QEMU command line, QNX booted but found no disk until we made the `virtio-blk-device` the first virtio device on the line.

**Cause.** The image's disk driver is started as `devb-virtio virtio smem=0xa003e00,irq=79` (`host/common/mkqnximage/qemu/snippets/definitions.type_qemu`, line 32). That is the virtio-mmio slot QEMU's `virt` board gives the *first* virtio device on the command line. The network driver doesn't have this problem: it is started with `-m fdt -d vtnet_mmio` and finds its device in the device tree. `mkqnximage`'s own `runimage` puts the disk first, so its users never notice. Everyone who writes their own QEMU line does, and on QEMU 11 or macOS you have to (notes 4 and 6, and the Linux-only bridge networking).

**Repro.** In `scripts/run-qemu.sh`, put any other virtio device (for example the `-netdev`/`-device virtio-net-device` pair) above `-device virtio-blk-device,drive=drv0`, and boot.

**Suggestion.** Let `devb-virtio` find its device in the FDT as the network driver does, if it can. If not, a comment next to `__DEVB_OPTS__`, and a line in the QEMU target docs: "the virtio disk must be the first virtio device".

---

## 6. `-accel hvf` on Apple Silicon aborts with `Assertion failed: (isv)`

**Symptom.** On an Apple M3, booting the ARM64 image with `-accel hvf` aborts QEMU with `Assertion failed: (isv)`. With `-accel tcg` the same image boots in seconds, at the cost of software emulation's speed and timing noise.

**Cause (our understanding).** When a guest touches a device register under Apple's hypervisor, QEMU has to emulate the access from the trap's syndrome register. For some instruction forms (typically load/store pair or writeback) the ISV ("instruction syndrome valid") bit is clear, QEMU's HVF backend can't decode the access, and it asserts. Some MMIO access in QNX's boot path is such an instruction. We didn't identify which one.

**Repro.** `QEMU_ACCEL=hvf scripts/run-qemu.sh` on an Apple Silicon Mac (Module 1.4).

**Suggestion.** A line in the QEMU target docs that HVF on Apple Silicon is not supported and TCG is the way to go. If it's practical, using plain single-register loads and stores for device access in the `startup-qemu-virt` and virtio paths would make hardware virtualization possible on Apple Silicon. Macs are a large share of developer laptops.

---

## 7. `qnxsoftwarecenter_clt` suggests a flag that doesn't exist

**Symptom.** When the license key wasn't activated yet, the baseline install failed with:

```text
License key is not activated. Use -activateLicenseKey to add and activate a license key
```

This version of `qnxsoftwarecenter_clt` has no `-activateLicenseKey`.

**Cause.** The message seems to predate a rename. `-addLicenseKey` adds *and* activates the key, and `-listLicenseKeys` then reports `Activated`.

**Repro.** Module 1.1, Linux route: run `-mirrorBaseline qnx800 -installBaseline com.qnx.qnx800` before `-addLicenseKey`.

**Suggestion.** Change the message to name `-addLicenseKey`.

---

*Feedback on these notes is welcome as an issue on this repository. Thank you for QNX Everywhere and the free non-commercial license, without which none of this would exist.*
