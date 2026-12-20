"""Check Git paths without reading or executing repository files."""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from typing import NamedTuple

VERSION = "0.2.0"
DEVICE = re.compile(r"(?:con|prn|aux|nul|(?:com|lpt)[1-9\u00b9\u00b2\u00b3])", re.I)
INVALID = re.compile(r'[<>:"\\|?*\x00-\x1f]')
DEMO = ["docs/Start.md", "Docs/start.md", "src/AUX.txt", "assets/icon?.png",
        "setup", "SETUP/config.json", "notes/caf\u00e9", "notes/cafe\u0301"]


class Finding(NamedTuple):
    rule: str
    path: str
    other: str = ""


def scan(paths, max_path=0):
    """Return stable, deduplicated findings. Paths use Git's slash separator."""
    issues = set()
    seen = {}
    checked_dirs = set()
    for path in sorted(set(paths)):
        if max_path and len(path.encode("utf-16-le", "surrogatepass")) // 2 > max_path:
            issues.add(Finding("path-budget", path))
        parts = path.split("/")
        key = []
        prefix = ""
        for i, part in enumerate(parts):
            prefix = prefix + "/" + part if i else part
            if not part or part in (".", ".."):
                issues.add(Finding("invalid-path", path))
                break
            leaf = i == len(parts) - 1
            key.append(unicodedata.normalize("NFC", part.rstrip(" .").casefold()))
            if not leaf:
                if prefix in checked_dirs:
                    continue
                checked_dirs.add(prefix)
            if any(0xDC80 <= ord(c) <= 0xDCFF for c in part):
                issues.add(Finding("non-utf8", prefix))
            if DEVICE.fullmatch(part.split(".")[0].rstrip(" ")):
                issues.add(Finding("device-name", prefix))
            if INVALID.search(part):
                issues.add(Finding("invalid-character", prefix))
            if part.endswith((" ", ".")):
                issues.add(Finding("trailing-dot-space", prefix))
            if len(part.encode("utf-8", "surrogateescape")) > 255:
                issues.add(Finding("component-bytes", prefix))
            original, was_leaf = seen.setdefault("/".join(key), (prefix, leaf))
            if leaf != was_leaf:
                issues.add(Finding("file-directory", prefix, original))
            elif prefix != original:
                issues.add(Finding("name-collision", prefix, original))
    return sorted(issues)


def git_paths(repo, revision=None):
    args = (["ls-files", "--cached", "-z", "--full-name", "--", ":/"] if revision is None else
            ["ls-tree", "-rz", "--name-only", "--full-tree", "--end-of-options", revision])
    result = subprocess.run(["git", "-C", repo, *args], capture_output=True, check=True)
    return [p.decode("utf-8", "surrogateescape") for p in result.stdout.split(b"\0") if p]


def annotation(item):
    """Keep file names inside the message and escape workflow control characters."""
    message = ascii(item.path)
    if item.other:
        message += " conflicts with " + ascii(item.other)
    return f"::error title=CheckoutLint ({item.rule})::{message.replace('%', '%25')}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--repo", default=".", help="local Git repository")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action="store_true", help="scan built-in examples")
    source.add_argument("--ref", help="scan a Git tree instead of the index")
    source.add_argument("--stdin0", action="store_true", help="read NUL-separated paths")
    parser.add_argument("--base", help="show only findings absent from this Git tree")
    parser.add_argument("--max-path", type=int, default=0, help="relative UTF-16 units, 0 disables")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--github", action="store_true", help="emit GitHub Actions errors")
    output.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args(argv)
    if args.max_path < 0 or (args.demo and args.base):
        parser.error("use a nonnegative budget and omit --base with --demo")
    try:
        if args.demo:
            paths = DEMO
        elif args.stdin0:
            paths = [p.decode("utf-8", "surrogateescape")
                     for p in sys.stdin.buffer.read().split(b"\0") if p]
        else:
            paths = git_paths(args.repo, args.ref)
        findings = scan(paths, args.max_path)
        if args.base is not None:
            old = set(scan(git_paths(args.repo, args.base), args.max_path))
            findings = [f for f in findings if f not in old]
    except (OSError, subprocess.CalledProcessError) as exc:
        message = exc.stderr.decode(errors="replace") if getattr(exc, "stderr", None) else str(exc)
        print("checkoutlint:", ascii(message.strip()), file=sys.stderr)
        return 2
    report = dict(paths=len(set(paths)), findings=[f._asdict() for f in findings])
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.github:
        for finding in findings[:10]:
            print(annotation(finding))
        print(f"{report['paths']} paths checked, {len(findings)} findings (first 10 shown)")
    else:
        for rule, path, other in findings:
            print(rule, ascii(path), "conflicts with " + ascii(other) if other else "")
        print(f"{report['paths']} paths checked, {len(findings)} findings")
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
