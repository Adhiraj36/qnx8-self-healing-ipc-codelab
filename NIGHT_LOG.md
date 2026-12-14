# Night log — Session B (codelab / tutorial)

Session B owns this repo. Session A owns the QNX VM and the FaultLab repo.
Hard rules: never touch the VM; FaultLab edits only under `mcp/` on branch
`feat/mcp` (worktree at `~/faultlab-mcp`); never invent output; features stop
06:30 IST, pushes done by 08:00 IST (Dec 15).

Resume protocol after a context reset: read this file top to bottom, then
`git log --oneline -15`, then continue at the first unchecked task.

## Status

- [x] B1 hygiene (clone URL, FaultLab links, top block) — 9dbfd1e; hosted link pending B3
- [x] B2 tools/to_claat.py -> codelab/qnx8-self-healing-ipc.md, Mermaid PNGs, claat render clean — 90cbbf7
- [~] B3 GitHub Pages + homepage + topics — Pages enabled (main /docs, built), topics added; LIVE URL BLOCKED, see 23:17
- [ ] B4 upstream PR to qnx/codelabs
- [ ] B5 Module 6 pickup (check every ~45 min; ship without it at 06:30)
- [ ] B6 FIELD_NOTES.md
- [ ] B7 FaultLab mcp/ (feat/mcp): MCP server, SKILL.md, mock tests, TESTING.md
- [ ] B8 DEVPOST.md + VIDEO_SCRIPT.md (local, NOT committed)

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
