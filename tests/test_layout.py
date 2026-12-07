"""TS 2117 / Pardus XKB tr(f) yerleşim testleri."""

import unittest

from pardus_f_klavye.core.layout import (
    CHAR_TO_KEY,
    Finger,
    get_key_guidance,
    normalize_key_char,
    resolve_input,
)


class TestLayout(unittest.TestCase):
    def test_turkish_casing_dotless_and_dotted_i(self) -> None:
        # Türkçe i <-> İ ve ı <-> I doğru eşleşmeli
        k_i, sh_i, _ = CHAR_TO_KEY["i"]
        k_I_dot, sh_I_dot, _ = CHAR_TO_KEY["İ"]
        self.assertEqual(k_i.id, "AC02")
        self.assertFalse(sh_i)
        self.assertEqual(k_I_dot.id, "AC02")
        self.assertTrue(sh_I_dot)

        k_dotless, sh_dotless, _ = CHAR_TO_KEY["ı"]
        k_I, sh_I, _ = CHAR_TO_KEY["I"]
        self.assertEqual(k_dotless.id, "AD04")
        self.assertFalse(sh_dotless)
        self.assertEqual(k_I.id, "AD04")
        self.assertTrue(sh_I)

        self.assertEqual(normalize_key_char("İ"), "i")
        self.assertEqual(normalize_key_char("I"), "ı")

    def test_virtual_f_scancode_mapping(self) -> None:
        # Fiziksel 'A' (scancode 38) -> F Klavyede 'u'
        self.assertEqual(resolve_input(38, "a", False, False, virtual_f_mode=True), "u")
        # Fiziksel 'F' (scancode 41) -> F Klavyede 'a' (kabartmalı sol işaret)
        self.assertEqual(resolve_input(41, "f", False, False, virtual_f_mode=True), "a")
        # Fiziksel 'J' (scancode 44) -> F Klavyede 'k' (kabartmalı sağ işaret)
        self.assertEqual(resolve_input(44, "j", False, False, virtual_f_mode=True), "k")
        # AltGr + e (scancode 40) -> Euro '€'
        self.assertEqual(resolve_input(40, "", False, True, virtual_f_mode=True), "€")
        # AltGr + t (scancode 43) -> TL '₺'
        self.assertEqual(resolve_input(43, "", False, True, virtual_f_mode=True), "₺")

    def test_system_f_mode_passes_text_through(self) -> None:
        self.assertEqual(resolve_input(38, "ğ", False, False, virtual_f_mode=False), "ğ")

    def test_opposite_shift_guidance(self) -> None:
        # Sol el tuşu 'a' için Sağ Serçe (Shift) önerilmeli
        _, need_shift, _, fingers, instr = get_key_guidance("A")
        self.assertTrue(need_shift)
        self.assertIn(Finger.L_INDEX, fingers)
        self.assertIn(Finger.R_PINKY, fingers)
        self.assertIn("Shift", instr)

    def test_windows_scancode_mapping(self) -> None:
        # Windows PS/2 Set 1: A(30)->u, F(33)->a, J(36)->k, T(35)+AltGr->₺, Enter(28)->\n
        self.assertEqual(resolve_input(30, "a", False, False, virtual_f_mode=True, platform_name="win32"), "u")
        self.assertEqual(resolve_input(33, "f", False, False, virtual_f_mode=True, platform_name="win32"), "a")
        self.assertEqual(resolve_input(36, "j", False, False, virtual_f_mode=True, platform_name="win32"), "k")
        self.assertEqual(resolve_input(35, "", False, True, virtual_f_mode=True, platform_name="win32"), "₺")
        self.assertEqual(resolve_input(28, "\r", False, False, virtual_f_mode=True, platform_name="win32"), "\n")


if __name__ == "__main__":
    unittest.main()
