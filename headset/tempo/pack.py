"""Repackage the user's Godot 4.6 Android export for the ARM64 Linux player."""
import hashlib
from pathlib import Path
import struct
import sys
import zipfile


def project_settings(data):
    # Keep encoded Godot Variants intact. The editor helper isn't shipped.
    magic, count = struct.unpack_from("<4sI", data)
    if magic != b"ECFG":
        raise ValueError("expected Godot project.binary")
    entries = []
    offset = 8
    for _ in range(count):
        start = offset
        length, = struct.unpack_from("<I", data, offset)
        name = data[offset + 4:offset + 4 + length]
        offset += 4 + length
        size, = struct.unpack_from("<I", data, offset)
        offset += 4 + size
        if name != b"autoload/GDAIMCPRuntime":
            entries.append(data[start:offset])
    if offset != len(data):
        raise ValueError("unexpected project settings length")
    return struct.pack("<4sI", magic, len(entries)) + b"".join(entries)


def pack(apk, out):
    excluded = {"_cl_", ".godot/extension_list.cfg", "addons/godotopenxrvendors/plugin.gdextension"}
    assets = {path[7:]: path for path in apk.namelist()
              if path.startswith("assets/") and not path.endswith("/") and path[7:] not in excluded}
    if "project.binary" not in assets:
        raise ValueError("missing assets/project.binary")
    # PCK v3 uses offsets relative to the first payload, with a trailing index.
    out.write(bytes(128))
    index = bytearray(struct.pack("<I", len(assets)))
    for name, path in sorted(assets.items()):
        data = apk.read(path)
        if name == "project.binary":
            data = project_settings(data)
        key = name.encode()
        key += bytes(-len(key) % 4)
        index.extend(struct.pack("<I", len(key)) + key)
        index.extend(struct.pack("<QQ16sI", out.tell() - 128, len(data),
                                 hashlib.md5(data, usedforsecurity=False).digest(), 0))
        out.write(data)
        out.write(bytes(-len(data) % 16))
    directory = out.tell()
    out.write(index)
    out.seek(0)
    out.write(struct.pack("<4s5IQQ", b"GDPC", 3, 4, 6, 0, 2, 128, directory))


if __name__ == "__main__":
    with zipfile.ZipFile(sys.argv[1]) as apk, Path(sys.argv[2]).open("xb") as out:
        pack(apk, out)
