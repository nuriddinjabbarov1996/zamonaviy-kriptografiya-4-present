"""PRESENT-80 va PRESENT-128 yengil blokli shifri.

Modul o‘quv maqsadida yozilgan. U bitta 64 bitli blokni shifrlaydi,
deshifrlaydi, oraliq holatlarni ko‘rsatadi va sodda unumdorlik o‘lchovini
bajaradi. Haqiqiy tizimlarda kalitlarni boshqarish, ish rejimi va xabar
yaxlitligini tekshirish alohida, ishonchli vositalar bilan ta'minlanishi kerak.
"""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from typing import Iterable


BLOCK_SIZE = 8
STANDARD_ROUND_KEYS = 32
MASK_64 = (1 << 64) - 1
MASK_80 = (1 << 80) - 1
MASK_128 = (1 << 128) - 1

# 4 bitli kirish qiymatlari uchun almashtirish jadvali.
SBOX = (0xC, 0x5, 0x6, 0xB, 0x9, 0x0, 0xA, 0xD,
        0x3, 0xE, 0xF, 0x8, 0x4, 0x7, 0x1, 0x2)
SBOX_INV = tuple(SBOX.index(value) for value in range(16))

# i-o‘rindagi bit PBOX[i]-o‘ringa o‘tadi.
PBOX = (
    0, 16, 32, 48, 1, 17, 33, 49, 2, 18, 34, 50, 3, 19, 35, 51,
    4, 20, 36, 52, 5, 21, 37, 53, 6, 22, 38, 54, 7, 23, 39, 55,
    8, 24, 40, 56, 9, 25, 41, 57, 10, 26, 42, 58, 11, 27, 43, 59,
    12, 28, 44, 60, 13, 29, 45, 61, 14, 30, 46, 62, 15, 31, 47, 63,
)
PBOX_INV = tuple(PBOX.index(value) for value in range(64))


@dataclass(frozen=True)
class RoundTrace:
    """Bitta raundda hosil bo‘lgan oraliq qiymatlar."""

    round_number: int
    input_state: int
    round_key: int
    after_key: int
    after_sbox: int | None
    after_permutation: int | None

    def as_hex_dict(self) -> dict[str, str | int]:
        """Oraliq qiymatlarni o‘qishga qulay o‘n oltilik ko‘rinishda qaytaradi."""

        result: dict[str, str | int] = {
            "raund": self.round_number,
            "kirish": f"{self.input_state:016x}",
            "raund_kaliti": f"{self.round_key:016x}",
            "kalitdan_keyin": f"{self.after_key:016x}",
        }
        result["almashtirishdan_keyin"] = (
            "—" if self.after_sbox is None else f"{self.after_sbox:016x}"
        )
        result["o‘rin_almashtirishdan_keyin"] = (
            "—"
            if self.after_permutation is None
            else f"{self.after_permutation:016x}"
        )
        return result


def bytes_to_int(data: bytes) -> int:
    """Baytlar ketma-ketligini katta razryadli tartibdagi songa o‘giradi."""

    return int.from_bytes(data, byteorder="big")


def int_to_bytes(value: int, length: int) -> bytes:
    """Butun sonni belgilangan uzunlikdagi baytlarga o‘giradi."""

    return value.to_bytes(length, byteorder="big")


def add_round_key(state: int, round_key: int) -> int:
    """Holat va raund kalitiga istisnoli YOKI amalini qo‘llaydi."""

    return state ^ round_key


def sbox_layer(state: int) -> int:
    """64 bitli holatdagi 16 ta yarim baytni S-jadval orqali almashtiradi."""

    output = 0
    for position in range(16):
        nibble = (state >> (position * 4)) & 0xF
        output |= SBOX[nibble] << (position * 4)
    return output


def sbox_layer_inverse(state: int) -> int:
    """Teskari S-jadval almashtirishini bajaradi."""

    output = 0
    for position in range(16):
        nibble = (state >> (position * 4)) & 0xF
        output |= SBOX_INV[nibble] << (position * 4)
    return output


def permutation_layer(state: int) -> int:
    """64 bitni PRESENT standarti bo‘yicha yangi o‘rinlarga ko‘chiradi."""

    output = 0
    for position in range(64):
        output |= ((state >> position) & 1) << PBOX[position]
    return output


def permutation_layer_inverse(state: int) -> int:
    """Bitlarning teskari o‘rin almashtirishini bajaradi."""

    output = 0
    for position in range(64):
        output |= ((state >> position) & 1) << PBOX_INV[position]
    return output


