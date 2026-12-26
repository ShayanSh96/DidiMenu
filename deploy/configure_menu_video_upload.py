#!/usr/bin/env python3
"""Raise only the DIDI main site's existing Nginx upload limit to 60 MiB."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone

SITE_NAME = re.compile(r"(?m)^[ \t]*server_name[ \t]+didispaces\.com[ \t]+www\.didispaces\.com;[ \t]*(?:#[^\n]*)?$")
LIMIT = re.compile(
    r"(?m)(^[ \t]*server_name[ \t]+didispaces\.com[ \t]+www\.didispaces\.com;[ \t]*(?:#[^\n]*)?\n"
    r"(?:[ \t]*(?:#[^\n]*)?\n)*[ \t]*client_max_body_size[ \t]+)(20[mM]|60[mM])([ \t]*;)"
)


def find_config(dump):
    candidates = set()
    current = None
    for line in dump.splitlines():
        if line.startswith("# configuration file ") and line.endswith(":"):
            current = line[len("# configuration file "):-1]
        elif current and SITE_NAME.fullmatch(line):
            candidates.add(Path(current).resolve())
    matches = []
    for path in candidates:
        source = path.read_text(encoding="utf-8")
        found = list(LIMIT.finditer(source))
        matches.extend((path, source, m) for m in found)
    if len(matches) != 1:
        raise RuntimeError("Could not uniquely locate the main site's existing 20M/60M upload directive. No changes made.")
    return matches[0]


def atomic_write(path, data):
    fd, filename = tempfile.mkstemp(prefix=".didi-nginx-", dir=path.parent)
    temp = Path(filename)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        stat = path.stat()
        os.chown(temp, stat.st_uid, stat.st_gid)
        shutil.copystat(path, temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    if os.geteuid() != 0:
        raise SystemExit("Run with sudo.")
    dump = subprocess.run(["nginx", "-T"], check=True, capture_output=True, text=True).stdout
    path, source, match = find_config(dump)
    if match.group(2).upper() == "60M":
        subprocess.run(["nginx", "-t"], check=True)
        subprocess.run(["systemctl", "reload", "nginx"], check=True)
        print(f"Already configured: {path} (60M). Nginx reloaded.")
        return
    original = path.read_bytes()
    if original.decode("utf-8") != source:
        raise RuntimeError("Configuration changed during inspection. Retry without other changes.")
    updated = (source[:match.start(2)] + "60M" + source[match.end(2):]).encode("utf-8")
    backup_dir = Path("/var/backups/didi-site")
    backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = backup_dir / f"nginx-{datetime.now(timezone.utc):%Y%m%d-%H%M%S-%f}.conf"
    shutil.copy2(path, backup)
    backup.chmod(0o600)
    print(f"Backup: {backup}", flush=True)
    atomic_write(path, updated)
    try:
        subprocess.run(["nginx", "-t"], check=True)
        subprocess.run(["systemctl", "reload", "nginx"], check=True)
    except BaseException:
        atomic_write(path, original)
        subprocess.run(["nginx", "-t"], check=False)
        subprocess.run(["systemctl", "reload", "nginx"], check=False)
        raise
    print(f"Updated {path}: 20M -> 60M. Nginx reloaded.")


if __name__ == "__main__":
    main()
