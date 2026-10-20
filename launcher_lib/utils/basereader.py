import struct
import os
import time
from pathlib import Path
import zlib
import numpy as np
import cv2
from PIL import Image
import ctypes
import psutil
# import win32api

# 已拆分到子模块，此处 re-export 以保持向后兼容
from launcher_lib.utils.formats.palette import load_pal, load_vpl_from_bytes, load_vpl
from launcher_lib.utils.codec import decode40 as _decode40_fn, decode80 as _decode80_fn
from launcher_lib.utils.mix.crypto import BlowfishWW as _BlowfishWW, get_blowfish_key as _get_blowfish_key

# from pymem import Pymem


class MixReader:

    INDEX_ENTRY_SIZE = 12

    # ==========================
    # TS CRC TABLE (Westwood)
    # ==========================
    TS_CRC_TABLE = [
        0x00000000,0x77073096,0xEE0E612C,0x990951BA,
        0x076DC419,0x706AF48F,0xE963A535,0x9E6495A3,
        0x0EDB8832,0x79DCB8A4,0xE0D5E91E,0x97D2D988,
        0x09B64C2B,0x7EB17CBD,0xE7B82D07,0x90BF1D91,
        0x1DB71064,0x6AB020F2,0xF3B97148,0x84BE41DE,
        0x1ADAD47D,0x6DDDE4EB,0xF4D4B551,0x83D385C7,
        0x136C9856,0x646BA8C0,0xFD62F97A,0x8A65C9EC,
        0x14015C4F,0x63066CD9,0xFA0F3D63,0x8D080DF5,
        0x3B6E20C8,0x4C69105E,0xD56041E4,0xA2677172,
        0x3C03E4D1,0x4B04D447,0xD20D85FD,0xA50AB56B,
        0x35B5A8FA,0x42B2986C,0xDBBBC9D6,0xACBCF940,
        0x32D86CE3,0x45DF5C75,0xDCD60DCF,0xABD13D59,
        0x26D930AC,0x51DE003A,0xC8D75180,0xBFD06116,
        0x21B4F4B5,0x56B3C423,0xCFBA9599,0xB8BDA50F,
        0x2802B89E,0x5F058808,0xC60CD9B2,0xB10BE924,
        0x2F6F7C87,0x58684C11,0xC1611DAB,0xB6662D3D,
        0x76DC4190,0x01DB7106,0x98D220BC,0xEFD5102A,
        0x71B18589,0x06B6B51F,0x9FBFE4A5,0xE8B8D433,
        0x7807C9A2,0x0F00F934,0x9609A88E,0xE10E9818,
        0x7F6A0DBB,0x086D3D2D,0x91646C97,0xE6635C01,
        0x6B6B51F4,0x1C6C6162,0x856530D8,0xF262004E,
        0x6C0695ED,0x1B01A57B,0x8208F4C1,0xF50FC457,
        0x65B0D9C6,0x12B7E950,0x8BBEB8EA,0xFCB9887C,
        0x62DD1DDF,0x15DA2D49,0x8CD37CF3,0xFBD44C65,
        0x4DB26158,0x3AB551CE,0xA3BC0074,0xD4BB30E2,
        0x4ADFA541,0x3DD895D7,0xA4D1C46D,0xD3D6F4FB,
        0x4369E96A,0x346ED9FC,0xAD678846,0xDA60B8D0,
        0x44042D73,0x33031DE5,0xAA0A4C5F,0xDD0D7CC9,
        0x5005713C,0x270241AA,0xBE0B1010,0xC90C2086,
        0x5768B525,0x206F85B3,0xB966D409,0xCE61E49F,
        0x5EDEF90E,0x29D9C998,0xB0D09822,0xC7D7A8B4,
        0x59B33D17,0x2EB40D81,0xB7BD5C3B,0xC0BA6CAD,
        0xEDB88320,0x9ABFB3B6,0x03B6E20C,0x74B1D29A,
        0xEAD54739,0x9DD277AF,0x04DB2615,0x73DC1683,
        0xE3630B12,0x94643B84,0x0D6D6A3E,0x7A6A5AA8,
        0xE40ECF0B,0x9309FF9D,0x0A00AE27,0x7D079EB1,
        0xF00F9344,0x8708A3D2,0x1E01F268,0x6906C2FE,
        0xF762575D,0x806567CB,0x196C3671,0x6E6B06E7,
        0xFED41B76,0x89D32BE0,0x10DA7A5A,0x67DD4ACC,
        0xF9B9DF6F,0x8EBEEFF9,0x17B7BE43,0x60B08ED5,
        0xD6D6A3E8,0xA1D1937E,0x38D8C2C4,0x4FDFF252,
        0xD1BB67F1,0xA6BC5767,0x3FB506DD,0x48B2364B,
        0xD80D2BDA,0xAF0A1B4C,0x36034AF6,0x41047A60,
        0xDF60EFC3,0xA867DF55,0x316E8EEF,0x4669BE79,
        0xCB61B38C,0xBC66831A,0x256FD2A0,0x5268E236,
        0xCC0C7795,0xBB0B4703,0x220216B9,0x5505262F,
        0xC5BA3BBE,0xB2BD0B28,0x2BB45A92,0x5CB36A04,
        0xC2D7FFA7,0xB5D0CF31,0x2CD99E8B,0x5BDEAE1D,
        0x9B64C2B0,0xEC63F226,0x756AA39C,0x026D930A,
        0x9C0906A9,0xEB0E363F,0x72076785,0x05005713,
        0x95BF4A82,0xE2B87A14,0x7BB12BAE,0x0CB61B38,
        0x92D28E9B,0xE5D5BE0D,0x7CDCEFB7,0x0BDBDF21,
        0x86D3D2D4,0xF1D4E242,0x68DDB3F8,0x1FDA836E,
        0x81BE16CD,0xF6B9265B,0x6FB077E1,0x18B74777,
        0x88085AE6,0xFF0F6A70,0x66063BCA,0x11010B5C,
        0x8F659EFF,0xF862AE69,0x616BFFD3,0x166CCF45,
        0xA00AE278,0xD70DD2EE,0x4E048354,0x3903B3C2,
        0xA7672661,0xD06016F7,0x4969474D,0x3E6E77DB,
        0xAED16A4A,0xD9D65ADC,0x40DF0B66,0x37D83BF0,
        0xA9BCAE53,0xDEBB9EC5,0x47B2CF7F,0x30B5FFE9,
        0xBDBDF21C,0xCABAC28A,0x53B39330,0x24B4A3A6,
        0xBAD03605,0xCDD70693,0x54DE5729,0x23D967BF,
        0xB3667A2E,0xC4614AB8,0x5D681B02,0x2A6F2B94,
        0xB40BBE37,0xC30C8EA1,0x5A05DF1B,0x2D02EF8D
    ]

    class Entry:
        def __init__(self, hash, offset, size):
            self.hash = hash
            self.offset = offset
            self.size = size

    # ==========================
    # 工具函数
    # ==========================

    @staticmethod
    def read_u16(b, o=0):
        return struct.unpack_from("<H", b, o)[0]

    @staticmethod
    def read_u32(b, o=0):
        return struct.unpack_from("<I", b, o)[0]

    @staticmethod
    def mix_hash_ts(name: str):
        crc = 0
        for ch in name:
            c = ord(ch)
            if 65 <= c <= 90:
                c += 32
            crc = MixReader.TS_CRC_TABLE[(crc ^ c) & 0xFF] ^ (crc >> 8)
        return crc & 0xffffffff

    def filename_to_key(self, name: str):

        name = name.upper().replace("/", "\\")

        l = len(name)
        a = l & ~3

        if l & 3:
            name += chr(l - a)
            name += name[a] * (3 - (l & 3))

        return zlib.crc32(name.encode("latin1")) & 0xffffffff

    # ==========================
    # Reader
    # ==========================

    def __init__(self, data: bytes):
        self.data = data
        self.entries = []
        self.hash_map = {}
        self.parse()

    def _is_new_format(self):
        """判断是否为 RA/TS 新格式 MIX (带 flags 字段)"""
        # 新格式的前两个字节为 0x0000，后两个字节为 flags
        # flags 只有 bit 0 (checksum) 和 bit 1 (encrypted) 有意义
        first_word = self.read_u16(self.data, 0)
        return first_word == 0

    def parse(self):

        if self._is_new_format():
            # RA/TS 新格式: [0x0000:2][flags:2] + ...
            flags = self.read_u16(self.data, 2)
            is_encrypted = bool(flags & 0x02)

            if is_encrypted:
                # 加密 MIX: [0x0000:2][flags:2] + key_source(80) + encrypted_header
                key_source = self.data[4:84]
                bf_key = _get_blowfish_key(key_source)
                bf = _BlowfishWW(bf_key)

                enc_start = 84
                # 先解密第一个 8 字节块获取 c_files 和 body_size
                first_block = bf.decipher(self.data[enc_start:enc_start + 8])
                count = self.read_u16(first_block, 0)
                body_size = self.read_u32(first_block, 2)

                # 计算需要解密的总大小 (header + index，向上取整到 8 字节)
                total_header_size = 6 + count * self.INDEX_ENTRY_SIZE
                enc_size = (total_header_size + 7) & ~7
                dec_header = bf.decipher(self.data[enc_start:enc_start + enc_size])

                body_offset = enc_start + enc_size

                for i in range(count):
                    off = 6 + i * self.INDEX_ENTRY_SIZE
                    h = self.read_u32(dec_header, off)
                    o = self.read_u32(dec_header, off + 4) + body_offset
                    s = self.read_u32(dec_header, off + 8)
                    entry = self.Entry(h, o, s)
                    self.entries.append(entry)
                    self.hash_map[h] = entry
            else:
                # 未加密 RA/TS MIX: [0x0000:2][flags:2] + header(6) + index
                count = self.read_u16(self.data, 4)
                index_offset = 10
                body_offset = index_offset + count * self.INDEX_ENTRY_SIZE

                for i in range(count):
                    off = index_offset + i * self.INDEX_ENTRY_SIZE
                    h = self.read_u32(self.data, off)
                    o = self.read_u32(self.data, off + 4) + body_offset
                    s = self.read_u32(self.data, off + 8)
                    entry = self.Entry(h, o, s)
                    self.entries.append(entry)
                    self.hash_map[h] = entry
        else:
            # TD/旧格式 MIX (无 flags): c_files(2) + body_size(4) + index
            count = self.read_u16(self.data, 0)
            index_offset = 6
            body_offset = index_offset + count * self.INDEX_ENTRY_SIZE

            for i in range(count):
                off = index_offset + i * self.INDEX_ENTRY_SIZE
                h = self.read_u32(self.data, off)
                o = self.read_u32(self.data, off + 4) + body_offset
                s = self.read_u32(self.data, off + 8)
                entry = self.Entry(h, o, s)
                self.entries.append(entry)
                self.hash_map[h] = entry

    def findini_write(self, name):
        key = self.filename_to_key(name)
        entry = self.hash_map[key]
        with open(f'{name}', 'wb') as f:
            f.write(self.read(entry))
        # info = self.read(entry).decode('utf-8')
        # return info
    
    def findini(self, name):
        from launcher_lib.utils.formats.ini import parse_ini
        key = self.filename_to_key(name)
        entry = self.hash_map[key]
        return parse_ini(self.read(entry))

    def findcsf(self, name):
        from launcher_lib.utils.formats.csf import parse_csf
        key = self.filename_to_key(name)
        entry = self.hash_map[key]
        return parse_csf(self.read(entry))

    def findmix(self, name: str):
        """从当前 mix 中提取嵌套的子 mix 文件，返回一个新的 MixReader 实例"""
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        sub_data = self.data[entry.offset: entry.offset + entry.size]
        return MixReader(sub_data)

    def read(self, entry):
        return self.data[entry.offset:entry.offset + entry.size]

    def extract_all(self, outdir, names=None, global_db_path=None):
        """解压 MIX 中全部条目到 outdir，优先使用真实文件名。

        参数
        ----
        outdir : str | Path
            输出目录，会自动创建。
        names : dict | None
            可选的 {hash: 文件名} 映射，优先级最高。
        global_db_path : str | Path | None
            全局 MIX 名称数据库路径（可选），存在时用于补充解析。

        解析策略（按优先级）：
          1. 调用方传入的 ``names`` 映射；
          2. mix 内嵌的 ``local mix database.dat``；
          3. 若 ``global_db_path`` 指向的文件存在，则用全局名称数据库；
        以上都无法解析的条目，回退为 ``{hash:08X}.bin``。

        返回
        ----
        int
            解压的条目数量。
        """
        out = Path(outdir)
        out.mkdir(parents=True, exist_ok=True)

        name_map = dict(names) if names else {}
        if not name_map:
            try:
                from launcher_lib.utils.mix.names import resolve_mix_names
                _gdb = Path(global_db_path) if global_db_path else None
                name_map = resolve_mix_names(self, _gdb)
            except Exception:
                name_map = {}

        for e in self.entries:
            raw = name_map.get(e.hash)
            if raw:
                # 名字可能含子目录（如 xxx/yyy.shp），转成系统路径并去掉绝对前缀
                rel = raw.replace('\\', '/').strip('/')
                dest = out / rel
            else:
                dest = out / f'{e.hash:08X}.bin'
            dest.parent.mkdir(parents=True, exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(self.read(e))
        return len(self.entries)
    
    def search_someone(self, outdir):

        Path(outdir).mkdir(exist_ok=True)
        
        for e in self.entries:

            name = f"{e.hash:08X}.bin"

            with open(Path(outdir) / name, "wb") as f:
                f.write(self.read(e))
    
    def findshp_fromfile(self, name: str):
        from launcher_lib.utils.formats.shp import parse_shp_oldformat
        with open(name, 'rb') as f:
            shp = f.read()
        return parse_shp_oldformat(shp, _decode40_fn, _decode80_fn)
    

    def findshp(self, name: str):
        from launcher_lib.utils.formats.shp import parse_shp_oldformat
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        shp = self.data[entry.offset: entry.offset + entry.size]
        return parse_shp_oldformat(shp, _decode40_fn, _decode80_fn)

    # ==========================
    # 新格式 SHP 解析（步兵序列 / 多帧动画）
    # ==========================

    @staticmethod
    @staticmethod
    def _decode_rle_ra2(data: bytes, offset: int, width: int, height: int):
        """委托 formats.shp._decode_rle_ra2（保留以兼容旧调用方）。"""
        from launcher_lib.utils.formats.shp import _decode_rle_ra2
        return _decode_rle_ra2(data, offset, width, height)

    def _parse_shp_newformat(self, shp_data: bytes):
        """委托 formats.shp.parse_shp_newformat（保留以兼容旧调用方）。"""
        from launcher_lib.utils.formats.shp import parse_shp_newformat
        return parse_shp_newformat(shp_data)

    def find_shplist(self, name: str):  # 委托 formats.shp.parse_shp_newformat
        """从 MIX 中提取新格式 SHP 文件（步兵序列 / 多帧动画）
        
        与 findshp 的区别:
          - findshp 用于旧格式 SHP（图标类，8字节帧索引，decode80/decode40 解压）
          - find_shplist 用于新格式 SHP（步兵序列等多帧动画，24字节帧索引，RLE 压缩）
        
        参数:
          name: SHP 文件名（如 'e1.shp'）
        返回:
          dict: {
              'canvas_width': int,       # 画布宽度
              'canvas_height': int,      # 画布高度
              'frames': [                # 帧列表（空帧为 None）
                  {'x': int, 'y': int, 'width': int, 'height': int, 'pixels': bytes} | None,
                  ...
              ]
          }
          找不到文件或解析失败返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None

        from launcher_lib.utils.formats.shp import parse_shp_newformat
        shp_data = self.data[entry.offset: entry.offset + entry.size]
        return parse_shp_newformat(shp_data)

    def find_shplist_fromfile(self, name: str):
        from launcher_lib.utils.formats.shp import parse_shp_newformat
        with open(name, 'rb') as f:
            shp_data = f.read()
        return parse_shp_newformat(shp_data)

    # ==========================
    # VXL 体素文件解析
    # ==========================

    @staticmethod
    def _parse_vxl(vxl_data: bytes):
        """委托 formats.vxl.parse_vxl（保留以兼容旧调用方）。"""
        from launcher_lib.utils.formats.vxl import parse_vxl
        return parse_vxl(vxl_data)


    def findvxl(self, name: str):
        """从 MIX 中提取并解析 VXL 体素模型文件
        
        参数:
          name: VXL 文件名（如 'ukltnk.vxl'）
        返回:
          dict: VXL 解析结果（结构见 _parse_vxl 文档），找不到或解析失败返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        vxl_data = self.data[entry.offset: entry.offset + entry.size]
        return self._parse_vxl(vxl_data)

    def findvxl_fromfile(self, name: str):
        """从外部文件读取并解析 VXL 体素模型文件
        
        参数:
          name: VXL 文件路径
        返回:
          dict: VXL 解析结果（结构见 _parse_vxl 文档），解析失败返回 None
        """
        with open(name, 'rb') as f:
            vxl_data = f.read()
        return self._parse_vxl(vxl_data)

    @staticmethod
    def _parse_hva(hva_data: bytes):
        """委托 formats.hva.parse_hva（保留以兼容旧调用方）。"""
        from launcher_lib.utils.formats.hva import parse_hva
        return parse_hva(hva_data)


    def findhva(self, name: str):
        """从 MIX 中提取并解析 HVA 动画文件
        
        参数:
          name: HVA 文件名（如 'ukltnk.hva'）
        返回:
          dict: HVA 解析结果（结构见 _parse_hva 文档），找不到或解析失败返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        hva_data = self.data[entry.offset: entry.offset + entry.size]
        return self._parse_hva(hva_data)

    @staticmethod
    def findhva_fromfile(path: str):
        """从外部文件读取并解析 HVA 动画文件
        
        参数:
          path: HVA 文件路径
        返回:
          dict: HVA 解析结果（结构见 _parse_hva 文档），解析失败返回 None
        """
        if not os.path.exists(path):
            return None
        with open(path, 'rb') as f:
            hva_data = f.read()
        return MixReader._parse_hva(hva_data)

    def extract_raw(self, name: str):
        """从 MIX 中提取文件的原始二进制数据
        
        参数:
          name: 文件名
        返回:
          bytes: 原始二进制数据，找不到返回 None
        """
        key = self.filename_to_key(name)
        entry = self.hash_map.get(key)
        if not entry:
            return None
        return self.data[entry.offset: entry.offset + entry.size]

    # ============================================================
    # C 库渲染器 - 高性能 VXL 渲染 (preload + render_tank_fast)
    # ============================================================
    _c_lib = None           # C 共享库实例（类级别缓存）
    _c_lib_loaded = False   # 是否已尝试加载
    _c_preloaded = False    # 是否已预加载数据

    @classmethod
    def _load_c_library(cls):
        """委托 render.vxl_render.VxlRenderer._load_c_library。"""
        from launcher_lib.utils.render.vxl_render import VxlRenderer
        return VxlRenderer._load_c_library()

    @classmethod
    def preload_vxl_files(cls, body_vxl_path, body_hva_path,
                          tur_vxl_path, tur_hva_path,
                          barl_vxl_path="", barl_hva_path="",
                          pal_path="", vpl_path=""):
        """委托 render.vxl_render.VxlRenderer.preload_vxl_files。"""
        from launcher_lib.utils.render.vxl_render import VxlRenderer
        return VxlRenderer.preload_vxl_files(
            body_vxl_path, body_hva_path,
            tur_vxl_path, tur_hva_path,
            barl_vxl_path, barl_hva_path,
            pal_path, vpl_path,
        )

    @classmethod
    def render_vxl_fast(cls, rotation_deg=0.0, turret_rotation_deg=0.0,
                        frame=0, canvas_size=256):
        """委托 render.vxl_render.VxlRenderer.render_vxl_fast。"""
        from launcher_lib.utils.render.vxl_render import VxlRenderer
        return VxlRenderer.render_vxl_fast(
            rotation_deg=rotation_deg,
            turret_rotation_deg=turret_rotation_deg,
            frame=frame,
            canvas_size=canvas_size,
        )

    @staticmethod
    def render_vxl(vxl_result, limb_index='all',
                   canvas_size=256, frame=0,
                   remap_color=None, light_dir=None,
                   rotation_deg=0.0,
                   hva_result=None,
                   extra_vxls=None, pal_path=None, vpl_path=None,
                   azimuth=None, elevation=None, scale=None,
                   bg_color=None, ambient=None, diffuse=None,
                   outline=None, external_palette=None, external_vpl=None,
                   turret_rotation_deg=0.0, crop=True):
        """委托 render.vxl_render.VxlRenderer.render_vxl。"""
        from launcher_lib.utils.render.vxl_render import VxlRenderer
        return VxlRenderer.render_vxl(
            vxl_result, limb_index=limb_index,
            canvas_size=canvas_size, frame=frame,
            remap_color=remap_color, light_dir=light_dir,
            rotation_deg=rotation_deg,
            hva_result=hva_result,
            extra_vxls=extra_vxls, pal_path=pal_path, vpl_path=vpl_path,
            azimuth=azimuth, elevation=elevation, scale=scale,
            bg_color=bg_color, ambient=ambient, diffuse=diffuse,
            outline=outline, external_palette=external_palette,
            external_vpl=external_vpl,
            turret_rotation_deg=turret_rotation_deg, crop=crop,
        )

    def decode40(self, src: bytes, dst: bytearray):
        """委托 codec.decode40（保留方法以兼容旧调用方）。"""
        _decode40_fn(src, dst)

    def decode80(self, src: bytes, dst: bytearray):
        """委托 codec.decode80（保留方法以兼容旧调用方）。"""
        _decode80_fn(src, dst)


if __name__ == '__main__':
    import math
    import sys

    # ============================================================
    # 测试 C 库高性能渲染 (preload + render_vxl_fast)
    # ============================================================

    # 从 MIX 文件中提取 VXL/HVA 文件到当前目录
    mix_files = ["expandmd95.mix", "ra2md.mix", "ra2.mix"]
    name = 'ukmtnk'
    # 必须文件：车身 + 炮塔
    needed_files = [
        f'{name}.vxl', f'{name}.hva',
        f'{name}tur.vxl', f'{name}tur.hva',
    ]
    # 可选文件：炮管（有些素材没有 barl）
    optional_files = [
        f'{name}barl.vxl', f'{name}barl.hva',
    ]

    print(f"=== 从 MIX 文件中提取 {name} 的 VXL/HVA 文件 ===")
    for mf in mix_files:
        if not os.path.exists(mf):
            continue
        mix = MixReader(open(mf, "rb").read())
        for fn in needed_files + optional_files:
            if not os.path.exists(fn):
                try:
                    mix.findini_write(fn)
                    if os.path.exists(fn):
                        print(f"  从 {mf} 提取: {fn}")
                except Exception:
                    pass

    # 检查必须文件是否存在（barl 为可选）
    pal_file = "RA2unittem.pal"
    vpl_file = "voxels.vpl"
    all_required = needed_files + [pal_file, vpl_file]
    missing = [f for f in all_required if not os.path.exists(f)]
    if missing:
        print(f"错误: 以下必须文件不存在: {missing}")
        print("请确保 RA2unittem.pal 和 voxels.vpl 在当前目录")
        sys.exit(1)
    # 检查可选文件
    has_barl = all(os.path.exists(f) for f in optional_files)
    if not has_barl:
        print(f"  注意: 未找到 barl 文件，将跳过炮管渲染")

    # ============================================================
    # 方式1: C 库高性能渲染 (推荐)
    # ============================================================
    print(f"\n=== 方式1: C 库高性能渲染 ({name}) ===")
    t0 = time.time()
    # 如果没有 barl，传空字符串（C库会自动跳过）
    barl_vxl = f'{name}barl.vxl' if has_barl else ''
    barl_hva = f'{name}barl.hva' if has_barl else ''
    ok = MixReader.preload_vxl_files(
        f'{name}.vxl', f'{name}.hva',
        f'{name}tur.vxl', f'{name}tur.hva',
        barl_vxl, barl_hva,
        pal_file, vpl_file,
    )
    t_load = time.time()
    if ok:
        print(f"  预加载耗时: {(t_load-t0)*1000:.1f}ms")
        angles = [0, 45, 90, 135, 180, 225, 270, 315]
        for angle in angles:
            t_r0 = time.time()
            img = MixReader.render_vxl_fast(rotation_deg=angle)
            t_r1 = time.time()
            if img:
                img.save(f"fast_{name}_{angle:03d}deg.png")
                print(f"  角度 {angle:3d}°: {(t_r1-t_r0)*1000:.2f}ms, 尺寸 {img.size}")
            else:
                print(f"  角度 {angle:3d}°: 渲染失败")
        t1 = time.time()
        print(f"  总计: {(t1-t0)*1000:.1f}ms (含预加载)")
    else:
        print("  C 库加载失败，跳过")

    # ============================================================
    # 方式2: Python 纯软件渲染 (兼容模式，用于对比)
    # ============================================================
    print(f"\n=== 方式2: Python 纯软件渲染 ({name}, 用于对比) ===")

    # 从 MIX 中加载 VXL/HVA 数据
    vxl = None
    vxl_tur = None
    vxl_barl = None
    hva_body = None
    hva_turret = None
    hva_barl = None

    for mf in mix_files:
        if not os.path.exists(mf):
            continue
        mix = MixReader(open(mf, "rb").read())
        if vxl is None:
            vxl = mix.findvxl(f"{name}.vxl")
            if vxl:
                print(f"  从 {mf} 找到 {name}.vxl")
        if vxl_tur is None:
            vxl_tur = mix.findvxl(f'{name}tur.vxl')
            if vxl_tur:
                print(f"  从 {mf} 找到 {name}tur.vxl")
        if vxl_barl is None:
            vxl_barl = mix.findvxl(f'{name}barl.vxl')
            if vxl_barl:
                print(f"  从 {mf} 找到 {name}barl.vxl")
        if hva_body is None:
            hva_body = mix.findhva(f'{name}.hva')
            if hva_body:
                print(f"  从 {mf} 找到 {name}.hva")
        if hva_turret is None:
            hva_turret = mix.findhva(f'{name}tur.hva')
            if hva_turret:
                print(f"  从 {mf} 找到 {name}tur.hva")
        if hva_barl is None:
            hva_barl = mix.findhva(f'{name}barl.hva')
            if hva_barl:
                print(f"  从 {mf} 找到 {name}barl.hva")
        # 只要求车身和炮塔必须存在，barl 为可选
        if all([vxl, vxl_tur, hva_body, hva_turret]):
            # 如果 barl 也都找到了，或者已经遍历完所有 mix，就停止
            if all([vxl_barl, hva_barl]):
                break

    # ============================================================
    # 诊断信息：打印各部件的缩放参数
    # ============================================================
    print(f"\n=== VXL 部件缩放诊断信息 ({name}) ===")
    diag_parts = [
        (f"{name}.vxl (车身)", vxl, hva_body),
        (f"{name}tur.vxl (炮塔)", vxl_tur, hva_turret),
        (f"{name}barl.vxl (炮管)", vxl_barl, hva_barl),
    ]
    for part_name, part_vxl, part_hva in diag_parts:
        if part_vxl is None:
            print(f"\n  [{part_name}] 未找到")
            continue
        limbs = part_vxl.get('limbs', [])
        print(f"\n  [{part_name}] limb 数量: {len(limbs)}")
        for li, limb in enumerate(limbs):
            x_size = limb['x_size']
            y_size = limb['y_size']
            z_size = limb['z_size']
            scale = limb.get('scale', 0)
            min_b = limb.get('min_bounds', [0,0,0])
            max_b = limb.get('max_bounds', [0,0,0])
            # scale_vec
            sx = (max_b[0] - min_b[0]) / x_size if x_size > 0 else 0
            sy = (max_b[1] - min_b[1]) / y_size if y_size > 0 else 0
            sz = (max_b[2] - min_b[2]) / z_size if z_size > 0 else 0
            print(f"    limb[{li}] '{limb.get('name', '?')}':")
            print(f"      dimension: ({x_size}, {y_size}, {z_size})")
            print(f"      tailer.scale: {scale}")
            print(f"      min_bounds: ({min_b[0]:.4f}, {min_b[1]:.4f}, {min_b[2]:.4f})")
            print(f"      max_bounds: ({max_b[0]:.4f}, {max_b[1]:.4f}, {max_b[2]:.4f})")
            print(f"      scale_vec: ({sx:.6f}, {sy:.6f}, {sz:.6f})")
            print(f"      world_size: ({max_b[0]-min_b[0]:.4f}, {max_b[1]-min_b[1]:.4f}, {max_b[2]-min_b[2]:.4f})")
            # VXL tailer 内嵌 transform
            transform = limb.get('transform', [1,0,0,0, 0,1,0,0, 0,0,1,0])
            print(f"      tailer.transform 平移: ({transform[3]:.4f}, {transform[7]:.4f}, {transform[11]:.4f})")
            # HVA 矩阵 (frame 0)
            if part_hva is not None and li < part_hva.get('section_count', 0):
                hva_mat = part_hva['matrices'][0][li]
                print(f"      HVA[frame0] 平移: ({hva_mat[0][3]:.4f}, {hva_mat[1][3]:.4f}, {hva_mat[2][3]:.4f})")
                # 计算实际世界空间偏移
                wx = hva_mat[0][3] * sx * scale
                wy = hva_mat[1][3] * sy * scale
                wz = hva_mat[2][3] * sz * scale
                print(f"      HVA 世界偏移 (平移*scale_vec*tailer_scale): ({wx:.4f}, {wy:.4f}, {wz:.4f})")
            else:
                print(f"      HVA: 无数据")

    # 构建 extra_vxls 列表
    extra_vxl_list = []
    if vxl_tur is not None:
        extra_vxl_list.append((vxl_tur, hva_turret))
    if vxl_barl is not None:
        extra_vxl_list.append((vxl_barl, hva_barl))
    print(f"\n  将渲染 {1 + len(extra_vxl_list)} 个 VXL 部件")

    angles = [0, 45, 90, 135, 180, 225, 270, 315]
    for angle in angles:
        t = time.time()
        img = MixReader.render_vxl(vxl, limb_index='all',
                                   canvas_size=256,
                                   pal_path=pal_file, vpl_path=vpl_file,
                                   remap_color=None,
                                   rotation_deg=angle,
                                   hva_result=hva_body,
                                   extra_vxls=extra_vxl_list if extra_vxl_list else None)
        elapsed = time.time() - t
        if img:
            img.save(f"python_{name}_{angle:03d}deg.png")
            print(f"  角度 {angle:3d}°: {elapsed:.2f}s, 尺寸 {img.size}")
        else:
            print(f"  角度 {angle:3d}°: 渲染失败")
