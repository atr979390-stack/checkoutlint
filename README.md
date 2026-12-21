# CheckoutLint

[![Portability tests](https://github.com/atr979390-stack/checkoutlint/actions/workflows/check.yml/badge.svg)](https://github.com/atr979390-stack/checkoutlint/actions/workflows/check.yml)

Catch Git filenames that collide on another machine before a pull request lands.
CheckoutLint checks the entire staged tree, so a new file can collide with an
unchanged one. It reads Git paths locally and needs no third-party runtime packages.

**[Try the filename checker](https://atr979390-stack.github.io/checkoutlint/)** · [GitHub Marketplace](https://github.com/marketplace/actions/checkoutlint-path-portability) · [Report a false positive](https://github.com/atr979390-stack/checkoutlint/issues/new?title=Path%20check%20feedback)

Paste one path per line in the browser demo. Try `docs/Start.md` and
`docs/start.md` together, then rename one to see the warning disappear.
The demo processes paths locally and can generate a workflow for your repository.
It previews common conflicts. The CLI also checks non-UTF-8 names, path budgets
and additional Unicode case matches.

## Try the CLI without installing anything

Download [checkoutlint.py](https://raw.githubusercontent.com/atr979390-stack/checkoutlint/v0.2.0/checkoutlint.py)
and run it with Python 3.10+ and recent Git.

```sh
python checkoutlint.py --demo
python checkoutlint.py --repo /path/to/project
```

The demo intentionally exits with code 1. For example, `setup` and
`SETUP/config.json` cannot coexist when the filesystem treats both spellings
as the same name. Rename the file or directory. For a case-only rename,
use an unused intermediate name with `git mv`.

## GitHub Actions

Save this as `.github/workflows/paths.yml`. Use a Linux runner so it can
check out names that Windows would reject. The action requires Bash, Git and
Python 3.10+ on PATH. It reports up to ten errors plus the full finding count.

```yaml
name: Check filenames
on: [push, pull_request]
permissions:
  contents: read
jobs:
  filenames:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
        with:
          persist-credentials: false
      - uses: atr979390-stack/checkoutlint@v0.2.0
```

To check only new findings in a pull request, add `fetch-depth: 0` under
the checkout step's `with`, then add the following to the CheckoutLint step.

```yaml
        with:
          base: ${{ github.event.pull_request.base.sha }}
```

On push the empty base selects a full scan. Set `max-path: 200` in the same
block to apply a relative path budget. Pin actions to reviewed commit IDs
when your project requires immutable dependencies.

## Before committing

Add this entry under `repos` in `.pre-commit-config.yaml`, then run
`pre-commit install` and `pre-commit run checkoutlint --all-files`.

```yaml
repos:
  - repo: https://github.com/atr979390-stack/checkoutlint
    rev: v0.2.0
    hooks:
      - id: checkoutlint
```

The hook scans the Git index. For an established project with known warnings,
add `args: [--base, HEAD]` to the hook after the first commit.

## Command line

To install the command in a virtual environment, run

```sh
python -m pip install git+https://github.com/atr979390-stack/checkoutlint.git@v0.2.0
checkoutlint --base HEAD
checkoutlint --ref HEAD --json
```

## A real-world example

A test of [Linux revision 87b6975](https://github.com/torvalds/linux/tree/87b69755cfd30f028f8f8822a7f1ea88036f7d88)
reported 13 name collisions across 97,400 tracked paths. For example,
`include/uapi/linux/netfilter/xt_DSCP.h` and `xt_dscp.h` are distinct on
case-sensitive Linux filesystems. This is a portability observation about
that snapshot. The names may be intentional.

To reproduce from a Linux kernel clone containing that revision, run

```sh
checkoutlint --repo /path/to/linux --ref 87b69755cfd30f028f8f8822a7f1ea88036f7d88 --json
```

## Comparing revisions

The command `checkoutlint --base HEAD` compares the full index with the committed tree. It catches conflicts
between a new file and an unchanged one. To review an existing branch, use
`--ref HEAD --base origin/main` with both revisions available locally.
Baseline matching uses the exact rule and reported paths. Renaming the first
member of a group can cause an existing conflict to appear again.

For CI, run `python checkoutlint.py --json` after checkout on Linux. For an
uncheckoutable branch use `--ref` from an existing clone after fetching.
In a POSIX shell, `git ls-files -z | python checkoutlint.py --stdin0` accepts
NUL-delimited bytes. Prefer direct Git mode on Windows.

Exit codes are 0 for clean, 1 for findings and 2 for argument or Git errors.
JSON contains a unique path count in `paths` and a `findings` array. Each
finding includes `rule`, `path` and `other` (empty for a single path).

## Checks and limits

| Rule | What to review |
| --- | --- |
| name-collision | Components matching after stripping trailing dots/spaces, Unicode case folding and NFC normalization |
| file-directory | A file and folder sharing a normalized name |
| device-name | Windows device names such as NUL or COM1, including extensions |
| invalid-character | Windows punctuation or ASCII control characters |
| trailing-dot-space | Components ending in a dot or space |
| component-bytes | More than 255 bytes in one component |
| non-utf8 | Git path bytes that cannot be decoded as UTF-8 |
| invalid-path | Empty, dot or parent components in the input |
| path-budget | Optional relative length in UTF-16 units, e.g. --max-path 200 |

These are portability warnings. Actual filesystem behavior depends on the
volume and OS. The budget excludes the clone location. The tool checks tracked
names only, skips submodule contents and never follows symlinks. It holds the
path list in memory. Reports can contain sensitive filenames. Review before sharing.

## Development

Run `python -m unittest discover -s tests -v` and `python -m unittest test_integration -v` from the project root. See [CONTRIBUTING.md](CONTRIBUTING.md)
for how to report platform differences or propose a rule. MIT licensed.