def generate_round_keys_80(key: int) -> tuple[int, ...]:
    """80 bitli bosh kalitdan 32 ta 64 bitli raund kalitini hosil qiladi."""

    if not 0 <= key <= MASK_80:
        raise ValueError("80 bitli kalit diapazondan tashqarida")

    round_keys: list[int] = []
    for round_number in range(1, STANDARD_ROUND_KEYS + 1):
        round_keys.append(key >> 16)
        key = ((key & ((1 << 19) - 1)) << 61) | (key >> 19)
        key = (SBOX[key >> 76] << 76) | (key & ((1 << 76) - 1))
        key ^= round_number << 15
        key &= MASK_80
    return tuple(round_keys)


def generate_round_keys_128(key: int) -> tuple[int, ...]:
    """128 bitli bosh kalitdan 32 ta 64 bitli raund kalitini hosil qiladi."""

    if not 0 <= key <= MASK_128:
        raise ValueError("128 bitli kalit diapazondan tashqarida")

    round_keys: list[int] = []
    for round_number in range(1, STANDARD_ROUND_KEYS + 1):
        round_keys.append(key >> 64)
        key = ((key & ((1 << 67) - 1)) << 61) | (key >> 67)
        high_nibble = SBOX[(key >> 124) & 0xF]
        next_nibble = SBOX[(key >> 120) & 0xF]
        key = (
            (high_nibble << 124)
            | (next_nibble << 120)
            | (key & ((1 << 120) - 1))
        )
        key ^= round_number << 62
        key &= MASK_128
    return tuple(round_keys)


class Present:
    """PRESENT-80 yoki PRESENT-128 bilan bitta 64 bitli blokni qayta ishlaydi."""

    def __init__(self, key: bytes):
        if not isinstance(key, bytes):
            raise TypeError("Kalit bytes turida bo‘lishi kerak")
        if len(key) == 10:
            self.key_size = 80
            self.round_keys = generate_round_keys_80(bytes_to_int(key))
        elif len(key) == 16:
            self.key_size = 128
            self.round_keys = generate_round_keys_128(bytes_to_int(key))
        else:
            raise ValueError("Kalit uzunligi 10 bayt yoki 16 bayt bo‘lishi kerak")

    @staticmethod
    def _validate_block(block: bytes) -> None:
        if not isinstance(block, bytes):
            raise TypeError("Blok bytes turida bo‘lishi kerak")
        if len(block) != BLOCK_SIZE:
            raise ValueError("PRESENT bloki aniq 8 bayt bo‘lishi kerak")

    def encrypt_block(self, block: bytes) -> bytes:
        """Bitta 8 baytli ochiq matn blokini shifrlaydi."""

        self._validate_block(block)
        state = bytes_to_int(block)
        for round_key in self.round_keys[:-1]:
            state = add_round_key(state, round_key)
            state = sbox_layer(state)
            state = permutation_layer(state)
        state = add_round_key(state, self.round_keys[-1])
        return int_to_bytes(state & MASK_64, BLOCK_SIZE)

    def decrypt_block(self, block: bytes) -> bytes:
        """Bitta 8 baytli shifrmatn blokini deshifrlaydi."""

        self._validate_block(block)
        state = bytes_to_int(block)
        for round_key in reversed(self.round_keys[1:]):
            state = add_round_key(state, round_key)
            state = permutation_layer_inverse(state)
            state = sbox_layer_inverse(state)
        state = add_round_key(state, self.round_keys[0])
        return int_to_bytes(state & MASK_64, BLOCK_SIZE)

    def encrypt_block_with_trace(
        self, block: bytes
    ) -> tuple[bytes, tuple[RoundTrace, ...]]:
        """Shifrlash natijasi va barcha raundlarning oraliq holatlarini qaytaradi."""

        self._validate_block(block)
        state = bytes_to_int(block)
        trace: list[RoundTrace] = []

        for round_number, round_key in enumerate(self.round_keys[:-1], start=1):
            input_state = state
            after_key = add_round_key(state, round_key)
            after_sbox = sbox_layer(after_key)
            after_permutation = permutation_layer(after_sbox)
            trace.append(
                RoundTrace(
                    round_number,
                    input_state,
                    round_key,
                    after_key,
                    after_sbox,
                    after_permutation,
                )
            )
            state = after_permutation

        final_state = add_round_key(state, self.round_keys[-1])
        trace.append(
            RoundTrace(
                STANDARD_ROUND_KEYS,
                state,
                self.round_keys[-1],
                final_state,
                None,
                None,
            )
        )
        return int_to_bytes(final_state & MASK_64, BLOCK_SIZE), tuple(trace)

    # Avvalgi fayl bilan moslik uchun qisqa nomlar saqlab qolindi.
    def encrypt(self, block: bytes) -> bytes:
        return self.encrypt_block(block)

    def decrypt(self, block: bytes) -> bytes:
        return self.decrypt_block(block)

    def round_keys_hex(self) -> tuple[str, ...]:
        """Raund kalitlarini o‘n oltilik satrlar ko‘rinishida qaytaradi."""

        return tuple(f"{round_key:016x}" for round_key in self.round_keys)


