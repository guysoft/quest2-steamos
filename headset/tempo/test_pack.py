import io
import struct
import zipfile

import pytest

from pack import pack, project_settings


def test_linux_pack():
    def setting(name, value):
        return struct.pack("<I", len(name)) + name + struct.pack("<I", len(value)) + value

    scene = setting(b"application/run/main_scene", b"\0\xffmenu")
    cfg = b"ECFG\x02\0\0\0" + setting(b"autoload/GDAIMCPRuntime", b"unused") + scene
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(), "w") as apk:
        apk.writestr("assets/project.binary", cfg)
        apk.writestr("assets/.godot/extension_list.cfg", b"android")
        apk.writestr("assets/level", b"abc")
        apk.writestr("classes.dex", b"android")
        pack(apk, out)
    data = out.getvalue()
    assert data.startswith(b"GDPC")
    base, directory = struct.unpack_from("<QQ", data, 24)
    assert struct.unpack_from("<I", data, directory) == (2,)
    assert data[base:base+3] == b"abc"
    pos = data.index(b"project.binary", directory) + 16
    offset, size = struct.unpack_from("<QQ", data, pos)
    assert data[base+offset:base+offset+size] == b"ECFG\x01\0\0\0" + scene


def test_damaged_project():
    with pytest.raises(ValueError):
        project_settings(b"ECFG\x01\0\0\0\x01\0\0\0X\x04\0\0\0!")
