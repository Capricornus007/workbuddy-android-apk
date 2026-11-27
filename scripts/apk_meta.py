#!/usr/bin/env python3
"""從 APK 的二進位 AndroidManifest.xml 提取 package / versionName / versionCode。

只用標準庫，GitHub Actions 的 ubuntu runner 自帶 python3 即可跑，不需要 Android SDK。
"""
import json
import struct
import sys
import zipfile

RES_STRING_POOL_TYPE = 0x0001
RES_XML_TYPE = 0x0003
RES_XML_START_ELEMENT_TYPE = 0x0102

TYPE_STRING = 0x03
TYPE_INT_DEC = 0x10
TYPE_INT_HEX = 0x11


def _len8(data, o):
    b = data[o]
    if b & 0x80:
        return ((b & 0x7F) << 8) | data[o + 1], o + 2
    return b, o + 1


def _len16(data, o):
    v = struct.unpack_from("<H", data, o)[0]
    if v & 0x8000:
        return ((v & 0x7FFF) << 16) | struct.unpack_from("<H", data, o + 2)[0], o + 4
    return v, o + 2


def parse_axml(data):
    if struct.unpack_from("<H", data, 0)[0] != RES_XML_TYPE:
        raise ValueError("不是二進位 AndroidManifest.xml")
    total = struct.unpack_from("<I", data, 4)[0]
    strings = []
    found = {}
    pos = 8
    while pos + 8 <= min(total, len(data)):
        ctyp, hsize, csize = struct.unpack_from("<HHI", data, pos)
        if csize < 8 or pos + csize > len(data):
            break
        if ctyp == RES_STRING_POOL_TYPE:
            count = struct.unpack_from("<I", data, pos + 8)[0]
            flags = struct.unpack_from("<I", data, pos + 16)[0]
            strings_start = struct.unpack_from("<I", data, pos + 20)[0]
            utf8 = bool(flags & 0x100)
            base = pos + strings_start
            for i in range(count):
                off = struct.unpack_from("<I", data, pos + hsize + 4 * i)[0]
                p = base + off
                if utf8:
                    _, p = _len8(data, p)
                    n, p = _len8(data, p)
                    strings.append(data[p:p + n].decode("utf-8", "replace"))
                else:
                    n, p = _len16(data, p)
                    strings.append(data[p:p + n * 2].decode("utf-16-le", "replace"))
        elif ctyp == RES_XML_START_ELEMENT_TYPE:
            name_idx = struct.unpack_from("<I", data, pos + hsize + 4)[0]
            attr_start = struct.unpack_from("<H", data, pos + hsize + 8)[0]
            attr_size = struct.unpack_from("<H", data, pos + hsize + 10)[0]
            attr_count = struct.unpack_from("<H", data, pos + hsize + 12)[0]
            tag = strings[name_idx] if name_idx < len(strings) else ""
            # attributeStart 是相對 attrExt 起點（= pos + hsize）的偏移，不是 chunk 絕對偏移
            ap = pos + hsize + attr_start
            for i in range(attr_count):
                o = ap + i * attr_size
                aname = struct.unpack_from("<I", data, o + 4)[0]
                raw = struct.unpack_from("<I", data, o + 8)[0]
                dtype = data[o + 15]
                dval = struct.unpack_from("<I", data, o + 16)[0]
                key = strings[aname] if aname < len(strings) else ""
                if tag == "manifest" and key in ("package", "versionName", "versionCode"):
                    if dtype == TYPE_STRING:
                        val = strings[dval] if dval < len(strings) else ""
                    elif dtype in (TYPE_INT_DEC, TYPE_INT_HEX):
                        val = dval
                    elif raw != 0xFFFFFFFF:
                        val = strings[raw] if raw < len(strings) else ""
                    else:
                        val = None
                    found[key] = val
        pos += csize
    return found


def main():
    apk = sys.argv[1]
    with zipfile.ZipFile(apk) as z:
        manifest = z.read("AndroidManifest.xml")
    meta = parse_axml(manifest)
    out = {
        "package": meta.get("package"),
        "versionName": str(meta.get("versionName")) if meta.get("versionName") is not None else None,
        "versionCode": meta.get("versionCode"),
    }
    if not out["versionName"] or not out["package"]:
        print("json=" + json.dumps(out, ensure_ascii=False))
        raise SystemExit("無法從 AndroidManifest.xml 提取版本資訊")
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
