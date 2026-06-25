

import os
import shutil
import tempfile
import unittest

from organizer_core import FileOrganizer, OrganizerError


class TestFileOrganizer(unittest.TestCase):

    def setUp(self):
        
        self.test_dir = tempfile.mkdtemp()
        self._create_sample_file("resim1.jpg")
        self._create_sample_file("belge1.pdf")
        self._create_sample_file("kod1.py")
        self._create_sample_file("bilinmeyen.xyz")

        self.config_path = os.path.join(self.test_dir, "config.json")
        self.history_path = os.path.join(self.test_dir, "history.json")
        self.organizer = FileOrganizer(self.test_dir, self.config_path, self.history_path)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def _create_sample_file(self, name):
        with open(os.path.join(self.test_dir, name), "w") as f:
            f.write("test içerik")

    
    def test_scan_files_returns_correct_count(self):
        files = self.organizer.scan_files()
        self.assertEqual(len(files), 4)

    
    def test_dry_run_does_not_move_files(self):
        self.organizer.organize(dry_run=True)
        self.assertTrue(os.path.exists(os.path.join(self.test_dir, "resim1.jpg")))

    
    def test_organize_moves_files_to_correct_category(self):
        self.organizer.organize(dry_run=False)
        self.assertTrue(os.path.exists(os.path.join(self.test_dir, "Resimler", "resim1.jpg")))
        self.assertTrue(os.path.exists(os.path.join(self.test_dir, "Belgeler", "belge1.pdf")))
        self.assertTrue(os.path.exists(os.path.join(self.test_dir, "Kod_Dosyalari", "kod1.py")))
        self.assertTrue(os.path.exists(os.path.join(self.test_dir, "Diger", "bilinmeyen.xyz")))

   
    def test_undo_restores_files(self):
        self.organizer.organize(dry_run=False)
        result = self.organizer.undo_last()
        self.assertGreater(result["restored"], 0)
        self.assertTrue(os.path.exists(os.path.join(self.test_dir, "resim1.jpg")))

   
    def test_search_files_finds_matching_file(self):
        results = self.organizer.search_files("belge")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "belge1.pdf")

    
    def test_invalid_folder_raises_error(self):
        with self.assertRaises(OrganizerError):
            bad_organizer = FileOrganizer("/yolu/olmayan/bir/klasor_12345")
            bad_organizer.scan_files()

   
    def test_rename_to_existing_name_raises_error(self):
        with self.assertRaises(OrganizerError):
            self.organizer.rename_file("resim1.jpg", "belge1.pdf")

   
    def test_name_conflict_resolution(self):
        # Aynı isimde ikinci bir dosya oluştur ve organize et
        os.makedirs(os.path.join(self.test_dir, "Resimler"), exist_ok=True)
        with open(os.path.join(self.test_dir, "Resimler", "resim1.jpg"), "w") as f:
            f.write("önceden var olan dosya")

        self.organizer.organize(dry_run=False)
        conflict_path = os.path.join(self.test_dir, "Resimler", "resim1 (1).jpg")
        self.assertTrue(os.path.exists(conflict_path))


if __name__ == "__main__":
    unittest.main()