def benchmark(cipher: Present, block: bytes, repetitions: int) -> dict[str, float | int]:
    """Bir blokni takroriy shifrlash vaqtini o‘lchaydi."""

    if repetitions <= 0:
        raise ValueError("Takrorlashlar soni musbat bo‘lishi kerak")
    cipher._validate_block(block)

    start = time.perf_counter()
    current = block
    for _ in range(repetitions):
        current = cipher.encrypt_block(current)
    elapsed = time.perf_counter() - start
    return {
        "takrorlashlar": repetitions,
        "jami_soniya": elapsed,
        "bir_blok_mikrosoniya": elapsed * 1_000_000 / repetitions,
        "blok_soni_soniyada": repetitions / elapsed if elapsed else float("inf"),
    }


def _hex_bytes(value: str, expected_lengths: Iterable[int], label: str) -> bytes:
    """Buyruq satridagi o‘n oltilik qiymatni tekshiradi va baytlarga o‘giradi."""

    try:
        result = bytes.fromhex(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"{label} faqat o‘n oltilik raqamlardan iborat bo‘lishi kerak"
        ) from exc
    lengths = tuple(expected_lengths)
    if len(result) not in lengths:
        allowed = " yoki ".join(str(length) for length in lengths)
        raise argparse.ArgumentTypeError(f"{label} uzunligi {allowed} bayt bo‘lishi kerak")
    return result


def build_argument_parser() -> argparse.ArgumentParser:
    """Buyruq satri parametrlarini tavsiflovchi tahlilchini yaratadi."""

    parser = argparse.ArgumentParser(
        description="PRESENT-80/PRESENT-128 yordamida bitta 64 bitli blokni qayta ishlash"
    )
    parser.add_argument(
        "--key",
        required=True,
        help="10 yoki 16 baytli kalitning o‘n oltilik yozuvi",
    )
    parser.add_argument(
        "--block",
        required=True,
        help="8 baytli blokning o‘n oltilik yozuvi",
    )
    parser.add_argument(
        "--decrypt",
        action="store_true",
        help="shifrlash o‘rniga deshifrlash",
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help="shifrlash raundlarining oraliq qiymatlarini chiqarish",
    )
    parser.add_argument(
        "--benchmark",
        type=int,
        metavar="N",
        help="shifrlashni N marta bajarib, vaqtni o‘lchash",
    )
    return parser


def main() -> None:
    """Modul buyruq satridan ishga tushirilganda amallarni bajaradi."""

    parser = build_argument_parser()
    args = parser.parse_args()

    try:
        key = _hex_bytes(args.key, (10, 16), "Kalit")
        block = _hex_bytes(args.block, (8,), "Blok")
        cipher = Present(key)

        if args.decrypt:
            if args.trace:
                parser.error("--trace faqat shifrlashda qo‘llanadi")
            result = cipher.decrypt_block(block)
            print(f"Deshifrlangan blok: {result.hex()}")
        elif args.trace:
            result, trace = cipher.encrypt_block_with_trace(block)
            print(f"Shifrlangan blok: {result.hex()}")
            for item in trace:
                values = item.as_hex_dict()
                print(
                    f"R{values['raund']:02}: kirish={values['kirish']}  "
                    f"kalit={values['raund_kaliti']}  "
                    f"xor={values['kalitdan_keyin']}  "
                    f"S={values['almashtirishdan_keyin']}  "
                    f"P={values['o‘rin_almashtirishdan_keyin']}"
                )
        else:
            result = cipher.encrypt_block(block)
            print(f"Shifrlangan blok: {result.hex()}")

        if args.benchmark is not None:
            stats = benchmark(cipher, block, args.benchmark)
            print(f"Takrorlashlar: {stats['takrorlashlar']}")
            print(f"Jami vaqt: {stats['jami_soniya']:.6f} soniya")
            print(
                "Bir blok uchun: "
                f"{stats['bir_blok_mikrosoniya']:.3f} mikrosoniya"
            )
            print(
                "Bir soniyadagi bloklar: "
                f"{stats['blok_soni_soniyada']:.2f}"
            )
    except (TypeError, ValueError, argparse.ArgumentTypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
