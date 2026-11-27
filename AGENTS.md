# AGENTS.md: shelly-blu-clock

Public repo (MIT). A CLI that sets the clock on Shelly BLU H&T Display ZB sensors over Bluetooth with bleak; all code
is in `src/shelly_blu_clock/__init__.py`, user docs in `README.md`. Being public: no MAC addresses, hostnames, room
names, IPs or other details of the author's home in code, tests, docs or commit messages; commits use the GitHub
noreply email (set in this repo's git config).

## Commands

- Setup: `uv sync`, then `uvx pre-commit install` (installs the pre-commit and pre-push hooks).
- All checks: `uvx pre-commit run --all-files`. Tests: `uv run pytest` (`--cov` for coverage).
- Add a dependency with `uv add <pkg>` (`uv add --dev <pkg>` for tooling); never edit `uv.lock` by hand.

## Conventions

- Python is managed by uv (`.python-version`); don't use system pip or create venvs by hand.
- Python lint and type rules live in `pyproject.toml` (ruff `ALL` minus a short ignore list; ty with every rule as an
  error); JS/TS/JSON/CSS rules in `biome.json`. Fix the code rather than adding `# noqa` / `# ty: ignore` / `biome-ignore`; when an ignore is really needed, give the specific code and a reason.
- `.gitignore` is default-deny: a new top-level file or directory stays untracked until you add `!name` (and `!/dir/**`)
  for it. Exclusions go after the includes (later patterns win).
- Don't bypass hooks with `--no-verify`. If a hook is wrong, fix its config.
- Commit small, with a body that says why. Push only when asked.
