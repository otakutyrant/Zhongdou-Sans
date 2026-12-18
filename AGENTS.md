# Purpose and scope

Zhongdou Sans provides a CJK punctuation fallback variable font centered on the
user's preference for square, centered Chinese punctuation and continuous
horizontal and vertical reading flow. Simplified Chinese and default shaping use
the intended centered forms. Sarasa is the primary mixing target; matching every
other font's visual alignment is outside the guarantee. The font does not
provide Han characters or serve as a general monospace face.

The project also owns reproducible font transformations, QA tools, generated
specimens, a Nix font package, and a separate framework-free static website.
Preserve the deliberately focused character set and OpenType surface rather than
restoring unrelated upstream features. `README.md` records the design intent and
supported behavior.

# Technical foundation

This project follows Tyrant conventions. Use framework-free Python 3.14,
JavaScript, CSS, HTML, Nushell, and Nix. uv manages Python libraries and
development tools through the root `pyproject.toml` and `uv.lock`; Nix flakes
provide the interpreter, standalone tools, rendering engines, and font
resources. Read [nurfile](nurfile) for the selected development tools and their
use.

Use Conventional Commits, reStructuredText Python docstrings, JSDoc for browser
JavaScript, Nushell help comments, and Nix RFC 145 documentation.

Use Nushell syntax for command pipelines and scripts. The project session
normally starts in Nushell with `.envrc` loaded. Run commands directly; do not
add `nu -c` or `direnv exec .` by default. Use `nu -c` only when the command
surface needs Nushell parsing, and use `direnv exec .` from the project root
only when `.envrc` has not loaded and a flake tool is missing from `PATH`.

sh and Bash are prohibited except for direnv's required `.envrc` syntax and the
narrowly annotated Nix stdenv phases and shell hook. Git's SSH-command interface
is also permitted within dependency setup.

Preserve the established tool choices: Biome owns JavaScript and CSS; authored
HTML and Nushell remain hand-formatted. Ruff owns Python formatting,
`nixfmt-tree` owns Nix formatting, and Prettier owns Markdown. The absence of a
Nushell formatter is an approved project exception. Do not introduce an
application framework or a Node dependency graph merely for this static site.

# Workflows

Read [Workflows](docs/Workflows.md) in full before changing the development
environment, tools, tasks, CI, deployment, architecture checks, or Panoptor.
Read [nurfile](nurfile) before running or changing workflows; it owns concrete
commands, composition, and usage guidance. Read
[Test coverage](docs/Test%20coverage.md) in full before planning or changing
tests.

Work from the repository root. Read `flake.nix`, `pyproject.toml`, and `uv.lock`
before changing the environment. `.envrc` loads the pinned Nix shell; install
the locked Python environment through Nur setup before builds or validation.
Layerer is an unpublished private development dependency pinned to a Git commit
in `pyproject.toml` and `uv.lock`. Local setup uses the developer's GitHub
access; CI supplies the dedicated read-only `LAYERER_DEPLOY_KEY` Actions secret
only to the setup step. Nur temporarily materializes it, verifies GitHub against
`tasks/github_known_hosts`, installs locked dependencies, and removes the key.
Never print it or add credentials to project files.

Fork pull requests do not receive this secret, so full validation requires an
authorized maintainer context. Keep that limitation visible rather than treating
unavailable architecture checks as passed.

Keep the stable nixpkgs pin aligned with dotfiles without creating an input
cycle: dotfiles consumes this font flake. Preserve renderer and fallback-font
pins to keep generated specimens reproducible.

`package.nix` intentionally uses Nix-managed Python/FontTools inside the font
derivation. This isolated distributable build does not use the development uv
environment or fetch Python dependencies. Read it and the relevant workflows
under `.github/workflows/` before changing packaging, release, or deployment.
Pages deployment uses GitHub's artifact and deployment actions; their required
platform interfaces remain in CI while project commands belong in `nurfile`.
Publication and deployment are explicit operations outside deterministic checks.

## Panoptor topology

Read the Panoptor portion of `nurfile` and `process-compose.yaml` before
operating or changing persistent roles. Use one isolated session per worktree,
with private runtime state and a Unix socket under `XDG_RUNTIME_DIR`. The site
port is derived from the absolute worktree path and may be overridden on
conflict. Roles cover Python, web, Nushell, and Nix checks plus the local site
server with HTTP readiness. There are no databases or GPU services.

