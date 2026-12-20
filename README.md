# CheckoutLint

Check whether the paths in a Git repository travel well across operating systems.
A Linux checkout can contain both `Docs/start.md` and `docs/Start.md`. On a
case-insensitive drive, those two files can land in the same place. CheckoutLint
checks the Git index or a tree directly, even if you cannot check out the branch.

## Try it

Use Python 3.10 or newer and a recent Git. No pip install or network access needed.
Download checkoutlint.py and run these commands from its folder.

```sh
python checkoutlint.py --demo
python checkoutlint.py --repo /path/to/project
python checkoutlint.py --repo /path/to/project --ref HEAD --json
```

The demo deliberately exits with code 1. Two of its six findings are

```text
device-name 'src/AUX.txt'
file-directory 'setup' conflicts with 'SETUP'
```

Rename the first file to something specific like `audio-input.txt`. For the
second, rename the file or directory so their names differ by more than case.
For a case-only rename use an unused intermediate name with git mv.

## Use in a project

Copy the script to the repository root. Stage your changes, then run

```sh
python checkoutlint.py --base HEAD
```

This compares the full index with the committed tree. It catches conflicts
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

Run `python -m unittest discover -s tests -v`. See [CONTRIBUTING.md](CONTRIBUTING.md)
for how to report platform differences or propose a rule. MIT licensed.
