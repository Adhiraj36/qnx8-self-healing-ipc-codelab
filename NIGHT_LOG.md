# Night log — Session B (codelab / tutorial)

**Submission drafts (secret gist, DEVPOST.md + VIDEO_SCRIPT.md): https://gist.github.com/Adhiraj36/ca05aa686ea51d250c60f8fe57062821**

Session B owns this repo. Session A owns the QNX VM and the FaultLab repo.
Hard rules: never touch the VM; FaultLab edits only under `mcp/` on branch
`feat/mcp` (worktree at `~/faultlab-mcp`); never invent output; features stop
06:30 IST, pushes done by 08:00 IST (Dec 15).

Resume protocol after a context reset: read this file top to bottom, then
`git log --oneline -15`, then continue at the first unchecked task.

## Status

- [x] B1 hygiene (clone URL, FaultLab links, top block) — 9dbfd1e; hosted link pending B3
- [x] B2 tools/to_claat.py -> codelab/qnx8-self-healing-ipc.md, Mermaid PNGs, claat render clean — 90cbbf7
- [x] B3 GitHub Pages + homepage + topics — LIVE at https://adhiraj36.github.io/qnx8-self-healing-ipc-codelab/qnx8-self-healing-ipc/ (04:02); README link + repo homepage set; topics added
- [x] B4 upstream PR to qnx/codelabs — https://github.com/qnx/codelabs/pull/158 (fork Adhiraj36/codelabs, branch qnx8-self-healing-ipc)
- [ ] B5 Module 6 pickup (check every ~45 min; ship without it at 06:30)
- [x] B6 FIELD_NOTES.md — 053cf9d + A3 control result folded into note 1 (23:45)
- [x] B7 FaultLab mcp/ (feat/mcp): MCP server, SKILL.md, mock tests, TESTING.md — origin/feat/mcp @0aeb70b (rebased on v2 3160d16), 25/25 on mock, TESTED ON MOCK ONLY
- [x] B8 DEVPOST.md + VIDEO_SCRIPT.md (local, NOT committed)

## Log (IST)

- 23:05 Dec 14 — Started. Repo clean at 3f750b9. FaultLab at ~/faultlab, A is on
  branch `v2` with uncommitted edits (backend.sh, deploy.sh, run_qnx.sh): do not
  touch that tree. Tooling: go 1.27.1, node 24, python 3.14, gh logged in as Adhiraj36.
