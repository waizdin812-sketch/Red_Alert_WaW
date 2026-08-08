import struct


CSF_LABEL = 0x4C42414C
CSF_STRING = 0x53545220
CSF_STRING_W = 0x53545257


class CSFFile:

    def __init__(self):
        self.labels = {}

    # -----------------------------
    # 基础读取
    # -----------------------------

    def read_int(self, data, offset):
        v = struct.unpack_from("<I", data, offset)[0]
        return v, offset + 4

    def read_bytes(self, data, offset, size):
        return data[offset:offset+size], offset + size

    # -----------------------------
    # 字符串读取
    # -----------------------------

    def read_string(self, data, offset):
        length, offset = self.read_int(data, offset)
        s = data[offset:offset+length].decode("latin1").lower()
        offset += length
        return s, offset

    def read_wstring(self, data, offset):
        length, offset = self.read_int(data, offset)

        chars = []

        for i in range(length):

            wchar = struct.unpack_from("<H", data, offset)[0]
            offset += 2

            c = (~wchar) & 0xff
            chars.append(chr(c))

        return "".join(chars), offset

    # -----------------------------
    # 读取 CSF
    # -----------------------------

    def load(self, path):

        with open(path, "rb") as f:
            data = f.read()

        offset = 0

        header = struct.unpack_from("<4sIIIII", data, offset)
        offset += 24

        magic, flags1, count1, count2, zero, flags2 = header

        if magic != b" FSC":
            raise Exception("Not a CSF file")

        print("Labels:", count1)

        for i in range(count1):

            label_id, offset = self.read_int(data, offset)
            flags, offset = self.read_int(data, offset)

            name, offset = self.read_string(data, offset)

            value = ""
            extra = ""

            if flags & 1:

                string_type, offset = self.read_int(data, offset)

                value, offset = self.read_wstring(data, offset)

                if string_type == CSF_STRING_W:
                    extra, offset = self.read_string(data, offset)

            self.labels[name] = (value, extra)

        return self.labels

    # -----------------------------
    # 写入 CSF
    # -----------------------------

    def encode_wstring(self, s):

        arr = bytearray()

        arr += struct.pack("<I", len(s))

        for c in s:
            wchar = 0xff00 | (~ord(c) & 0xff)
            arr += struct.pack("<H", wchar)

        return arr

    def encode_string(self, s):

        b = s.encode("latin1")
        return struct.pack("<I", len(b)) + b

    def save(self, path):

        data = bytearray()

        data += struct.pack(
            "<4sIIIII",
            b" FSC",
            3,
            len(self.labels),
            len(self.labels),
            0,
            0
        )

        for name, (value, extra) in self.labels.items():

            data += struct.pack("<I", CSF_LABEL)
            data += struct.pack("<I", 1)

            data += self.encode_string(name)

            if extra:
                data += struct.pack("<I", CSF_STRING_W)
            else:
                data += struct.pack("<I", CSF_STRING)

            data += self.encode_wstring(value)

            if extra:
                data += self.encode_string(extra)

        with open(path, "wb") as f:
            f.write(data)


# -----------------------------
# 示例
# -----------------------------

if __name__ == "__main__":

    csf = CSFFile()

    data = csf.load("ra2md.csf")

    for i, (k, v) in enumerate(data.items()):
        print(k, "=", v[0])
        if i > 20: 
            break

    # 修改字符串
    # csf.labels["UI:OK"] = ("确认", "")

    # 保存
    # csf.save("test.csf")  # 保存到 test.csf