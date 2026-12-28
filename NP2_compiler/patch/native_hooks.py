"""Install small, read-only x86 hook sections in NPSE 2.0 #359."""
import struct
from pathlib import Path

from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error


class Hooks(X86):
    """The label for each entry has the same name as its original instruction span."""

    def __init__(self, base, sites):
        super().__init__(base)
        self.sites = sites

    def resume(self, name, *, replay=True):
        site, original = self.sites[name]
        if replay:
            self.emit(original)
        self.jump(site + len(original))

    def warhead_bool(self, offset, key):
        # WarheadType::LoadFromINI keeps this, INI and ID in ESI, EDI and EBP.
        # Passing the existing value preserves a rules setting under a map override.
        self.label('parse')
        self.emit(b'\x9c\x60')
        self.emit(b'\x0f\xb6\x86' + struct.pack('<I', offset))  # movzx eax,[esi+offset]
        self.emit(b'\x50\x68')
        self.address('key')
        self.emit(bytes.fromhex('55 8bcf'))  # push ebp / mov ecx,edi
        self.call(0x5295F0)
        self.emit(b'\x88\x86' + struct.pack('<I', offset))
        self.emit(b'\x61\x9d')
        self.resume('parse')
        self.label('key')
        self.emit(key + b'\0')

    def build(self, marker):
        code, labels = self.finish()
        return code + marker, {name: self.base_va + labels[name] for name in self.sites}


class HookPatch:
    """Only a verified disabled section can be re-enabled in place."""

    def __init__(self, title, section, sites, context, build, *, writable=False):
        self.flags = 0xE0000020 if writable else 0x60000020
        self.title = title
        self.section = section
        self.sites = sites
        self.context = context
        self.build = build

    def _layout(self, data):
        layout = _layout(data)
        if (layout[4] != 0x400000 or struct.unpack_from('<H', data, layout[0] + 4)[0] != 0x14C
                or struct.unpack_from('<I', data, layout[0] + 8)[0] != 0x3BDF544E):
            raise ValueError('不支持的 NPSE 2.0 #359 镜像')
        for address, signature in self.context.items():
            off = _va_offset(data, address)
            if data[off:off + len(signature)] != signature:
                raise ValueError(f'{self.title} 上下文签名不匹配 {address:08X}')
        sections = [s for s in layout[6] if s[0] == self.section]
        if len(sections) > 1:
            raise ValueError(f'{self.title} 补丁节重复')
        return layout, sections[0] if sections else None

    def _hooks(self, data, entries):
        for name, (site, original) in self.sites.items():
            off = _va_offset(data, site)
            patched = (b'\xe9' + struct.pack('<i', entries[name] - site - 5)
                       + b'\x90' * (len(original) - 5))
            yield off, original, patched

    def _verify(self, data, enabled):
        layout, section = self._layout(data)
        if not section:
            return False
        _, size, rva, capacity, raw, header = section
        blob, entries = self.build(layout[4] + rva)
        if (size != len(blob) or size > capacity or raw + capacity > len(data)
                or struct.unpack_from('<I', data, header + 36)[0] != self.flags
                or data[raw:raw + size] != blob):
            return False
        return all(data[off:off + len(old)] == (new if enabled else old)
                   for off, old, new in self._hooks(data, entries))

    def is_applied(self, path, strict=False):
        try:
            return self._verify(Path(path).read_bytes(), True)
        except OSError:
            if strict:
                raise
        except (IndexError, ValueError, struct.error):
            pass
        return False

    def _change(self, path, enable):
        try:
            data = bytearray(Path(path).read_bytes())
            layout, section = self._layout(data)
            pe, count, table, (sa, fa), base, sizeoff, sections = layout
            if section and enable and self._verify(data, True):
                return dict(success=True, patches_applied=0, message=self.title + '已安装')
            if section:
                if not self._verify(data, not enable):
                    raise ValueError(self.title + '补丁节损坏或入口冲突')
                _, entries = self.build(base + section[2])
            else:
                if not enable:
                    raise ValueError(self.title + '补丁缺失')
                if len(data) != max(s[4] + s[3] for s in sections if s[3]):
                    raise ValueError('拒绝修改带 overlay 的镜像')
                header = table + count * 40
                if header + 40 > min(s[4] for s in sections if s[3]):
                    raise ValueError('PE 节表空间不足')
                rva = _align(max(s[2] + max(s[1], s[3]) for s in sections), sa)
                raw = _align(len(data), fa)
                blob, entries = self.build(base + rva)
                capacity = _align(len(blob), fa)
                data.extend(bytes(raw - len(data)) + blob + bytes(capacity - len(blob)))
                struct.pack_into('<8sIIIIIIHHI', data, header, self.section, len(blob), rva,
                                 capacity, raw, 0, 0, 0, 0, self.flags)
                struct.pack_into('<H', data, pe + 6, count + 1)
                struct.pack_into('<I', data, sizeoff, _align(rva + len(blob), sa))
            for off, old, new in self._hooks(data, entries):
                if data[off:off + len(old)] != (old if enable else new):
                    raise ValueError(f'{self.title} 入口签名不匹配，文件偏移 {off:08X}')
                data[off:off + len(old)] = new if enable else old
            checksum = pe + 24 + 64
            struct.pack_into('<I', data, checksum, pe_checksum(data, checksum))
            replace_verified(path, data, lambda p, strict=False:
                             self._verify(Path(p).read_bytes(), enable))
            return dict(success=True, patches_applied=len(self.sites),
                        message=self.title + ('已安装' if enable else '已停用'))
        except Exception as exc:
            return dict(success=False, patches_applied=0, message=str(exc),
                        retryable=transient_error(exc))

    def apply(self, path):
        return self._change(path, True)

    def remove(self, path):
        return self._change(path, False)
