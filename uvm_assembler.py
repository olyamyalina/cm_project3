import argparse
import csv
import sys
from dataclasses import dataclass, asdict
from typing import List, Optional

INSTRUCTION_SET = {
    'LOAD_CONST': {'A': 5, 'size': 4}, 
    'READ': {'A': 2, 'size': 1}, 
    'WRITE': {'A': 0, 'size': 5}, 
    'BSWAP': {'A': 1, 'size': 2}, 
}

ALIASES = {
    'LOAD': 'LOAD_CONST', 'LDC': 'LOAD_CONST',
    'READ_MEM': 'READ', 'R': 'READ',
    'WRITE_MEM': 'WRITE', 'W': 'WRITE',
    'BSW': 'BSWAP',
}

@dataclass
class Instruction:
    mnemonic: str
    A: int
    B: int
    size: int
    bytes: bytes


def normalize_mnemonic(name: str) -> str:
    n = name.strip().upper()
    if n in ALIASES:
        n = ALIASES[n]
    return n


def parse_csv_file(path: str) -> List[tuple]:
    entries = []
    with open(path, 'r', encoding='utf-8') as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            parts = [p.strip() for p in line.split(',')]
            if len(parts) == 0:
                continue
            mnemonic = parts[0]
            B = None
            if len(parts) > 1 and parts[1] != '':
                try:
                    B = int(parts[1], 0)
                except ValueError:
                    raise ValueError(f"Неправильное число в строке: {line}")
            entries.append((mnemonic, B))
    return entries


def assemble(entries: List[tuple]) -> List[Instruction]:
    result: List[Instruction] = []
    for idx, (mnemonic_raw, B_raw) in enumerate(entries):
        mnemonic = normalize_mnemonic(mnemonic_raw)
        if mnemonic not in INSTRUCTION_SET:
            raise ValueError(f"Неизвестная инструкция '{mnemonic_raw}' на строке {idx+1}")
        meta = INSTRUCTION_SET[mnemonic]
        A = meta['A'] & 0x7
        size = meta['size']
        if mnemonic == 'READ':
            B = 0
        else:
            if B_raw is None:
                raise ValueError(f"Инструкция '{mnemonic_raw}' требует операнд B на строке {idx+1}")
            B = int(B_raw)
            if B < 0:
                raise ValueError(f"Операнд B не может быть отрицательным (строка {idx+1})")
        max_bits_for_B = size * 8 - 3
        if B >= (1 << max_bits_for_B):
            raise ValueError(
                f"Операнд B={B} не помещается в {max_bits_for_B} бит для инструкции {mnemonic} (строка {idx+1})"
            )
        value = (B << 3) | (A & 0x7)
        bts = value.to_bytes(size, byteorder='little', signed=False)
        instr = Instruction(mnemonic=mnemonic, A=A, B=B, size=size, bytes=bts)
        result.append(instr)
    return result


def write_binary(instructions: List[Instruction], out_path: str) -> None:
    with open(out_path, 'wb') as f:
        for instr in instructions:
            f.write(instr.bytes)


def pretty_hex(b: bytes) -> str:
    return ', '.join(f'0x{byte:02X}' for byte in b)


def print_internal_representation(instructions: List[Instruction]) -> None:
    print('Внутреннее представление (каждая инструкция):')
    all_bytes = b''.join(instr.bytes for instr in instructions)
    print('\nПолный бинарный поток ({0} байт):'.format(len(all_bytes)))
    print(pretty_hex(all_bytes))


def main(argv: Optional[List[str]] = None):
    parser = argparse.ArgumentParser(description='UVm simple assembler (вариант 16)')
    parser.add_argument('input', help='CSV input file with assembly program')
    parser.add_argument('output', help='Output binary file')
    parser.add_argument('--test', action='store_true', help='Testing mode: print internal representation')
    args = parser.parse_args(argv)

    try:
        entries = parse_csv_file(args.input)
    except Exception as e:
        print('Ошибка при разборе входного файла:', e, file=sys.stderr)
        sys.exit(2)

    try:
        instrs = assemble(entries)
    except Exception as e:
        print('Ошибка при ассемблировании:', e, file=sys.stderr)
        sys.exit(3)

    try:
        write_binary(instrs, args.output)
    except Exception as e:
        print('Ошибка при записи бинарного файла:', e, file=sys.stderr)
        sys.exit(4)

    if args.test:
        print_internal_representation(instrs)

    print(f"Ассемблирование успешно. {len(instrs)} инструкций -> '{args.output}'")


if __name__ == '__main__':
    main()
