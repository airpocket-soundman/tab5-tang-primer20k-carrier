"""基板の FT232H から FPGA の JTAG を読み書きする (Windows、FTDI の標準ドライバ)。フラッシュには触れない。"""
import ctypes as C
import time

IDCODE = 0x0000081B  # GW2A-18
ER1, ER2 = 0x42, 0x43  # GW_JTAG の利用者用レジスタ


class Jtag:
    def __init__(self):
        self.d = C.WinDLL("ftd2xx.dll")
        n = C.c_ulong()
        self.d.FT_CreateDeviceInfoList(C.byref(n))
        if n.value != 1:
            raise SystemExit("FTDI の機器が1台だけつながった状態で動かす (今は %d 台)" % n.value)
        self.h = C.c_void_p()
        if self.d.FT_Open(0, C.byref(self.h)):
            raise SystemExit("FTDI を開けない。ほかのソフトが使っていないか確かめる")
        d, h = self.d, self.h
        d.FT_ResetDevice(h)
        d.FT_SetTimeouts(h, 1000, 1000)
        d.FT_SetLatencyTimer(h, 2)
        d.FT_SetBitMode(h, 0, 0)
        d.FT_SetBitMode(h, 0, 2)  # MPSSE
        time.sleep(.05)
        d.FT_Purge(h, 3)
        self._w([0x8A, 0x97, 0x8D, 0x85, 0x86, 0x1D, 0x00, 0x80, 0x08, 0x0B])  # TCK 1 MHz
        self._reset()
        if (v := self.read(0x11, 4)) != IDCODE:
            self.close()
            raise SystemExit("IDCODE が違う: 0x%08X" % v)

    def _w(self, b):
        k = C.c_ulong()
        if self.d.FT_Write(self.h, bytes(b), len(b), C.byref(k)) or k.value != len(b):
            raise IOError("USB へ書けない")

    def _r(self, n):
        out = b""
        while len(out) < n:
            b, k = C.create_string_buffer(n - len(out)), C.c_ulong()
            if self.d.FT_Read(self.h, b, n - len(out), C.byref(k)) or not k.value:
                raise IOError("応答がない")
            out += b.raw[:k.value]
        return out

    def speed(self, div):
        """TCK を 30/(div+1) MHz にする"""
        self._w([0x86, div & 255, div >> 8])

    def _reset(self):
        self._w([0x4B, 5, 0x1F])

    def _ir(self, v):
        self._w([0x4B, 3, 0x03, 0x1B, 6, v & 0x7F, 0x4B, 2, 0x03 | ((v >> 7) & 1) << 7])

    def read(self, ir, nbytes):
        self._ir(ir)
        self._w([0x4B, 2, 0x01, 0x39, nbytes - 1, 0] + [0] * nbytes + [0x4B, 2, 0x03, 0x87])
        return int.from_bytes(self._r(nbytes), "little")

    def idcodes(self, n):
        """IDCODE を n 回続けて読む"""
        self._reset()
        self._ir(0x11)
        self._w([0x4B, 2, 0x01, 0x39, 3, 0, 0, 0, 0, 0, 0x4B, 2, 0x03] * n + [0x87])
        b = self._r(4 * n)
        return [int.from_bytes(b[i:i + 4], "little") for i in range(0, 4 * n, 4)]

    def write32(self, ir, x):
        b = x.to_bytes(4, "little")
        self._ir(ir)
        self._w([0x4B, 2, 0x01, 0x19, 2, 0, *b[:3], 0x1B, 6, b[3] & 0x7F, 0x4B, 2, 0x03 | (b[3] & 0x80)])

    def tagged(self, tag, nbits):
        """ER1 から、目印 (32 bit) の後ろの nbits を読む"""
        v = self.read(ER1, (32 + nbits + 15) // 8)
        for sh in range(9):
            if (v >> sh) & 0xFFFFFFFF == tag:
                return (v >> (sh + 32)) & ((1 << nbits) - 1)
        raise SystemExit("目印が読めない。試験回路が書かれているか確かめる (%x)" % v)

    def close(self):
        self._reset()
        self.d.FT_SetBitMode(self.h, 0, 0)
        self.d.FT_Close(self.h)
