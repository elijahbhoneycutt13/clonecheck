"""Check Git paths for cross-platform checkout hazards."""
import argparse
import json
import subprocess
import sys
import unicodedata

DEVICES = {"con", "prn", "aux", "nul", "conin$", "conout$"} | {
    prefix + digit for prefix in ("com", "lpt") for digit in "123456789¹²³"
}


def scan(paths):
    """Return deterministic findings for slash-separated repository paths."""
    seen = {}
    findings = set()
    for path in sorted(paths):
        parts = path.split("/")
        parent = ""
        for index, name in enumerate(parts):
            prefix = parent + name
            if name.endswith((" ", ".")):
                findings.add(("trailing space or dot", prefix, ""))
            if name.partition(".")[0].rstrip(" ").lower() in DEVICES:
                findings.add(("Windows device name", prefix, ""))
            if any(c in '<>:"\\|?*' or ord(c) < 32 for c in name):
                findings.add(("invalid Windows character", prefix, ""))
            if any(0xdc80 <= ord(c) <= 0xdcff for c in name):
                findings.add(("non-UTF-8 name", prefix, ""))
            # Compare directories too, even when their children differ.
            key = unicodedata.normalize("NFC", prefix.casefold())
            kind = "file" if index == len(parts) - 1 else "directory"
            original, previous = seen.setdefault(key, (prefix, kind))
            if original != prefix:
                rule = "file/directory conflict" if previous != kind else "name collision"
                findings.add((rule, prefix, original))
            parent = prefix + "/"
    return [dict(rule=rule, path=path, other=other or None)
            for rule, path, other in sorted(findings)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".", help="Git working tree")
    parser.add_argument("--ref", help="check a committed tree instead of the index")
    parser.add_argument("--json", action="store_true", help="print machine-readable output")
    args = parser.parse_args(argv)
    command = (["ls-tree", "-rz", "--full-tree", "--name-only", "--end-of-options", args.ref]
               if args.ref is not None else ["ls-files", "-z", "--full-name", "--cached", "--", ":/"])
    try:
        data = subprocess.check_output(["git", "-C", args.repo] + command)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"Cannot read Git paths: {error}", file=sys.stderr)
        return 2
    paths = {p.decode("utf-8", "surrogateescape") for p in data.split(b"\0") if p}
    results = scan(paths)
    if args.json:
        print(json.dumps({"files": len(paths), "findings": results}, indent=2))
    else:
        for item in results:
            other = " vs " + ascii(item["other"]) if item["other"] else ""
            print(f"{item['rule']}: {ascii(item['path'])}{other}")
        print(f"{len(paths)} tracked paths, {len(results)} findings")
    return int(bool(results))


if __name__ == "__main__":
    sys.exit(main())
