# Night log — Session B (codelab / tutorial)

Session B owns this repo. Session A owns the QNX VM and the FaultLab repo.
Hard rules: never touch the VM; FaultLab edits only under `mcp/` on branch
`feat/mcp` (worktree at `~/faultlab-mcp`); never invent output; features stop
06:30 IST, pushes done by 08:00 IST (Dec 15).

Resume protocol after a context reset: read this file top to bottom, then
`git log --oneline -15`, then continue at the first unchecked task.

## Status

- [ ] B1 hygiene (clone URL, FaultLab links, top block)
- [ ] B2 tools/to_claat.py -> codelab/qnx8-self-healing-ipc.md, Mermaid PNGs, claat render clean
- [ ] B3 GitHub Pages + homepage + topics
- [ ] B4 upstream PR to qnx/codelabs
- [ ] B5 Module 6 pickup (check every ~45 min; ship without it at 06:30)
- [ ] B6 FIELD_NOTES.md
- [ ] B7 FaultLab mcp/ (feat/mcp): MCP server, SKILL.md, mock tests, TESTING.md
- [ ] B8 DEVPOST.md + VIDEO_SCRIPT.md (local, NOT committed)

## Log (IST)

- 23:05 Dec 14 — Started. Repo clean at 3f750b9. FaultLab at ~/faultlab, A is on
  branch `v2` with uncommitted edits (backend.sh, deploy.sh, run_qnx.sh): do not
  touch that tree. Tooling: go 1.27.1, node 24, python 3.14, gh logged in as Adhiraj36.
