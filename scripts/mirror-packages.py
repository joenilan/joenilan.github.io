#!/usr/bin/env python3
"""Mirror packages/ to apps.zombie.digital/downloads/packages/ with rsync over SSH.

Connects through an entry in ~/.ssh/config (rpi unless given), which names the
key and the pinned host key. The server takes no passwords and has no SFTP.
rsync uploads each file under a temporary name and renames it into place.
Packages and hashed metadata go first, the signed index files (repomd.xml,
InRelease, *.db) next, and files that are no longer in packages/ are removed
only after that, so clients never see an index that names a missing file.

Usage: scripts/mirror-packages.py [--ssh-host rpi] [--dry-run]
"""
import argparse
from pathlib import Path
import posixpath
import subprocess

LOCAL = Path(__file__).resolve().parents[1] / "packages"
INDEX = ["Packages", "Packages.gz", "repomd.xml", "repomd.xml.asc", "InRelease", "Release", "Release.gpg", "*.db*", "*.files*"]
SSH = "ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ssh-host", default="rpi", help="entry in ~/.ssh/config")
    parser.add_argument("--remote-root", default="/mnt/data/sites/apps/public/downloads/packages")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.remote_root
    if not root.startswith("/") or root == "/" or posixpath.normpath(root) != root:
        raise SystemExit("Remote root must be a normalized absolute directory")
    if args.ssh_host.startswith("-") or not any(LOCAL.glob("rpm/repodata/repomd.xml")):
        raise SystemExit("Nothing to mirror, or an unusable host")

    def rsync(title, *options):
        command = ["rsync", "-r", "--chmod=D755,F644", "--out-format=%o %n", "-e", SSH, *options,
                   *(["--dry-run"] if args.dry_run else []), f"{LOCAL}/", f"{args.ssh_host}:{root}/"]
        print(f"{title}{' (dry run)' if args.dry_run else ''}:", flush=True)
        subprocess.run(command, check=True)

    rsync("packages", "--size-only", *(f"--exclude={name}" for name in INDEX))
    rsync("indexes", "--checksum", "--delay-updates", "--include=*/", *(f"--include={name}" for name in INDEX), "--exclude=*")
    rsync("removed", "--delete", "--existing", "--ignore-existing")


if __name__ == "__main__":
    main()
