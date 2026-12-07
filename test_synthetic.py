"""Reproduzierbare Tests mit kuenstlichen Daten; kein echter Spielstand."""
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import MGT2_Mitarbeiter_Maximieren as tool


def fixture(stride=24):
    fields = {
        'anzCharacter': 2, 'characters_S': ['Test A', 'Test B'],
        'characters_F': [5] * 4 + [25, 30, 40, 50, 60, 70, 80, 175] + [7] * (stride - 12)
                        + [6] * 4 + [10] * 8 + [8] * (stride - 12),
        'anzArbeitsmarkt': 1, 'arbeitsmarkt_F': [150] * 8,
        'globals_int': [0, 0, 0, 1984, 1],
        'hardware_TYP': [9, 9, 9, 1],
        'hardware_ONLYHANDHELD': [True, True, True, False],
        'hardware_NAME_GE': ['Bildschirm A', 'Bildschirm B', 'Bildschirm C', 'CPU'],
        'hardware_NAME_EN': ['Screen A', 'Screen B', 'Screen C', 'CPU'],
        'hardware_TECH': [1, 2, 3, 1],
        'hardware_DATE_YEAR': [1980, 1985, 1990, 1995],
        'hardware_DATE_MONTH': [1, 7, 9, 12],
        'hardware_UNLOCK': [True, False, True, False],
        'gameplayFeatures_NAME_GE': ['Basis', 'Aufbau', 'Erweiterung', 'Unabhaengig'],
        'gameplayFeatures_NEED_GAMEPLAY_FEATURE': [-1, 0, 1, -1],
        'gameplayFeatures_DATE_YEAR': [1980, 1986, 1990, 1999],
        'gameplayFeatures_DATE_MONTH': [1, 3, 5, 6],
        'gameplayFeatures_UNLOCK': [False, False, True, False],
        'untouched': ['Unveraenderter Testwert'],
    }
    return json.dumps({key: {'__type': 'System.Int32' if isinstance(value, int) else 'Synthetic.Array',
                              'value': value} for key, value in fields.items()}, ensure_ascii=False).encode()


class SyntheticTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'savegame_test.sav'
        self.path.write_bytes(fixture())

    def assert_only_arrays_changed(self, before, keys):
        def mask(data):
            spans = sorted((tool._typed_array_span(data, key) for key in keys), reverse=True)
            for start, end in spans:
                data = data[:start] + b'<masked>' + data[end:]
            return data
        self.assertEqual(mask(before), mask(self.path.read_bytes()))

    def test_employee_both_formats_and_backup(self):
        for stride in (24, 30):
            with self.subTest(stride=stride):
                original = fixture(stride)
                self.path.write_bytes(original)
                self.assertEqual(tool._read_savegame(self.path).automatic_target, Decimal(175))
                result = tool._save_changes(self.path, Decimal(150))
                self.assertEqual(result.changed_skills, 15)
                self.assertEqual(result.backup.read_bytes(), original)
                new = tool._read_savegame(self.path)
                self.assertEqual(new.float_stride, stride)
                self.assertEqual(Decimal(new.values[11].strip().decode()), Decimal(175))
                self.assert_only_arrays_changed(original, ('characters_F',))
                previous = self.path.read_bytes()
                repeat = tool._save_changes(self.path, Decimal(150))
                self.assertFalse(repeat.file_replaced)
                self.assertEqual(repeat.backup.read_bytes(), previous)
                self.assertEqual(self.path.read_bytes(), previous)

    def test_invalid_employee_layout(self):
        original = fixture(25)
        self.path.write_bytes(original)
        with self.assertRaises(tool.SavegameError):
            tool._save_changes(self.path, Decimal(100))
        self.assertEqual(self.path.read_bytes(), original)

    def test_screen_next_and_all(self):
        original = self.path.read_bytes()
        self.assertEqual(tool._read_screen_savegame(self.path).current_level, 1)
        next_result = tool._save_screen_unlocks(self.path, 2)
        self.assertEqual(next_result.changed_screens, 1)
        self.assertEqual(next_result.backup.read_bytes(), original)
        self.assertEqual(tool._read_screen_savegame(self.path).current_level, 2)
        all_result = tool._save_screen_unlocks(self.path, 3)
        self.assertEqual(all_result.changed_screens, 1)
        new = tool._read_screen_savegame(self.path)
        self.assertEqual(new.current_level, 3)
        self.assertEqual(new.flag_tokens[-1].strip(), b'false')
        self.assertEqual(new.year_tokens[-1].strip(), b'1995')
        self.assert_only_arrays_changed(original, ('hardware_UNLOCK', 'hardware_DATE_YEAR', 'hardware_DATE_MONTH'))
        self.assertFalse(tool._save_screen_unlocks(self.path, 3).file_replaced)

    def test_screen_invalid_target(self):
        original = self.path.read_bytes()
        with self.assertRaises(tool.SavegameError):
            tool._save_screen_unlocks(self.path, 4)
        self.assertEqual(self.path.read_bytes(), original)

    def test_feature_chain_and_backup(self):
        original = self.path.read_bytes()
        result = tool._save_feature_unlock(self.path, 2)
        self.assertEqual(result.unlocked_names, ('Basis', 'Aufbau', 'Erweiterung'))
        self.assertEqual(result.backup.read_bytes(), original)
        new = tool._read_feature_savegame(self.path)
        self.assertTrue(all(x.available for x in new.features[:3]))
        self.assertFalse(new.features[3].unlocked)
        self.assertEqual((new.features[2].year, new.features[2].month), (1984, 1))
        self.assert_only_arrays_changed(original, ('gameplayFeatures_UNLOCK', 'gameplayFeatures_DATE_YEAR', 'gameplayFeatures_DATE_MONTH'))
        repeat = tool._save_feature_unlock(self.path, 2)
        self.assertFalse(repeat.file_replaced)
        self.assertIsNone(repeat.backup)

    def test_feature_cycle(self):
        data = json.loads(fixture())
        data['gameplayFeatures_NEED_GAMEPLAY_FEATURE']['value'] = [2, 0, 1, -1]
        original = json.dumps(data).encode()
        self.path.write_bytes(original)
        with self.assertRaises(tool.SavegameError):
            tool._save_feature_unlock(self.path, 2)
        self.assertEqual(self.path.read_bytes(), original)

    def test_feature_invalid_index(self):
        original = self.path.read_bytes()
        with self.assertRaises(tool.SavegameError):
            tool._save_feature_unlock(self.path, 4)
        self.assertEqual(self.path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
