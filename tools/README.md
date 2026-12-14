# tools/

`README.md` is the codelab. `to_claat.py` turns it into the format of the official
[QNX codelabs](https://qnx.github.io/codelabs/) (Markdown rendered by QNX's fork of
Google's claat), so the two never drift apart. Re-run it after every README change.

```bash
# once: mermaid-cli for the diagrams, and claat built from QNX's fork
npm install @mermaid-js/mermaid-cli            # gives node_modules/.bin/mmdc
git clone https://github.com/qnx/tools.git && (cd tools/claat && go build -o ~/bin/claat .)

# every time
MMDC=node_modules/.bin/mmdc python3 tools/to_claat.py            # -> codelab/qnx8-self-healing-ipc.md + diagram PNGs
MMDC=node_modules/.bin/mmdc python3 tools/to_claat.py --render   # ...and claat export -> docs/ (GitHub Pages)
```

What the converter guarantees, and checks on every run:

* every fenced block in the README except Mermaid (all the real outputs, commands and code)
  appears **byte for byte** in `codelab/qnx8-self-healing-ipc.md`; with `--render`, also in the
  `<pre>` blocks of the rendered `docs/qnx8-self-healing-ipc/index.html`. It exits non-zero otherwise;
* the metadata block follows `markdown/markdown-template.md` in [qnx/codelabs](https://github.com/qnx/codelabs);
* one step per `## Module N` section, with `Duration:` = reading + hands-on minutes from the
  README's "Modules and time" table, so a new module only needs its section and its table row;
* `<details>` blocks become plain Linux / macOS / Windows (untested) subsections, and the
  "🔍 under the hood" / "⚠️ Pitfall" callouts become claat's positive / negative asides;
* Mermaid diagrams are rendered to PNG; their sources stay in `codelab/diagrams/*.mmd`, and a PNG
  is re-rendered only when its source changes.

`docs/js/` holds Google's codelab-elements (Apache 2.0), copied unchanged from QNX's codelabs
site, which the claat export loads from `../js/`.
