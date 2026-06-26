
class Memory:
    def __init__(self, size=0x10000):
        self.data = bytearray(size)
        self.size = size

    def load_program(self, path: str, base_addr: int = 0x00000000):
        with open(path, 'rb') as f:
            program = f.read()
        if base_addr + len(program) > self.size:
            raise ValueError(f"Programa demasiado grande para la memoria ({len(program)} bytes)")
        self.data[base_addr:base_addr + len(program)] = program
        print(f'"{path}" cargado a memoria ({len(program)} bytes en 0x{base_addr:08X}).')

    def read_byte(self, addr: int) -> int:
        self._check(addr, 1)
        return self.data[addr]

    def read_half(self, addr: int) -> int:
        self._check(addr, 2)
        return self.data[addr] | (self.data[addr + 1] << 8)

    def read_word(self, addr: int) -> int:
        self._check(addr, 4)
        return (self.data[addr]
                | (self.data[addr + 1] << 8)
                | (self.data[addr + 2] << 16)
                | (self.data[addr + 3] << 24))

    def write_byte(self, addr: int, value: int):
        self._check(addr, 1)
        self.data[addr] = value & 0xFF

    def write_half(self, addr: int, value: int):
        self._check(addr, 2)
        self.data[addr]     = value & 0xFF
        self.data[addr + 1] = (value >> 8) & 0xFF

    def write_word(self, addr: int, value: int):
        self._check(addr, 4)
        self.data[addr]     = value & 0xFF
        self.data[addr + 1] = (value >> 8) & 0xFF
        self.data[addr + 2] = (value >> 16) & 0xFF
        self.data[addr + 3] = (value >> 24) & 0xFF
    def dump(self, start: int, end: int) -> str:
        self._check(start, 1)
        self._check(end, 1)
        bytes_str = ' '.join(f'{self.data[a]:02X}' for a in range(start, end + 1))
        return f"Memoria (0x{start:04X}-0x{end:04X}): {bytes_str}"

    def _check(self, addr: int, size: int):
        if addr < 0 or addr + size > self.size:
            raise MemoryError(f"Acceso inválido a dirección 0x{addr:08X}")