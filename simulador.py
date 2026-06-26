import sys
from memory import Memory
from cpu    import CPU, sign_extend
HELP = """
Comandos disponibles:
  step [n]          Ejecutar n instrucciones (default 1)
  run               Ejecutar hasta ECALL exit o error
  pc                Mostrar el PC
  regs [x0 a0 ...]  Mostrar registros (todos si no se especifica)
  mem <start> <end> Mostrar memoria en hex (ej: mem 0x1000 0x100F)
  reset             Reiniciar CPU (PC=0, registros=0)
  load <archivo>    Cargar un nuevo binario
  help              Mostrar esta ayuda
  exit / quit       Salir
"""
 
def parse_int(s: str) -> int:
    """Parsea entero en decimal o hex (0x...)."""
    return int(s, 16) if s.startswith('0x') or s.startswith('0X') else int(s)
 
 
def main():
    mem = Memory(size=0x100000)   
    cpu = CPU(mem)
 
    if len(sys.argv) < 2:
        print("Uso: python simulator.py <programa.bin>")
        print("Iniciando simulador sin programa cargado.")
    else:
        try:
            mem.load_program(sys.argv[1])
        except Exception as e:
            print(f"Error cargando programa: {e}")
            sys.exit(1)
 
    print("Simulador RISC-V RV32I listo. Escribe 'help' para ver los comandos.\n")
 
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo...")
            break
 
        if not line:
            continue
 
        parts = line.split()
        cmd   = parts[0].lower()
 
        if cmd == 'step':
            n = int(parts[1]) if len(parts) > 1 else 1
            for i in range(n):
                try:
                    still_running = cpu.step()
                    print(f"  [#{i+1}] PC=0x{cpu.pc:08X}")
                    if not still_running:
                        break
                except Exception as e:
                    print(f"  ERROR en ejecución: {e}")
                    break
 
        elif cmd == 'run':
            steps = 0
            try:
                while True:
                    still_running = cpu.step()
                    steps += 1
                    if not still_running:
                        break
                    if steps > 10_000_000:
                        print("Límite de instrucciones alcanzado (10M). ¿Hay un loop infinito?")
                        break
            except Exception as e:
                print(f"ERROR en ejecución (paso {steps}): {e}")
            print(f"Total instrucciones ejecutadas: {steps}")
 
        elif cmd == 'pc':
            cpu.show_pc()
 
        elif cmd == 'regs':
            reg_names = parts[1:] if len(parts) > 1 else None
            cpu.show_regs(reg_names)
 
        elif cmd == 'mem':
            if len(parts) < 3:
                print("Uso: mem <start> <end>  (ej: mem 0x1000 0x100F)")
            else:
                try:
                    start = parse_int(parts[1])
                    end   = parse_int(parts[2])
                    cpu.show_mem(start, end)
                except Exception as e:
                    print(f"Error: {e}")
 
        elif cmd == 'reset':
            cpu.pc   = 0x00000000
            cpu.regs = [0] * 32
            print("CPU reiniciada (PC=0x00000000, registros=0).")
 
        elif cmd == 'load':
            if len(parts) < 2:
                print("Uso: load <archivo.bin>")
            else:
                try:
                    mem.load_program(parts[1])
                    cpu.pc   = 0x00000000
                    cpu.regs = [0] * 32
                except Exception as e:
                    print(f"Error: {e}")
 
        elif cmd == 'help':
            print(HELP)

        elif cmd in ('exit', 'quit', 'q'):
            print("See you next time...")
            break
 
        else:
            print(f"Comando '{cmd}' no reconocido. Escribe 'help' para ver los comandos.")
 
 
if __name__ == '__main__':
    main()
 