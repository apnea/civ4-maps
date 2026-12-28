#!/usr/bin/env python3
"""Scan Civ4's Python logs for map-script failures.

In-game verification is this repo's final gate, and this tool is its
pass/fail signal: run it after generating a map in game. The game
appends load failures and tracebacks to its Logs directory - a map
script that fails to compile loads as nothing in the game (no
custom-option dropdown, bland default map), and only this log says so.

A byte bookmark per log (stored under the XDG state dir) makes each
run report only entries appended since the last check; the first run
records a baseline, because the logs hold years of history including
failures that later fixes retired. --all scans full history anyway.

The logs carry no timestamps, so the tool cannot date an entry: a
still-open game session started before a fix+deploy will keep
appending failures that quote the old source. Restart the game (or
close the session) before judging whether a fix took effect.

Usage: python3 tools/gamelog.py [--all]
Exit 1 when failures were reported, 0 when clean.
"""

import argparse
import glob
import json
import os
import re
import sys

LOG_NAMES = ["PythonErr.log", "PythonDbg.log"]
FAILURE = re.compile(
	r"Failed to load python module"
	r"|Traceback \(most recent call last\)"
	r"|SyntaxError|NameError|AttributeError|TypeError|IndexError|KeyError"
	r"|ERR: Call function \w+ failed"
)
MODULE = re.compile(r"\b([A-Za-z_]\w*)\.py\b")


def find_logs():
	hits = glob.glob(os.path.expanduser(
		"~/.wine/drive_c/users/*/My Documents/My Games/Beyond the Sword/Logs"))
	out = []
	for d in hits:
		for name in LOG_NAMES:
			path = os.path.join(d, name)
			if os.path.exists(path):
				out.append(path)
	return out


def bookmark_path():
	state = os.environ.get(
		"XDG_STATE_HOME", os.path.expanduser("~/.local/state"))
	return os.path.join(state, "civ4-maps-gamelog.json")


def load_bookmarks():
	try:
		with open(bookmark_path()) as fh:
			return json.load(fh)
	except (IOError, ValueError):
		return {}


def save_bookmarks(bookmarks):
	os.makedirs(os.path.dirname(bookmark_path()), exist_ok=True)
	with open(bookmark_path(), "w") as fh:
		json.dump(bookmarks, fh)


def main():
	parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	parser.add_argument("--all", action="store_true",
		help="scan full log history, ignoring the bookmark")
	args = parser.parse_args()

	logs = find_logs()
	if not logs:
		print("gamelog: no Civ4 Logs directory found")
		sys.exit(2)

	bookmarks = load_bookmarks()
	baseline = args.all is False and not bookmarks
	failed_lines = []
	scanned = []

	for path in logs:
		size = os.path.getsize(path)
		offset = 0 if args.all else bookmarks.get(path, 0)
		if baseline:
			bookmarks[path] = size
			scanned.append("%s: baseline %d bytes" % (os.path.basename(path), size))
			continue
		if size < offset:
			offset = 0 # log was truncated or rotated
		if size == offset:
			scanned.append("%s: no new bytes" % os.path.basename(path))
			continue
		with open(path, "r") as fh:
			fh.seek(offset)
			text = fh.read()
		# Hold back a trailing partial line until it is complete.
		cut = text.rfind("\n")
		bookmarks[path] = offset + (cut + 1 if cut >= 0 else 0)
		if cut >= 0:
			text = text[:cut + 1]
		scanned.append("%s: %d new bytes" % (os.path.basename(path), cut + 1))
		for line in text.splitlines():
			if FAILURE.search(line):
				failed_lines.append((os.path.basename(path), line.rstrip()))

	save_bookmarks(bookmarks)
	for line in scanned:
		print("gamelog: " + line)

	scripts = set()
	for _, line in failed_lines:
		scripts.update(MODULE.findall(line))
	if failed_lines:
		for logname, line in failed_lines:
			print("gamelog: FAIL (%s): %s" % (logname, line))
		if scripts:
			print("gamelog: FAIL - script(s) failing to load or erroring: %s"
				% ", ".join(sorted(scripts)))
		sys.exit(1)
	if baseline:
		print("gamelog: baseline recorded; failures appended from now on "
			"will be reported (--all scans history)")
	else:
		print("gamelog: OK - no script failures since last check")
	sys.exit(0)


main()
