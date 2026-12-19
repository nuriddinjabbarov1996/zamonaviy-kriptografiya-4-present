"""PRESENT algoritmi uchun avtomatik sinovlar."""

import unittest

from Present import (
    Present,
    permutation_layer,
    permutation_layer_inverse,
    sbox_layer,
    sbox_layer_inverse,
)


class PresentTestCase(unittest.TestCase):
    """Ma'lum javoblar, teskari amallar va xatolarni tekshiradi."""

    def test_present_80_reference_vectors(self) -> None:
        vectors = (
            ("00000000000000000000", "0000000000000000", "5579c1387b228445"),
            ("ffffffffffffffffffff", "0000000000000000", "e72c46c0f5945049"),
            ("00000000000000000000", "ffffffffffffffff", "a112ffc72f68417b"),
            ("ffffffffffffffffffff", "ffffffffffffffff", "3333dcd3213210d2"),
        )
        for key_hex, plain_hex, expected_hex in vectors:
            with self.subTest(key=key_hex, block=plain_hex):
                cipher = Present(bytes.fromhex(key_hex))
                encrypted = cipher.encrypt_block(bytes.fromhex(plain_hex))
                self.assertEqual(encrypted.hex(), expected_hex)
                self.assertEqual(cipher.decrypt_block(encrypted).hex(), plain_hex)

    def test_present_128_zero_vector(self) -> None:
        cipher = Present(bytes.fromhex("00" * 16))
        encrypted = cipher.encrypt_block(bytes.fromhex("00" * 8))
        self.assertEqual(encrypted.hex(), "96db702a2e6900af")
        self.assertEqual(cipher.decrypt_block(encrypted), bytes(8))

    def test_inverse_layers(self) -> None:
        values = (0, 1, 0x0123456789ABCDEF, 0xFFFFFFFFFFFFFFFF)
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(sbox_layer_inverse(sbox_layer(value)), value)
                self.assertEqual(
                    permutation_layer_inverse(permutation_layer(value)), value
                )

    def test_trace_contains_31_rounds_and_final_key_addition(self) -> None:
        cipher = Present(bytes.fromhex("00" * 10))
        encrypted, trace = cipher.encrypt_block_with_trace(bytes(8))
        self.assertEqual(len(trace), 32)
        self.assertEqual(trace[0].round_number, 1)
        self.assertEqual(trace[-1].round_number, 32)
        self.assertIsNone(trace[-1].after_sbox)
        self.assertEqual(trace[-1].after_key, int.from_bytes(encrypted, "big"))

    def test_invalid_lengths_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Present(bytes(9))
        with self.assertRaises(ValueError):
            Present(bytes(11))
        cipher = Present(bytes(10))
        with self.assertRaises(ValueError):
            cipher.encrypt_block(bytes(7))
        with self.assertRaises(ValueError):
            cipher.decrypt_block(bytes(9))


if __name__ == "__main__":
    unittest.main(verbosity=2)
