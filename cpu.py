from memory import Memory
REG_NAMES = [
    "zero","ra","sp","gp","tp","t0","t1","t2",
    "s0","s1","a0","a1","a2","a3","a4","a5",
    "a6","a7","s2","s3","s4","s5","s6","s7",
    "s8","s9","s10","s11","t3","t4","t5","t6"
]


def sign_extend(value: int, bits: int) -> int:
    sign_bit = 1 << (bits - 1)
    return (value & (sign_bit - 1)) - (value & sign_bit)


class CPU:
    def __init__(self, memory: Memory):
        self.mem = memory
        self.pc  = 0x00000000
        self.regs = [0] * 32
    def _set_reg(self, rd: int, value: int):
        if rd != 0:
            self.regs[rd] = value & 0xFFFFFFFF

    def _get_reg(self, rs: int) -> int:
        return self.regs[rs] & 0xFFFFFFFF

    def fetch(self) -> int:
        return self.mem.read_word(self.pc)

    def decode(self, instr: int) -> dict:
        opcode = instr & 0x7F
        rd     = (instr >> 7)  & 0x1F
        funct3 = (instr >> 12) & 0x07
        rs1    = (instr >> 15) & 0x1F
        rs2    = (instr >> 20) & 0x1F
        funct7 = (instr >> 25) & 0x7F

        imm_i = sign_extend((instr >> 20) & 0xFFF, 12)

        imm_s = sign_extend(
            ((instr >> 25) << 5) | ((instr >> 7) & 0x1F), 12)

        imm_b = sign_extend(
            (((instr >> 31) & 1) << 12)
            | (((instr >> 7)  & 1) << 11)
            | (((instr >> 25) & 0x3F) << 5)
            | (((instr >> 8)  & 0xF) << 1),
            13)

        imm_u = (instr & 0xFFFFF000)   

        imm_j = sign_extend(
            (((instr >> 31) & 1) << 20)
            | (((instr >> 12) & 0xFF) << 12)
            | (((instr >> 20) & 1) << 11)
            | (((instr >> 21) & 0x3FF) << 1),
            21)

        return dict(
            raw=instr, opcode=opcode,
            rd=rd, funct3=funct3, rs1=rs1, rs2=rs2, funct7=funct7,
            imm_i=imm_i, imm_s=imm_s, imm_b=imm_b, imm_u=imm_u, imm_j=imm_j
        )

    # ------------------------------------------------------------------ execute
    def execute(self, d: dict) -> bool:
        op = d['opcode']
        rd, rs1, rs2 = d['rd'], d['rs1'], d['rs2']
        f3, f7 = d['funct3'], d['funct7']
        pc = self.pc

        v1 = self._get_reg(rs1)
        v2 = self._get_reg(rs2)
        sv1 = sign_extend(v1, 32)
        sv2 = sign_extend(v2, 32)

        next_pc = pc + 4  # por defecto avanza 4

        if op == 0x03:
            addr = (v1 + d['imm_i']) & 0xFFFFFFFF
            if   f3 == 0x0: val = sign_extend(self.mem.read_byte(addr), 8)   # lb
            elif f3 == 0x1: val = sign_extend(self.mem.read_half(addr), 16)  # lh
            elif f3 == 0x2: val = self.mem.read_word(addr)                   # lw
            elif f3 == 0x4: val = self.mem.read_byte(addr)                   # lbu
            elif f3 == 0x5: val = self.mem.read_half(addr)                   # lhu
            else: raise RuntimeError(f"LOAD funct3={f3} desconocido")
            self._set_reg(rd, val)

        elif op == 0x13:
            imm = d['imm_i']
            shamt = imm & 0x1F
            if   f3 == 0x0: res = sv1 + imm                          # addi
            elif f3 == 0x1: res = v1 << shamt                        # slli
            elif f3 == 0x2: res = int(sv1 < imm)                     # slti
            elif f3 == 0x3: res = int(v1 < (imm & 0xFFFFFFFF))       # sltiu
            elif f3 == 0x4: res = v1 ^ (imm & 0xFFFFFFFF)            # xori
            elif f3 == 0x5:
                if f7 == 0x00: res = v1 >> shamt                     # srli
                else:           res = sv1 >> shamt                   # srai
            elif f3 == 0x6: res = v1 | (imm & 0xFFFFFFFF)            # ori
            elif f3 == 0x7: res = v1 & (imm & 0xFFFFFFFF)            # andi
            else: raise RuntimeError(f"OP-IMM funct3={f3} desconocido")
            self._set_reg(rd, res)

        elif op == 0x17:
            self._set_reg(rd, pc + d['imm_u'])

        elif op == 0x23:
            addr = (v1 + d['imm_s']) & 0xFFFFFFFF
            if   f3 == 0x0: self.mem.write_byte(addr, v2)   # sb
            elif f3 == 0x1: self.mem.write_half(addr, v2)   # sh
            elif f3 == 0x2: self.mem.write_word(addr, v2)   # sw
            else: raise RuntimeError(f"STORE funct3={f3} desconocido")
        elif op == 0x33:
            if   f3 == 0x0 and f7 == 0x00: res = sv1 + sv2            # add
            elif f3 == 0x0 and f7 == 0x20: res = sv1 - sv2            # sub
            elif f3 == 0x1:                 res = v1 << (v2 & 0x1F)   # sll
            elif f3 == 0x2:                 res = int(sv1 < sv2)       # slt
            elif f3 == 0x3:                 res = int(v1  < v2)        # sltu
            elif f3 == 0x4:                 res = v1 ^ v2              # xor
            elif f3 == 0x5 and f7 == 0x00: res = v1 >> (v2 & 0x1F)   # srl
            elif f3 == 0x5 and f7 == 0x20: res = sv1 >> (v2 & 0x1F)  # sra
            elif f3 == 0x6:                 res = v1 | v2              # or
            elif f3 == 0x7:                 res = v1 & v2              # and
            else: raise RuntimeError(f"OP funct3={f3} f7={f7} desconocido")
            self._set_reg(rd, res)

        elif op == 0x37:
            self._set_reg(rd, d['imm_u'])

        elif op == 0x63:
            taken = False
            if   f3 == 0x0: taken = (sv1 == sv2)   # beq
            elif f3 == 0x1: taken = (sv1 != sv2)   # bne
            elif f3 == 0x4: taken = (sv1 <  sv2)   # blt
            elif f3 == 0x5: taken = (sv1 >= sv2)   # bge
            elif f3 == 0x6: taken = (v1  <  v2)    # bltu
            elif f3 == 0x7: taken = (v1  >= v2)    # bgeu
            else: raise RuntimeError(f"BRANCH funct3={f3} desconocido")
            if taken:
                next_pc = (pc + d['imm_b']) & 0xFFFFFFFF
        elif op == 0x67:
            target = (v1 + d['imm_i']) & ~1
            self._set_reg(rd, pc + 4)
            next_pc = target & 0xFFFFFFFF
        elif op == 0x6F:
            self._set_reg(rd, pc + 4)
            next_pc = (pc + d['imm_j']) & 0xFFFFFFFF
        elif op == 0x73:
            a7 = self._get_reg(17)   # a7 = número de syscall
            a0 = self._get_reg(10)   # a0 = argumento / retorno
            if a7 == 10:             # exit
                print(f"[ECALL] exit — programa terminado.")
                return False
            elif a7 == 1:            # print_int
                print(f"[ECALL] print_int: {sign_extend(a0, 32)}")
            elif a7 == 4:            # print_string
                addr = a0
                s = ""
                while True:
                    c = self.mem.read_byte(addr)
                    if c == 0: break
                    s += chr(c)
                    addr += 1
                print(f"[ECALL] print_string: {s}")
            else:
                print(f"[ECALL] syscall a7={a7} no implementada")

        else:
            raise RuntimeError(f"Opcode 0x{op:02X} desconocido en PC=0x{pc:08X} (instr=0x{d['raw']:08X})")

        self.pc = next_pc
        return True

    def step(self) -> bool:
        instr = self.fetch()
        d     = self.decode(instr)
        return self.execute(d)

    def show_pc(self):
        print(f"pc = 0x{self.pc:08X}")

    def show_regs(self, names: list = None):
        targets = names if names else [f"x{i}" for i in range(32)]
        for name in targets:
            idx = self._reg_index(name)
            if idx is None:
                print(f"Registro '{name}' no reconocido.")
            else:
                abi = REG_NAMES[idx]
                print(f"x{idx} ({abi:4}) = 0x{self.regs[idx]:08X}  ({sign_extend(self.regs[idx],32)})")

    def show_mem(self, start: int, end: int):
        print(self.mem.dump(start, end))

    def _reg_index(self, name: str) -> int | None:
        name = name.lower().strip()
        if name.startswith('x') and name[1:].isdigit():
            i = int(name[1:])
            return i if 0 <= i < 32 else None
        if name in REG_NAMES:
            return REG_NAMES.index(name)
        return None