- 23:06 — B7 handed to a forked agent (worktree ~/faultlab-mcp, branch feat/mcp,
  upstream unset so a bare push can't hit v2; mock on a port != 9090).
- 23:08 — B1 pushed (9dbfd1e). Author in codelab metadata = "Adhiraj36" (GitHub login);
  GitHub profile name is "Adhiraj Deshmukh" — switch METADATA["authors"] in
  tools/to_claat.py if a real name is wanted.
- 23:13 — B2 pushed (90cbbf7). Tools: claat built from qnx/tools (go build) into the
  scratchpad; mermaid-cli 12.2.0 via npm in the scratchpad (MMDC=.../mmdc). Re-run:
  `MMDC=<mmdc> python3 tools/to_claat.py --render --claat <claat>`. 8 steps, 35 blocks
  byte-identical (md and HTML). Headless Chromium QA: all 8 steps, 3 images, 1280 + 390 px,
  only error a missing favicon. Categories "Getting Started, Real-Time & IPC".
- 23:17 — B3 BLOCKER. Pages built fine, but the account's user site repo
  `Adhiraj36/adhiraj36.github.io` (only CNAME + README) sets custom domain zenrai.me.
  GitHub therefore redirects every project site to zenrai.me/<repo>/, and zenrai.me is
  served by Cloudflare (personal site, no GitHub headers) -> 404. Mirrors tested:
  raw.githack (browser interstitial page), jsDelivr + Statically (serve HTML as text/plain):
  none usable. Did NOT change the user's personal-site config. Sent a desktop
  notification asking. THE FIX (user, 10 s): github.com/Adhiraj36/adhiraj36.github.io ->
  Settings -> Pages -> Custom domain -> Remove (optionally add an index.html that
  redirects to https://zenrai.me so github.io still lands there). Then the codelab is at
  https://adhiraj36.github.io/qnx8-self-healing-ipc-codelab/qnx8-self-healing-ipc/
- 23:18 — A's ~/faultlab/NIGHT_LOG.md + PLAN.md appeared. Messaged A (cross-session): Pages
  redirect issue, Module 6 rules (pull --rebase; only step5-hostage-rescue/, README, verify-all.sh,
  NIGHT_LOG append; add a "Modules and time" row). A confirmed; A3 control result ETA ~03:30.
  A's VM is on ssh :2223 / agent :9090; the codelab's own VM (pid 97399) holds :2222 — untouched.
- 23:21 — B6 FIELD_NOTES.md pushed (053cf9d). Checked against QNX 8.0 docs: name_attach() page
  DOES list _NTO_CHF_UNBLOCK and TimerTimeout() page DOES say UNBLOCK channels keep REPLY-blocked
  clients, so note 2 is framed as "documented, but split across pages". Experiment D's channel has
  no UNBLOCK flag, so D is framed as an open question. ham_action_notify_pulse() page says
  nothing about pulse priority. SDP refs: qemu/runimage:124 (virt-4.2),
  qemu/snippets/definitions.type_qemu:32 (devb-virtio smem=0xa003e00,irq=79).
- 23:22 — B4 PR opened: qnx/codelabs#158. Locally in the fork: claat export OK,
  generate-codelabs.js 21 codelabs / 0 warnings, node --test 41/41 pass; our card renders
  first on their landing page with a new "Real-Time & IPC" topic. Fork clone lives in the
  scratchpad (re-clone github.com/Adhiraj36/codelabs branch qnx8-self-healing-ipc if gone).
  To update the PR after Module 6: copy codelab/*.md + *.png into markdown/qnx8-self-healing-ipc/,
  commit, push to that branch.
- 23:25 — Run records: scripts/qnx.sh QNX_LOG=<log> offline re-check; runs/2026-12-12-readme
  (from README blocks) + runs/2026-12-14-2044 (raw build/verify.log, file times 20:44:59–20:45:43).
  runs/recheck.sh: 8/8 PASS; README check blocks recomputed identically. Run 2 reproduces
  Experiment D (worst 1968 ms, same pidin picture). Pushed 55525fe; PR #158 branch synced (3f475d4).
- 23:26 — Asked A to do Module 6 in its own clone (not this working tree). Background watcher
  (scratchpad/watch.sh 45) wakes me on: step5 on origin/main, A3 result, Pages 200, or 45 min.
- 23:26 — B7 fork finished; verified by me: only mcp/ changed, no secrets, mock refuses :9090,
  `cd ~/faultlab-mcp/mcp && .venv/bin/python -m unittest discover -s tests` -> 18/18 OK.
  Commits aff8da5 abb3494 f54829c 6379beb 25c7bc9 on origin/feat/mcp. Untested pending A:
  success paths of get_graph_history / inject_hostage / inject_inversion, detections, telemetry
  frames, the skill end to end. Live test for A (in mcp/TESTING.md):
  `cd ~/faultlab-mcp/mcp && FAULTLAB_PORT=9090 FAULTLAB_REPO=$HOME/faultlab .venv/bin/python tests/live_check.py --out /tmp/mcp-live.json`
  NOTE: feat/mcp branches from a3c3f61 (not A's latest v2): rebase/merge onto v2 before any PR.
- 23:29 — B8 drafts written (DEVPOST.md, VIDEO_SCRIPT.md; local, in .git/info/exclude). Official
  rules (qnx.devpost.com): categories Robotics & Medical / Automotive & Mobility / Low-level Software /
  Developer Tooling & Host Tools / Open-Source Contribution & Ports; FaultLab -> Developer Tooling &
  Host Tools. Criteria: Technological Implementation, Design, Potential Impact, Innovation & AI
  Creativity. Video < 3 min, public YouTube. Judges include John Hanam (DevRel), Cris Sinnott.
- 23:30 — B3: verified the Pages deployment itself by fetching from GitHub's Pages IP with
  Host: zenrai.me through a local proxy: headless Chromium, all 8 steps + 3 images load, only a
  favicon 404. So once the user removes the custom domain from adhiraj36.github.io, the URL
  https://adhiraj36.github.io/qnx8-self-healing-ipc-codelab/qnx8-self-healing-ipc/ works as is.
- 23:45 — A3 control result arrived early (A's v2 3160d16; evidence docs/evidence/a3-*.txt on v2).
  E (SIGSTOP + hog 12, SEND-blocked): timeout fires, stalled 50/s. F (no hog): same. REPLY-blocked on a
  STOPPED server (flags 0 or FIXED_PRIORITY): released at 51-53 ms. D reproduced (worst 1973959 us).
  => only "REPLY-blocked on a READY server starved by a hog" is not released. FIELD_NOTES note 1
  rewritten with a 5-row control table + links to FaultLab v2 evidence (all 200). README Module 5's
  D text is A's to update (A4), per agreement.
- 23:55 — B7 follow-up verified: feat/mcp rebased onto origin/v2 (3160d16), 7 mcp/-only commits
  (63ff0d3..0aeb70b), force-pushed to feat/mcp only (main/v2 untouched). 25/25 unittest OK (re-run by me).
  Mock now replays A1–A3 recordings; tools match v2's real syntax; new server_monitor tool; SKILL.md
  worked example quotes only recorded output (spot-checked pids/ms against docs/evidence on v2).
  Still untested: live agent, sporadic hog, hostage plain/fixed (wire only), DEADLOCK/LONG_BLOCK,
  run_smoke vs v2 smoke_test.py, skill end to end. Watcher restarted (25 min).
- 00:40 — Adhiraj: shared 5-hour limit hit (resets 04:00); user away until 18:00. New rules: no more
  subagents, no more B7 re-syncs (feat/mcp frozen at 4d14898 on v2 f73e74a, 26/26 on mock); custom
  domain removed; B5 one pass only; B8 after A merges to main -> secret gist "FaultLab submission
  drafts", URL at top of this log; hard stop 16:00 IST.
- 04:02 — Limit reset. Live URL 200; headless Chromium: 8/8 steps, 3/3 images, only favicon 404.
  README top link + `gh repo edit --homepage` done; PR #158 body gets a live-preview line.
  Module 6 not on origin/main yet; faultlab main still a3c3f61 (v2 not merged).
- 04:18 — B8 done. FaultLab main = v2 merged + tag v2.0-hackathon (0e55d64; A's "6 PM HANDOFF").
  DEVPOST.md + VIDEO_SCRIPT.md finalized from A's README Resilience Matrix (every cell from docs/evidence):
  crash 13–41 ms; hostage 1957 ms -> 153–159 ms (server-monitor), detect 37–88 ms; inversion 101–102
  misses/1.97 s -> 5–9/≤2.8 ms, detect 166–344 ms; starvation 100–101 -> 0–1 (sporadic), STARVATION
  429–445 ms incl. io-sock/devb-virtio; flood@20 100 misses, STARVATION 413–414 ms, flood@8 0 misses;
  smoke 13/13 exit 0. Fixed two draft errors against main: smoke_test.py has no --junit, and the
  prio-20 flood is a passing contrast check, not a FAIL. 31 links checked: 26 file links all exist on
  main (23 line links also checked to contain the API named), web links 200. MCP mentioned only in
  "What's next", no link (feat/mcp not on main). Video narration 354 words, ≤ 2.4 words/s per row.
  Only ⟪YouTube URL⟫ left for Adhiraj. Secret gist (public=false): https://gist.github.com/Adhiraj36/ca05aa686ea51d250c60f8fe57062821

## 2026-12-15 04:20 IST: Module 6 added by the FaultLab session (Session A)
- New: `step5-hostage-rescue/` (holder.c 25 lines, client.c 37 lines, Makefile shipping `server-monitor`,
  verify.sh, 5 checks); README Module 6 "When a server holds you hostage: unblock pulses and
  server-monitor", a Modules-and-time row (15 min / 5 min), a "What you'll measure" row, layout line;
  `verify-all.sh` runs step 5; Module 5's Experiment D explanation now uses the A3 control results.
- Runs on FaultLab's VM (port 2223): 57/2007/166 ms, 57/2002/161 ms, and a full verify-all run
  (all five PASS, step 5: 53/2013/158 ms). Saved in runs/; `runs/recheck.sh` passes on all of them.
- **Session B: please re-run your converter** (codelab/ was not touched by me; neither were docs/,
  tools/ nor FIELD_NOTES.md).
- 04:23 — B5 done (one pass) on A's Module 6 (32e3a13): runs/recheck.sh all PASS (incl. A's 2026-12-15
  runs); to_claat.py -> 9 steps, 40 blocks byte-identical (md + HTML). README: Module 6 got the
  **Folder:**/**Goal:** lines the other modules have (its Overview/Congratulations bullets were empty),
  Time row -> 2¼ h / 3¾ h from the modules table; to_claat: no dangling ': ' for goal-less modules.
  9120d46 pushed; Pages built 9120d46; live headless check 9/9 steps, 3/3 images (favicon 404 only).
  PR #158: fork 912a993 (markdown/ only; claat ok, generate 0 warnings, 41/41 tests); body -> "Six
  modules, about 3¼ hours", item 6 with the README's 57 / 2007 / 166 ms, "40 blocks". Gist DEVPOST ->
  "six modules". Remaining: watch faultlab main for number changes until 16:00, else done.
- 04:25 — FaultLab main 067f74a (A): smoke_test.py 20 checks + --junit (a9-smoke-v2-checks.txt: 20/20);
  feat/mcp merged (5e750e5, mcp/ only); MCP live: a9-mcp-live-check.txt 8/8 PASS, -v2-faults-smoke 15/15
  PASS (0 FAIL; counted). qnx/ + build.sh unchanged since 0e55d64, so line links hold. Gist updated:
  20/20 + --junit, MCP moved from "What's next" to "What it does" (tools live-tested; skill not run end to
  end), tag reference dropped (v2.0-hackathon = 04:14 state, lacks these). 31 file links on main, 0 bad.
  Video: CI row says twenty checks + one MCP line, shot = TESTING.md section 2; 359 words.
  Did NOT flip mcp/TESTING.md on feat/mcp (A asked): Adhiraj froze feat/mcp at 00:40.
- 04:28 — FaultLab main 96d394e (A7 capture: live suite PASS 100/100, HAM 9.665 ms; README crash cell 9.7–41 ms).
  Gist: crash 9.7–41 ms, + recorded 100/100 run linked (docs/captures/…jsonl, on main). Hostage-row
  13–41 ms unchanged. Watcher re-armed until 16:00.
- 04:29 — A7 replay page live: https://adhiraj36.github.io/faultlab/ (200; capture line 2002 suite_result score 100, PASS). Added to the gist DEVPOST For judges ("Try it without QNX").
- 04:38 — FaultLab main 87fc0ab (A: Matrix panel e58e3d3, replay link, handoff). Gist: HOSTAGE claim softened
  (fired 37–88 ms when the hold was long enough to be sampled; a ~155 ms server-monitor rescue can go
  undetected, as in the recorded run), Matrix panel + screenshot linked (on main), capture length dropped
  (74/75/80 s in different places), What's next: v2 faults as suite phases. Video note: no detection claim
  for the server-monitor take.
- 04:43 — FaultLab main 1426f31: NIGHT_LOG only (A wrapped up, FaultLab VM shut down 04:38); no number
  changes, gist unchanged. All of B1–B8 done; Session B stops here (no watcher re-armed). For Adhiraj:
  record the video (VIDEO_SCRIPT in the gist), add the YouTube URL; decide on mcp/TESTING.md banner
  ("tested on mock" on main, live pass in docs/evidence/a9-mcp-live-check*.txt); the codelab VM was
  never touched by B and may still be running (see the end-of-session message).