Use Nur controls to inspect current state, readiness, and bounded logs and to
freshly rerun affected roles. Check exit codes, watch state, and timestamps; old
success is not evidence for later edits. Attaching and detaching leave the
session running. Stop temporary validation sessions after use. Do not run
concurrent writers to the same font, site, or specimen output; suspend the site
role before a separate full build/render gate that writes those outputs.

## Verification and rendering

Use Nur's focused tasks during development and its complete deterministic gate
before handoff when practical. Verify the built font, not just source data or
script intent, and rebuild before diagnosing renderer behavior.

- Use FontTools for bounds, metrics, components, and GSUB; HarfBuzz shaping for
  selected glyphs and advances; and focused renders for visual assessment.
- Exercise the real Chromium demo or site after substitution, metric, or layout
  changes. A cropped screenshot may demonstrate a defect but cannot by itself
  verify the fix.
- Put vertical punctuation beside Han characters so displacement within the em
  is visible, and test default and extreme weights.
- Do not infer one renderer from another. Chromium, GTK/Pango, and Kitty have
  different shaping and fallback behavior, and a computed CSS family does not
  prove which physical face rendered a character.
- Emoji fonts may include ordinary digits for keycap sequences, so fallback
  order can affect plain digits.
- Custom line breaking is valid for the intended inscription layout, but must
  not compensate for faulty glyph geometry.

# Implementation details

Read the relevant sections of the [Comments guide](docs/Comments%20guide.md)
before writing or reviewing source comments. Use `nur comments list` to review
labels and tracking status. Pylint checks labeled Python comments for format.
Review meaning, freshness, and other languages manually.

Read [Documentation](docs/Documentation.md) in full before implementing or
refactoring source contracts and comments;
[Domain errors](docs/Domain%20errors.md) before changing failure identities,
propagation, or translation; [Module layers](docs/Module%20layers.md) before
adding, moving, renaming, or refactoring modules; and
[Resource ownership](docs/Resource%20ownership.md) before changing direct
external-resource access.

Read `pyproject.toml` and `tools/__init__.py` before changing Python source
layout, dependencies, resource ownership, or convention checks. The initializer
declares ordered script layers without re-exporting APIs. Layerer compiles those
contracts for native Import Linter and cycle checks. Installed Pylint payloads
under `tools/tyrant_*` are excluded from the application contract and
application lint/type-check scopes; their manifests identify the managed tooling
copies. Resource rules check only configured syntactic expressions; aliases,
dynamic filesystem paths, and font-object operations still require semantic
review. No custom layer enforcement is claimed for JavaScript, Nushell, or Nix.

## Source and generated artifacts

- `fonts/variable/ZhudouSansVF.ttf` is the automated build input; `source/`
  contains font-editor and historical references, not automated inputs.
- `demo/` owns the compact README specimen; `site/` owns the public homepage.
  Keep their responsibilities distinct.
- Derived fonts, website output, QA images, and temporary specimens belong under
  ignored `build/`.
- `images/demo.png`, `images/Title.light.svg`, and `images/Title.dark.svg` are
  tracked generated outputs. Regenerate them through their owning Nur task,
  review the diff, and never repair stale output by editing the files directly.
- Read `LICENSE` before changing distribution, naming, embedding, or derivative
  behavior. Do not change license declarations or reserved-font-name behavior
  without an explicit request.
- basedpyright is strict by default. Keep file-local basic-mode allowances
  limited to FontTools' dynamic OpenType interfaces. The wheel's compiled
  `iup_delta` callable has a narrow Pylint import allowance; do not extend it to
  ordinary project imports.

## Font-editing invariants

- Trace the complete shaping path before changing a glyph: Unicode `cmap`,
  default glyphs, language-specific `locl`, vertical `vert`, variation
  selectors, and GSUB lookup order may select different outlines. A code point
  alone does not identify what renders.
- Keep glyph geometry in the font. CSS may select language, writing mode, and
  line breaking, but must not use transforms, offsets, or spacing to disguise
  faulty outlines or metrics.
- Treat ink bounds, advance width, side bearings, vertical origin, and vertical
  advance as separate quantities. Centering an outline does not imply changing
  its full-width advance.
- When moving a base glyph, inspect every referencing composite. Rotated
  vertical composites may turn horizontal movement into movement on another
  axis; update dependent geometry and both metric directions deliberately.
- Apply edits to every variable-font master and inspect variation deltas.
  Transformations must be idempotent and reject unexpected upstream bounds
  rather than stacking silently.
- Check paired punctuation together in horizontal and vertical shaping, at
  default and extreme weights, and for every relevant language system.
- Preserve the deliberately small OpenType surface. Do not restore unrelated
  inherited features or removed characters while repairing `locl` or `vert`.
