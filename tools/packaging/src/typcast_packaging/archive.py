"""Deterministic archives for the release artifacts.

A release artifact must be the same on every platform and in every build, so
the writer fixes everything that the file system would otherwise decide:

- The member order is the sorted order of the names.
- The member metadata is fixed: no modification time, no owner, and one mode.
- The gzip header carries no modification time and no file name.
- The compression level is fixed.

The wheel of the Python SDK is a zip file, and the source distribution of the
Python SDK and the package of the TypeScript SDK are gzip-compressed tarballs.
The zip file carries the modification time of every member and the system that
wrote it, so the writer sets both to fixed values.

The publisher of the schema bundle has its own writer for the archive of the
bundle. The two writers are separate, because the two archives hold different
files and use different formats, and because the publisher must stay usable
without the packaging tool.
"""

from __future__ import annotations

import struct
import tarfile
import zipfile
import zlib
from io import BytesIO

# The compression level of the gzip stream. The level is fixed, so that two
# builds of the same content produce the same bytes.
COMPRESSION_LEVEL = 9

# The mode of every member of an archive.
FILE_MODE = 0o644

# The gzip header of an archive. It carries no modification time and no name
# of the original file.
GZIP_HEADER = b"\x1f\x8b\x08\x00" + struct.pack("<I", 0) + b"\x02\xff"

# The modification time of every member of a zip file. The format of a zip
# file starts at the year 1980, so that is the earliest value it holds.
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)

# The system that wrote a member of a zip file. The value 3 names Unix, and
# the writer sets it on every platform, so that the bytes of the archive do
# not depend on the system that built it.
ZIP_SYSTEM = 3


def gzip_stream(payload: bytes) -> bytes:
    """Returns the gzip stream of a payload.

    The header is written by hand, so the bytes depend only on the payload
    and not on the Python version or on the clock.
    """
    compressor = zlib.compressobj(
        COMPRESSION_LEVEL,
        zlib.DEFLATED,
        -zlib.MAX_WBITS,
    )
    body = compressor.compress(payload) + compressor.flush()
    trailer = struct.pack("<I", zlib.crc32(payload) & 0xFFFFFFFF)
    trailer += struct.pack("<I", len(payload) & 0xFFFFFFFF)
    return GZIP_HEADER + body + trailer


def tar_stream(members: list[tuple[str, bytes]]) -> bytes:
    """Returns the tar archive of the given members."""
    buffer = BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, payload in sorted(members):
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            info.mtime = 0
            info.mode = FILE_MODE
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.type = tarfile.REGTYPE
            archive.addfile(info, BytesIO(payload))
    return buffer.getvalue()


def zip_stream(members: list[tuple[str, bytes]]) -> bytes:
    """Returns the zip archive of the given members."""
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in sorted(members):
            info = zipfile.ZipInfo(filename=name, date_time=ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = ZIP_SYSTEM
            info.external_attr = FILE_MODE << 16
            archive.writestr(info, payload)
    return buffer.getvalue()


def gzip_tar(members: list[tuple[str, bytes]]) -> bytes:
    """Returns the gzip-compressed tar archive of the given members."""
    return gzip_stream(tar_stream(members))
