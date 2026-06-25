

import os
import shutil
import json
from datetime import datetime


class OrganizerError(Exception):
    """Organizer'a özgü hatalar için özel exception sınıfı."""
    pass


class FileOrganizer:
    

    # Varsayılan uzantı -> kategori eşlemesi
    DEFAULT_CATEGORIES = {
        "Resimler": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"],
        "Belgeler": [".pdf", ".docx", ".doc", ".txt", ".xlsx", ".pptx", ".csv"],
        "Videolar": [".mp4", ".mkv", ".avi", ".mov", ".wmv"],
        "Muzikler": [".mp3", ".wav", ".flac", ".aac"],
        "Arsivler": [".zip", ".rar", ".7z", ".tar", ".gz"],
        "Kod_Dosyalari": [".py", ".java", ".cpp", ".c", ".js", ".html", ".css", ".json"],
        "Diger": []
    }

    def __init__(self, target_dir, config_path="organizer_config.json",
                 history_path="organizer_history.json"):
        if not isinstance(target_dir, str) or not target_dir.strip():
            raise OrganizerError("Geçersiz hedef klasör yolu verildi.")

        self.target_dir = os.path.abspath(target_dir)
        self.config_path = config_path
        self.history_path = history_path
        self.categories = dict(self.DEFAULT_CATEGORIES)
        self.history = []

        self._load_config()
        self._load_history()

  
    def _load_config(self):
       
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        self.categories.update(data)
        except (json.JSONDecodeError, OSError) as e:
            # Hata kontrolü: bozuk config dosyası uygulamayı çökertmemeli
            print(f"[Uyarı] Konfigürasyon dosyası okunamadı: {e}")

    def save_config(self):
        
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.categories, f, ensure_ascii=False, indent=4)
            return True
        except OSError as e:
            raise OrganizerError(f"Konfigürasyon kaydedilemedi: {e}")

    def _load_history(self):
        try:
            if os.path.exists(self.history_path):
                with open(self.history_path, "r", encoding="utf-8") as f:
                    self.history = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"[Uyarı] Geçmiş dosyası okunamadı: {e}")
            self.history = []

    def _save_history(self):
        try:
            with open(self.history_path, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=4)
        except OSError as e:
            print(f"[Uyarı] Geçmiş kaydedilemedi: {e}")

    def _get_category_for_extension(self, ext):
        ext = ext.lower()
        for category, extensions in self.categories.items():
            if ext in extensions:
                return category
        return "Diger"

    # ------------------------------------------------------------------
    # READ - Listeleme / tarama
    # ------------------------------------------------------------------
    def scan_files(self):
        """
        Hedef klasördeki (alt klasörler hariç) dosyaları listeler.
        Dönüş: [{"name":..., "ext":..., "size":..., "category":...}, ...]
        """
        if not os.path.isdir(self.target_dir):
            raise OrganizerError(f"Klasör bulunamadı: {self.target_dir}")

        results = []
        try:
            for entry in os.scandir(self.target_dir):
                if entry.is_file():
                    ext = os.path.splitext(entry.name)[1]
                    category = self._get_category_for_extension(ext)
                    results.append({
                        "name": entry.name,
                        "ext": ext if ext else "(uzantısız)",
                        "size": entry.stat().st_size,
                        "category": category
                    })
        except PermissionError as e:
            raise OrganizerError(f"Klasör okuma izni yok: {e}")

        return results

    def search_files(self, keyword):
        
        if not keyword:
            raise OrganizerError("Arama anahtar kelimesi boş olamaz.")
        keyword = keyword.lower()
        return [f for f in self.scan_files() if keyword in f["name"].lower()]

    
    def create_category_folder(self, category_name):
        path = os.path.join(self.target_dir, category_name)
        try:
            os.makedirs(path, exist_ok=True)
            return path
        except OSError as e:
            raise OrganizerError(f"Klasör oluşturulamadı ({category_name}): {e}")

    def add_custom_category(self, category_name, extensions):
        """Kullanıcının yeni bir kategori/uzantı eşlemesi tanımlamasına olanak verir."""
        if not category_name or not isinstance(extensions, list):
            raise OrganizerError("Geçersiz kategori tanımı.")
        normalized = [e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions]
        self.categories[category_name] = normalized
        self.save_config()

  
    def organize(self, dry_run=False):
      
        files = self.scan_files()
        if not files:
            return {"moved": 0, "skipped": 0, "errors": []}

        moved, skipped, errors = 0, 0, []
        session = {"timestamp": datetime.now().isoformat(), "moves": []}

        for f in files:
            src = os.path.join(self.target_dir, f["name"])
            category = f["category"]
            dest_dir = os.path.join(self.target_dir, category)
            dest = os.path.join(dest_dir, f["name"])

            try:
                if dry_run:
                    moved += 1
                    continue

                self.create_category_folder(category)

                # Aynı isimde dosya varsa üzerine yazmamak için isim çakışmasını çöz
                dest = self._resolve_name_conflict(dest)

                shutil.move(src, dest)
                session["moves"].append({"from": src, "to": dest})
                moved += 1

            except (OSError, shutil.Error) as e:
                skipped += 1
                errors.append(f"{f['name']}: {e}")

        if not dry_run and session["moves"]:
            self.history.append(session)
            self._save_history()

        return {"moved": moved, "skipped": skipped, "errors": errors}

    @staticmethod
    def _resolve_name_conflict(dest_path):
      
        if not os.path.exists(dest_path):
            return dest_path

        base, ext = os.path.splitext(dest_path)
        counter = 1
        new_path = f"{base} ({counter}){ext}"
        while os.path.exists(new_path):
            counter += 1
            new_path = f"{base} ({counter}){ext}"
        return new_path

    def rename_file(self, old_name, new_name):
       
        old_path = os.path.join(self.target_dir, old_name)
        new_path = os.path.join(self.target_dir, new_name)

        if not os.path.exists(old_path):
            raise OrganizerError(f"Dosya bulunamadı: {old_name}")
        if os.path.exists(new_path):
            raise OrganizerError(f"'{new_name}' adında bir dosya zaten var.")

        try:
            os.rename(old_path, new_path)
            return True
        except OSError as e:
            raise OrganizerError(f"Yeniden adlandırma başarısız: {e}")

    # ------------------------------------------------------------------
    # DELETE - Geri alma / temizlik
    # ------------------------------------------------------------------
    def undo_last(self):
     
        if not self.history:
            raise OrganizerError("Geri alınacak bir işlem bulunamadı.")

        session = self.history.pop()
        restored, failed = 0, []

        for move in reversed(session["moves"]):
            try:
                if os.path.exists(move["to"]):
                    shutil.move(move["to"], move["from"])
                    restored += 1
                else:
                    failed.append(move["to"])
            except (OSError, shutil.Error) as e:
                failed.append(f"{move['to']}: {e}")

        self._save_history()
        return {"restored": restored, "failed": failed}

    # ------------------------------------------------------------------
    # İSTATİSTİK / ANALİZ (Hafta 3 - Gelişmiş Özellikler)
    # ------------------------------------------------------------------
    def get_statistics(self):
      
        files = self.scan_files()

        by_category = {}
        total_size = 0
        largest = None

        for f in files:
            cat = f["category"]
            by_category.setdefault(cat, {"count": 0, "size": 0})
            by_category[cat]["count"] += 1
            by_category[cat]["size"] += f["size"]
            total_size += f["size"]

            if largest is None or f["size"] > largest["size"]:
                largest = {"name": f["name"], "size": f["size"]}

        return {
            "total_files": len(files),
            "total_size": total_size,
            "by_category": by_category,
            "largest_file": largest
        }

    def clear_empty_category_folders(self):
 
        removed = []
        for category in self.categories:
            path = os.path.join(self.target_dir, category)
            if os.path.isdir(path) and not os.listdir(path):
                try:
                    os.rmdir(path)
                    removed.append(category)
                except OSError as e:
                    print(f"[Uyarı] Silinemedi {category}: {e}")
        return removed
