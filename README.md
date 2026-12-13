# CloneCheck

Catch filename conflicts before someone on your team hits them during checkout.
A Linux contributor can add both `Src/app.py` and `src/config.py`. On a
case-insensitive disk those directories can merge. CloneCheck reports the
conflicting directory names once, even if they contain hundreds of files.

## Run it

Copy [clonecheck.py](clonecheck.py) anywhere. You need Python 3.9+ and recent Git.
There are no Python packages to install. The tool reads Git metadata locally.

```sh
python3 clonecheck.py /path/to/repo
python3 clonecheck.py /path/to/repo --ref HEAD --json
```

With no path it checks the current repository. The default checks the entire
Git index, including staged additions. Untracked files are ignored. Use
`--ref` to examine a branch, tag or tree without checking it out.

Example output for three tracked paths including a reserved Windows name

```text
Windows device name: 'docs/AUX.md'
name collision: 'src' vs 'Src'
3 tracked paths, 2 findings
```

Rename the reserved file to something descriptive like `auxiliary.md`.
For a directory collision, check both directories on a case-sensitive disk,
move their contents under one spelling and update imports. Stage the changes
and rerun the check.

## Continuous integration

Copy the script into your repo and add this step after checkout on a Linux runner.

```yaml
- run: python3 clonecheck.py --ref HEAD
```

Exit codes are **0** for clean, **1** for findings and **2** for usage or Git errors.
JSON output has a file count in `files` and a `findings` array. Each entry includes
`rule`, `path` and a conflicting `other` path when applicable, otherwise null.

## Coverage

Checks include case and Unicode normalization collisions, file versus directory
conflicts, Windows device names, forbidden characters, trailing spaces or dots,
and names with invalid UTF-8. Unicode case folding and NFC approximate filesystem
behavior and can flag names that work on some disks. Path length, symlink targets
and submodule contents are outside the scope of this check.

## Contribute

Run `python3 -m unittest -v` on Linux or macOS. Include a minimal path list and
the expected result with a new rule or bug report. The integration test creates
a Windows-reserved filename in a temporary repository.

MIT licensed.
