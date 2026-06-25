

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from organizer_core import FileOrganizer, OrganizerError


# ----------------------------------------------------------------------
# Renk paleti (modern, sade tema)
# ----------------------------------------------------------------------
COLORS = {
    "bg": "#1e1e2e",
    "panel": "#27293d",
    "accent": "#7aa2f7",
    "accent_dark": "#5670c4",
    "text": "#e6e6f0",
    "subtext": "#9a9ab0",
    "success": "#9ece6a",
    "warning": "#e0af68",
    "row_alt": "#2c2e44",
}

CATEGORY_COLORS = {
    "Resimler": "#7aa2f7",
    "Belgeler": "#9ece6a",
    "Videolar": "#f7768e",
    "Muzikler": "#bb9af7",
    "Arsivler": "#e0af68",
    "Kod_Dosyalari": "#7dcfff",
    "Diger": "#9a9ab0",
}


class OrganizerApp(tk.Tk):
    

    def __init__(self):
        super().__init__()
        self.title("Dosya ve Klasör Düzenleme Otomasyon Aracı")
        self.geometry("900x640")
        self.minsize(760, 520)
        self.configure(bg=COLORS["bg"])

        self.organizer = None
        self.target_dir = tk.StringVar()
        self.category_filter = tk.StringVar(value="Tümü")
        self.current_files = []          # son taranan dosyalar
        self.sort_state = {"col": None, "reverse": False}

        self._setup_style()
        self._build_menu_area()
        self._build_filter_bar()
        self._build_file_table()
        self._build_stats_panel()
        self._build_status_bar()

  
    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", background=COLORS["bg"], foreground=COLORS["text"],
                         font=("Segoe UI", 10))
        style.configure("TFrame", background=COLORS["bg"])
        style.configure("Panel.TFrame", background=COLORS["panel"])
        style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"])
        style.configure("Title.TLabel", background=COLORS["bg"], foreground=COLORS["text"],
                         font=("Segoe UI", 12, "bold"))
        style.configure("Subtle.TLabel", background=COLORS["panel"], foreground=COLORS["subtext"],
                         font=("Segoe UI", 9))
        style.configure("Stat.TLabel", background=COLORS["panel"], foreground=COLORS["text"],
                         font=("Segoe UI", 14, "bold"))

        style.configure("TEntry", fieldbackground=COLORS["panel"], foreground=COLORS["text"])
        style.configure("TCombobox", fieldbackground=COLORS["panel"], foreground=COLORS["text"])

        style.configure("TButton", background=COLORS["accent"], foreground="#10111a",
                         font=("Segoe UI", 9, "bold"), padding=6, borderwidth=0)
        style.map("TButton", background=[("active", COLORS["accent_dark"])])

        style.configure("Treeview", background=COLORS["panel"], fieldbackground=COLORS["panel"],
                         foreground=COLORS["text"], rowheight=26, borderwidth=0)
        style.configure("Treeview.Heading", background=COLORS["accent_dark"], foreground="#ffffff",
                         font=("Segoe UI", 9, "bold"), padding=4)
        style.map("Treeview", background=[("selected", COLORS["accent"])])


    def _build_menu_area(self):
        ttk.Label(self, text="📁  Dosya ve Klasör Düzenleme Otomasyon Aracı",
                  style="Title.TLabel").pack(anchor="w", padx=15, pady=(12, 0))

        top_frame = ttk.Frame(self, padding=(15, 8))
        top_frame.pack(fill="x")

        ttk.Label(top_frame, text="Hedef Klasör:").pack(side="left")
        entry = ttk.Entry(top_frame, textvariable=self.target_dir, width=48)
        entry.pack(side="left", padx=6)

        ttk.Button(top_frame, text="Klasör Seç", command=self.select_folder).pack(side="left", padx=3)
        ttk.Button(top_frame, text="Tara", command=self.scan_folder).pack(side="left", padx=3)

        action_frame = ttk.Frame(self, padding=(15, 0, 15, 8))
        action_frame.pack(fill="x")

        ttk.Button(action_frame, text="🔍 Önizleme (Dry-Run)", command=self.dry_run).pack(side="left", padx=3)
        ttk.Button(action_frame, text="📦 Organize Et", command=self.organize_files).pack(side="left", padx=3)
        ttk.Button(action_frame, text="↩ Geri Al (Undo)", command=self.undo_last).pack(side="left", padx=3)
        ttk.Button(action_frame, text="🧹 Boş Klasörleri Temizle", command=self.clear_empty).pack(side="left", padx=3)
        ttk.Button(action_frame, text="📊 İstatistikleri Göster", command=self.show_statistics).pack(side="left", padx=3)

    def _build_filter_bar(self):
        filter_frame = ttk.Frame(self, padding=(15, 0, 15, 8))
        filter_frame.pack(fill="x")

        ttk.Label(filter_frame, text="Ara:").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=22)
        search_entry.pack(side="left", padx=5)
        search_entry.bind("<KeyRelease>", lambda e: self._apply_filters())

        ttk.Label(filter_frame, text="Kategori:").pack(side="left", padx=(15, 0))
        self.category_combo = ttk.Combobox(filter_frame, textvariable=self.category_filter,
                                            state="readonly", width=18,
                                            values=["Tümü"])
        self.category_combo.pack(side="left", padx=5)
        self.category_combo.bind("<<ComboboxSelected>>", lambda e: self._apply_filters())

        ttk.Label(filter_frame, text="  (Sıralamak için sütun başlığına tıklayın)",
                  style="TLabel").pack(side="left", padx=10)

    def _build_file_table(self):
        table_frame = ttk.Frame(self, padding=(15, 0, 15, 8))
        table_frame.pack(fill="both", expand=True)

        columns = ("name", "ext", "size", "category")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=14)

        headings = {
            "name": "Dosya Adı",
            "ext": "Uzantı",
            "size": "Boyut (byte)",
            "category": "Kategori"
        }
        widths = {"name": 320, "ext": 100, "size": 140, "category": 160}
        for col in columns:
            self.tree.heading(col, text=headings[col],
                               command=lambda c=col: self._sort_by_column(c))
            self.tree.column(col, width=widths[col], anchor="w")

        self.tree.tag_configure("oddrow", background=COLORS["panel"])
        self.tree.tag_configure("evenrow", background=COLORS["row_alt"])

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")

    def _build_stats_panel(self):
        self.stats_frame = ttk.Frame(self, style="Panel.TFrame", padding=10)
        self.stats_frame.pack(fill="x", padx=15, pady=(0, 8))

        self.stats_total_label = ttk.Label(self.stats_frame, text="Toplam: 0 dosya",
                                            style="Stat.TLabel")
        self.stats_total_label.pack(side="left", padx=10)

        self.stats_size_label = ttk.Label(self.stats_frame, text="Toplam boyut: 0 byte",
                                           style="Subtle.TLabel")
        self.stats_size_label.pack(side="left", padx=10)

        self.stats_largest_label = ttk.Label(self.stats_frame, text="En büyük dosya: -",
                                              style="Subtle.TLabel")
        self.stats_largest_label.pack(side="left", padx=10)

    def _build_status_bar(self):
        self.status_var = tk.StringVar(value="Hazır.")
        status = ttk.Label(self, textvariable=self.status_var, anchor="w",
                            background=COLORS["accent_dark"], foreground="#ffffff", padding=6)
        status.pack(fill="x", side="bottom")


    def select_folder(self):
        path = filedialog.askdirectory()
        if path:
            self.target_dir.set(path)

    def _ensure_organizer(self):
        path = self.target_dir.get().strip()
        if not path:
            raise OrganizerError("Lütfen önce bir klasör seçin.")
        self.organizer = FileOrganizer(path)

    def scan_folder(self):
        try:
            self._ensure_organizer()
            self.current_files = self.organizer.scan_files()
            categories = ["Tümü"] + sorted({f["category"] for f in self.current_files})
            self.category_combo["values"] = categories
            self.category_filter.set("Tümü")
            self._apply_filters()
            self._refresh_stats()
            self.status_var.set(f"{len(self.current_files)} dosya bulundu.")
        except OrganizerError as e:
            messagebox.showerror("Hata", str(e))

  
    def _apply_filters(self):
        keyword = self.search_var.get().lower().strip()
        category = self.category_filter.get()

        filtered = self.current_files
        if keyword:
            filtered = [f for f in filtered if keyword in f["name"].lower()]
        if category and category != "Tümü":
            filtered = [f for f in filtered if f["category"] == category]

        if self.sort_state["col"]:
            filtered = self._sorted_list(filtered, self.sort_state["col"], self.sort_state["reverse"])

        self._populate_table(filtered)

    def _sort_by_column(self, col):
        if self.sort_state["col"] == col:
            self.sort_state["reverse"] = not self.sort_state["reverse"]
        else:
            self.sort_state["col"] = col
            self.sort_state["reverse"] = False
        self._apply_filters()

    @staticmethod
    def _sorted_list(files, col, reverse):
        key_map = {
            "name": lambda f: f["name"].lower(),
            "ext": lambda f: f["ext"].lower(),
            "size": lambda f: f["size"],
            "category": lambda f: f["category"].lower(),
        }
        return sorted(files, key=key_map.get(col, lambda f: f["name"]), reverse=reverse)

    def _populate_table(self, files):
        self.tree.delete(*self.tree.get_children())
        for i, f in enumerate(files):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(f["name"], f["ext"], f["size"], f["category"]),
                              tags=(tag,))


    def _refresh_stats(self):
        if not self.organizer:
            return
        try:
            stats = self.organizer.get_statistics()
        except OrganizerError:
            return

        self.stats_total_label.config(text=f"📁 Toplam: {stats['total_files']} dosya")
        self.stats_size_label.config(text=f"💾 Toplam boyut: {self._format_size(stats['total_size'])}")

        if stats["largest_file"]:
            lf = stats["largest_file"]
            self.stats_largest_label.config(
                text=f"⭐ En büyük dosya: {lf['name']} ({self._format_size(lf['size'])})")
        else:
            self.stats_largest_label.config(text="⭐ En büyük dosya: -")

    @staticmethod
    def _format_size(num_bytes):
        for unit in ["B", "KB", "MB", "GB"]:
            if num_bytes < 1024:
                return f"{num_bytes:.0f} {unit}" if unit == "B" else f"{num_bytes:.1f} {unit}"
            num_bytes /= 1024
        return f"{num_bytes:.1f} TB"

    def show_statistics(self):
        """Kategori bazında basit çubuk grafik içeren ayrı bir pencere açar."""
        try:
            self._ensure_organizer()
            stats = self.organizer.get_statistics()
        except OrganizerError as e:
            messagebox.showerror("Hata", str(e))
            return

        win = tk.Toplevel(self)
        win.title("İstatistik Dashboard")
        win.geometry("520x420")
        win.configure(bg=COLORS["bg"])

        ttk.Label(win, text="📊 Kategori Bazlı Dosya Dağılımı", style="Title.TLabel").pack(
            anchor="w", padx=15, pady=10)

        if not stats["by_category"]:
            ttk.Label(win, text="Görüntülenecek veri yok.").pack(padx=15)
            return

        canvas = tk.Canvas(win, bg=COLORS["panel"], highlightthickness=0, height=320)
        canvas.pack(fill="both", expand=True, padx=15, pady=10)

        max_count = max(c["count"] for c in stats["by_category"].values())
        bar_height = 28
        gap = 14
        y = 20
        max_bar_width = 320

        for category, info in sorted(stats["by_category"].items(), key=lambda kv: -kv[1]["count"]):
            count = info["count"]
            width = int((count / max_count) * max_bar_width) if max_count else 0
            color = CATEGORY_COLORS.get(category, COLORS["accent"])

            canvas.create_text(10, y + bar_height // 2, anchor="w",
                                text=category, fill=COLORS["text"], font=("Segoe UI", 9, "bold"))
            canvas.create_rectangle(140, y, 140 + width, y + bar_height,
                                     fill=color, outline="")
            canvas.create_text(150 + width, y + bar_height // 2, anchor="w",
                                text=f"{count} dosya", fill=COLORS["subtext"],
                                font=("Segoe UI", 9))
            y += bar_height + gap


    def dry_run(self):
        try:
            self._ensure_organizer()
            result = self.organizer.organize(dry_run=True)
            self.status_var.set(f"Önizleme: {result['moved']} dosya taşınacaktı.")
            messagebox.showinfo("Önizleme Sonucu",
                                 f"Taşınacak dosya sayısı: {result['moved']}\n"
                                 f"Atlanan: {result['skipped']}")
        except OrganizerError as e:
            messagebox.showerror("Hata", str(e))

    def organize_files(self):
        try:
            self._ensure_organizer()
            confirm = messagebox.askyesno(
                "Onay", "Dosyalar kategori klasörlerine taşınacak. Devam edilsin mi?")
            if not confirm:
                return

            result = self.organizer.organize(dry_run=False)
            msg = f"{result['moved']} dosya taşındı, {result['skipped']} dosya atlandı."
            if result["errors"]:
                msg += "\n\nHatalar:\n" + "\n".join(result["errors"])
            self.status_var.set(msg.splitlines()[0])
            messagebox.showinfo("İşlem Tamamlandı", msg)
            self.scan_folder()
        except OrganizerError as e:
            messagebox.showerror("Hata", str(e))

    def undo_last(self):
        try:
            self._ensure_organizer()
            result = self.organizer.undo_last()
            self.status_var.set(f"{result['restored']} dosya geri alındı.")
            messagebox.showinfo("Geri Alma", f"{result['restored']} dosya eski konumuna taşındı.")
            self.scan_folder()
        except OrganizerError as e:
            messagebox.showerror("Hata", str(e))

    def clear_empty(self):
        try:
            self._ensure_organizer()
            removed = self.organizer.clear_empty_category_folders()
            self.status_var.set(f"{len(removed)} boş klasör temizlendi.")
        except OrganizerError as e:
            messagebox.showerror("Hata", str(e))


if __name__ == "__main__":
    app = OrganizerApp()
    app.mainloop()
