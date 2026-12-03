"""Conversions between [longitude, latitude] pairs and PostGIS points (SRID 4326)."""

import struct
from collections.abc import Sequence

from geoalchemy2.elements import WKBElement, WKTElement

SRID = 4326


def to_point(coordinates: Sequence[float]) -> WKTElement:
    longitude, latitude = coordinates
    return WKTElement(f"POINT({float(longitude)} {float(latitude)})", srid=SRID)


def point_coordinates(value: object) -> list[float] | None:
    """Return [x, y] (longitude, latitude) for a point read from or written to the database."""
    if value is None:
        return None
    if isinstance(value, WKTElement):
        wkt = value.data.split(";", 1)[-1]  # drop an "SRID=4326;" prefix
        x, y = wkt[wkt.index("(") + 1 : wkt.rindex(")")].split()
        return [float(x), float(y)]
    if isinstance(value, WKBElement):
        data = value.data
        raw = bytes.fromhex(data) if isinstance(data, str) else bytes(data)
        return _wkb_point(raw)
    raise TypeError(f"Not a point: {value!r}")


def _wkb_point(data: bytes) -> list[float]:
    endian = "<" if data[0] == 1 else ">"
    (geometry_type,) = struct.unpack_from(endian + "I", data, 1)
    if geometry_type & 0xFF != 1:
        raise ValueError("Geometry is not a point")
    offset = 5
    if geometry_type & 0x20000000:  # EWKB with an embedded SRID
        offset += 4
    x, y = struct.unpack_from(endian + "dd", data, offset)
    return [x, y]
