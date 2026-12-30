#!/usr/bin/env python3
"""#2501 one world's release files from its built dist: <id>.world.zip (deterministic: same files, same bytes), .sha256, .source.

  bundle.py <id> <dist dir> <out dir> <source commit>
"""
import hashlib
import os
import sys
import zipfile


def bundle(wid, dist, out, commit):
    if not os.path.isfile(os.path.join(dist, "index.html")):
        raise SystemExit("%s: %s has no index.html" % (wid, dist))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, wid + ".world.zip")
    files = sorted(os.path.relpath(os.path.join(d, f), dist).replace(os.sep, "/") for d, _, names in os.walk(dist) for f in names)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in files:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(os.path.join(dist, name), "rb") as f:
                z.writestr(info, f.read())
    with open(path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    with open(path + ".sha256", "w") as f:
        f.write("%s  %s.world.zip\n" % (digest, wid))
    with open(path + ".source", "w") as f:
        f.write(commit + "\n")
    return path, digest


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    print("%s %s" % bundle(*sys.argv[1:]))
