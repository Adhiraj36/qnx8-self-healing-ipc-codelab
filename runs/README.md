# Run records

Runs of the codelab's `verify.sh` steps on QNX 8.0, kept as the logs the steps wrote, so anyone can check that the outputs in the codelab come from real runs and that they pass the codelab's own checks.

| Run | What it is | Where it came from |
|---|---|---|
| [`2026-12-12-readme/`](2026-12-12-readme/) | The run the README and the codelab show | the output blocks in `README.md`, cut at `== Checks` (build and copy lines left out, as in the README). Module 3's `ls -l /dev/name/local/` dates it 2026-12-12 |
| [`2026-12-14-2044/`](2026-12-14-2044/) | A later full run, not shown in the README | the raw `build/verify.log` of each step, written back to back on 2026-12-14 between 20:44:59 and 20:45:43 IST (file times), on the codelab's VM booted at 20:44 |
| [`2026-12-15-step5-readme/`](2026-12-15-step5-readme/) | The Module 6 run the README shows | the raw `build/verify.log` of `step5-hostage-rescue` on 2026-12-15 around 04:15 IST, on FaultLab's QNX 8.0 VM (same image recipe, ssh port 2223) |
| [`2026-12-15-0419/`](2026-12-15-0419/) | A full `verify-all.sh` run, all five steps | the raw `build/verify.log` of each step, 2026-12-15 04:18–04:19 IST, on FaultLab's QNX 8.0 VM |

Both ran on the same setup: QNX SDP 8.0 (qcc 12.2.0), `aarch64le` image from `mkqnximage`, QEMU 11.1.4 with TCG on an Apple M3 Mac.

## Re-check them yourself

No QNX target is needed. With `QNX_LOG` set, `scripts/qnx.sh` skips build, deploy and run, and the step's own checks judge the saved log:

```bash
runs/recheck.sh                                                   # every run, every step
QNX_LOG=runs/2026-12-14-2044/step4-chaos-verification.log ./step4-chaos-verification/verify.sh
```

Both runs pass all 30 checks. For the README run, the recomputed `== Checks` blocks are identical, line for line, to the ones printed in the README.

## The two runs side by side

| Step | Measurement | 12 Dec (README) | 14 Dec 20:44 |
|---|---|---|---|
| Module 2 | average round trip, 1000 `MsgSend`s | 72.3 µs | 42.5 µs |
| Module 3 | samples stalled during the 1 s freeze | 52 | 52 |
| Module 4 | HAM restarts (two kills) | 10.89, 11.56 ms | 9.50, 10.25 ms |
| Module 4 | restart with `--pitfall`, and `hamwatch`'s priority afterwards | 289.39 ms, 253 | 8.78 ms, 253 |
| Module 5 A | flood at prio 8: messages in 2 s, sensor deadlines missed | 17,617, 0 | 32,139, 0 |
| Module 5 B | flood at prio 20: sensor samples stalled | 99 | 99 |
| Module 5 C | hog at 12, inheritance on: deadlines missed | 2 | 0 |
| Module 5 D | hog at 12, inheritance off: deadlines missed, worst response | 101, 1978 ms | 100, 1968 ms |
| Module 5 D | `pidin` mid-hog | `sensor 15f REPLY`, `controller 10r READY` | `sensor 15f REPLY`, `controller 10r READY` |

The behaviour repeats exactly; the timings move with the host's load, as the codelab warns. Run 2's 8.78 ms `--pitfall` restart fits the codelab's reading of run 1's 289 ms one: a host pause, not the pitfall.
