"""Regressionstests fuer beide Bearbeitungsbereiche des MGT2-Tools."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import MGT2_Mitarbeiter_Maximieren as tool


FOLDER = Path(__file__).resolve().parent
SOURCE = FOLDER / "savegame1.sav"


@unittest.skipUnless(SOURCE.is_file(), "Original-Testspielstand savegame1.sav fehlt.")
class ScreenUnlockTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "savegame1.sav"
        shutil.copyfile(SOURCE, self.path)
        self.original = self.path.read_bytes()

    def assert_only_selected_hardware_fields_changed(self, target_level: int) -> None:
        before = tool._read_screen_savegame(SOURCE)
        after = tool._read_screen_savegame(self.path)
        sections = ("hardware_UNLOCK", "hardware_DATE_YEAR", "hardware_DATE_MONTH")

        def outside_sections(data: bytes) -> bytes:
            masked = data
            for key in sorted(sections, key=lambda k: tool._typed_array_span(data, k)[0],
                              reverse=True):
                start, end = tool._typed_array_span(data, key)
                masked = masked[:start] + b"<array>" + masked[end:]
            return masked

        self.assertEqual(outside_sections(self.original), outside_sections(after.original))
        before_tokens = before.flag_tokens
        after_tokens = after.flag_tokens
        selected = {screen.hardware_index for screen in before.screens[:target_level]}
        for index, (a, b) in enumerate(zip(before_tokens, after_tokens)):
            if index in selected:
                self.assertEqual(b.strip(), b"true")
            else:
                self.assertEqual(b, a)
        for index, (year_old, month_old, year_new, month_new) in enumerate(zip(
                before.year_tokens, before.month_tokens, after.year_tokens, after.month_tokens)):
            if index not in selected:
                self.assertEqual(year_new, year_old)
                self.assertEqual(month_new, month_old)
        self.assertTrue(all(entry.available for entry in after.screens[:target_level]))

        old_employees = tool._read_savegame(SOURCE)
        new_employees = tool._read_savegame(self.path)
        self.assertEqual(old_employees.names, new_employees.names)
        self.assertEqual(old_employees.values, new_employees.values)

    def test_detects_all_13_screens_and_initial_state(self) -> None:
        save = tool._read_screen_savegame(self.path)
        self.assertEqual(len(save.screens), 13)
        self.assertEqual(save.current_level, 1)
        self.assertEqual((save.game_year, save.game_month), (1984, 1))
        self.assertEqual((save.screens[1].year, save.screens[1].month), (1984, 7))
        self.assertEqual(sum(screen.unlocked for screen in save.screens), 1)
        self.assertIn("OLED", save.screens[-1].name)
        self.assertEqual(save.screens[-1].tech_level, 11)

    def test_next_level_only_and_backup(self) -> None:
        result = tool._save_screen_unlocks(self.path, 2)
        self.assertTrue(result.file_replaced)
        self.assertEqual(result.changed_screens, 1)
        self.assertEqual(result.backup.read_bytes(), self.original)
        self.assertEqual(tool._read_screen_savegame(self.path).current_level, 2)
        self.assert_only_selected_hardware_fields_changed(2)

        result2 = tool._save_screen_unlocks(self.path, 3)
        self.assertEqual(result2.changed_screens, 1)
        self.assertEqual(tool._read_screen_savegame(self.path).current_level, 3)
        self.assert_only_selected_hardware_fields_changed(3)

    def test_all_at_once(self) -> None:
        result = tool._save_screen_unlocks(self.path, 13)
        self.assertEqual(result.changed_screens, 12)
        self.assertEqual(result.backup.read_bytes(), self.original)
        save = tool._read_screen_savegame(self.path)
        self.assertEqual(save.current_level, 13)
        self.assertTrue(all(entry.unlocked for entry in save.screens))
        self.assert_only_selected_hardware_fields_changed(13)

    def test_repairs_a_flag_set_by_the_previous_tool_but_still_time_locked(self) -> None:
        old = tool._read_screen_savegame(self.path)
        tokens = list(old.flag_tokens)
        tokens[old.screens[1].hardware_index] = b"true"
        # Simuliert die alte Toolversion: Flag=true, aber Freigabedatum bleibt 07/1984.
        self.path.write_bytes(old.original[:old.array_start] + b",".join(tokens)
                              + old.original[old.array_end:])
        unchanged = tool._read_screen_savegame(self.path)
        self.assertTrue(unchanged.screens[1].unlocked)
        self.assertFalse(unchanged.screens[1].available)
        self.assertEqual(unchanged.current_level, 1)
        result = tool._save_screen_unlocks(self.path, 2)
        self.assertEqual(result.changed_screens, 1)
        repaired = tool._read_screen_savegame(self.path)
        self.assertTrue(repaired.screens[1].available)
        self.assertEqual(repaired.current_level, 2)
        self.assert_only_selected_hardware_fields_changed(2)

    def test_repairs_all_time_locks_after_previous_tool_set_all_flags(self) -> None:
        old = tool._read_screen_savegame(self.path)
        tokens = list(old.flag_tokens)
        for screen in old.screens:
            tokens[screen.hardware_index] = b"true"
        self.path.write_bytes(old.original[:old.array_start] + b",".join(tokens)
                              + old.original[old.array_end:])
        broken = tool._read_screen_savegame(self.path)
        self.assertTrue(all(entry.unlocked for entry in broken.screens))
        self.assertEqual(broken.current_level, 1)
        result = tool._save_screen_unlocks(self.path, 13)
        self.assertEqual(result.changed_screens, 12)
        self.assertEqual(tool._read_screen_savegame(self.path).current_level, 13)
        self.assert_only_selected_hardware_fields_changed(13)

    def test_repeated_unlock_does_not_modify_save(self) -> None:
        tool._save_screen_unlocks(self.path, 2)
        first = self.path.read_bytes()
        result = tool._save_screen_unlocks(self.path, 2)
        self.assertEqual(result.changed_screens, 0)
        self.assertFalse(result.file_replaced)
        self.assertEqual(first, self.path.read_bytes())

    def test_invalid_target_makes_no_changes(self) -> None:
        save = tool._read_screen_savegame(self.path)
        for target in (0, 14):
            with self.assertRaises(tool.SavegameError):
                tool._prepare_screen_unlocks(save, target)
        self.assertEqual(self.original, self.path.read_bytes())


if __name__ == "__main__":
    unittest.main()
