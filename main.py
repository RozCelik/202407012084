

from organizer_core import FileOrganizer, OrganizerError


def print_menu():
    print("\n=== Dosya ve Klasör Düzenleme Otomasyon Aracı ===")
    print("1. Klasördeki dosyaları listele")
    print("2. Önizleme yap (dry-run)")
    print("3. Dosyaları organize et")
    print("4. Son işlemi geri al")
    print("5. Dosya ara")
    print("6. Dosya yeniden adlandır")
    print("7. Boş kategori klasörlerini temizle")
    print("0. Çıkış")


def main():
    target = input("Organize edilecek klasör yolunu girin: ").strip()

    try:
        organizer = FileOrganizer(target)
    except OrganizerError as e:
        print(f"Hata: {e}")
        return

    while True:
        print_menu()
        choice = input("Seçiminiz: ").strip()

        try:
            if choice == "1":
                files = organizer.scan_files()
                if not files:
                    print("Klasörde dosya bulunamadı.")
                for f in files:
                    print(f"  {f['name']:<30} {f['ext']:<10} {f['category']:<15} {f['size']} byte")

            elif choice == "2":
                result = organizer.organize(dry_run=True)
                print(f"Önizleme: {result['moved']} dosya taşınacaktı.")

            elif choice == "3":
                result = organizer.organize(dry_run=False)
                print(f"{result['moved']} dosya taşındı, {result['skipped']} dosya atlandı.")
                for err in result["errors"]:
                    print(f"  Hata: {err}")

            elif choice == "4":
                result = organizer.undo_last()
                print(f"{result['restored']} dosya geri alındı.")

            elif choice == "5":
                keyword = input("Aranacak kelime: ").strip()
                results = organizer.search_files(keyword)
                print(f"{len(results)} sonuç bulundu:")
                for f in results:
                    print(f"  {f['name']}")

            elif choice == "6":
                old_name = input("Eski dosya adı: ").strip()
                new_name = input("Yeni dosya adı: ").strip()
                organizer.rename_file(old_name, new_name)
                print("Dosya yeniden adlandırıldı.")

            elif choice == "7":
                removed = organizer.clear_empty_category_folders()
                print(f"{len(removed)} boş klasör silindi: {removed}")

            elif choice == "0":
                print("Programdan çıkılıyor...")
                break

            else:
                print("Geçersiz seçim, lütfen tekrar deneyin.")

        except OrganizerError as e:
            print(f"Hata: {e}")
        except Exception as e:  # Beklenmeyen hatalara karşı genel koruma
            print(f"Beklenmeyen bir hata oluştu: {e}")


if __name__ == "__main__":
    main()
