import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from datetime import datetime
import mysql.connector

# ======================================================
# PALET WARNA & FONT (dipakai bersama oleh seluruh UI)
# Brand: Navy (0B1849) • Hijau Tua (124D1C) • Emas (E4B028) • Krem (EBEDE3)
# ======================================================
WARNA_NAVY        = "#0B1849"   # navy pekat, dipakai untuk header/top bar & teks
WARNA_NAVY_HOVER  = "#152563"   # navy sedikit lebih terang untuk hover
WARNA_NAVY_MUTED  = "#3C4670"   # navy pudar untuk tab non-aktif

WARNA_BG          = "#EBEDE3"   # latar utama, krem hangat
WARNA_PANEL       = "#FFFFFF"   # latar panel/kartu, kontras bersih di atas krem
WARNA_PANEL_ALT   = "#F5F6EF"   # varian panel lebih lembut (mis. header info)

WARNA_PRIMER      = "#124D1C"   # hijau tua (aksi positif/bayar)
WARNA_PRIMER_HOVER= "#0C3714"
WARNA_AKSEN       = "#E4B028"   # emas (aksi dapur/perhatian)
WARNA_AKSEN_HOVER = "#C79A1F"
WARNA_BAHAYA      = "#8A2A34"   # merah anggur, senada dgn palet (hapus/selesai)
WARNA_BAHAYA_HOVER= "#701F27"
WARNA_NETRAL      = "#DDE0D2"   # tombol sekunder/netral
WARNA_NETRAL_HOVER= "#CBCFBE"

WARNA_TEKS        = "#0B1849"   # teks utama pakai navy brand, tegas & kontras
WARNA_TEKS_MUTED  = "#5B6377"
WARNA_TEKS_TERANG = "#EBEDE3"   # teks di atas latar gelap (navy)
WARNA_BORDER      = "#DBDDCF"
WARNA_HEADER      = "#0B1849"   # header tabel navy
WARNA_HEADER_TEKS = "#EBEDE3"
WARNA_ROW_GANJIL  = "#FFFFFF"
WARNA_ROW_GENAP   = "#F4F5EE"
WARNA_SELECT      = "#F2DA9C"   # highlight seleksi emas lembut

FONT_JUDUL   = ("Segoe UI", 17, "bold")
FONT_SUBJUDUL= ("Segoe UI", 11, "bold")
FONT_NORMAL  = ("Segoe UI", 10)
FONT_KECIL   = ("Segoe UI", 9)
FONT_TOTAL   = ("Segoe UI", 16, "bold")
FONT_TAB     = ("Segoe UI", 11, "bold")
FONT_BRAND   = ("Segoe UI", 15, "bold")

# --- VARIABEL GLOBAL (mengikuti logika kasir.py) ---
nomor_order_global = 1      # nomor order dimulai dari 1, bertambah tiap transaksi
keranjang_saat_ini = []     # keranjang belanja untuk tab Kasir
produk_kasir_terpilih = None  # menyimpan data produk yang sedang dipilih di tab Kasir

def ambil_nomor_order_terakhir():
    """Mengambil nomor order tertinggi dari database saat startup desktop"""
    global nomor_order_global
    try:
        koneksi = mysql.connector.connect(
            host="localhost", user="root", password="", database="db_restoran"
        )
        cursor = koneksi.cursor()
        cursor.execute("SELECT MAX(nomor_order) FROM log_pesanan")
        result = cursor.fetchone()
        if result and result[0] is not None:
            nomor_order_global = int(result[0]) + 1
        else:
            nomor_order_global = 1
    except mysql.connector.Error:
        nomor_order_global = 1
    finally:
        if 'koneksi' in locals() and koneksi.is_connected():
            cursor.close()
            koneksi.close()

def ambil_data_dari_db(kategori_dipilih):
    """Fungsi mengambil data dari MySQL berdasarkan kategori"""
    try:
        koneksi = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="db_restoran"
        )
        cursor = koneksi.cursor()
        
        query = "SELECT nama, harga, stok, deskripsi FROM produk WHERE kategori = %s"
        cursor.execute(query, (kategori_dipilih,))
        tabel_data = cursor.fetchall()
        
        return tabel_data
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Gagal mengambil data:\n{err}")
        return []
    finally:
        if 'koneksi' in locals() and koneksi.is_connected():
            cursor.close()
            koneksi.close()

# ======================================================
# FUNGSI-FUNGSI UNTUK TAB KASIR
# ======================================================

def ambil_produk_untuk_kasir(kategori_dipilih):
    """Sama seperti ambil_data_dari_db, dipisah agar tab Kasir tidak
    bergantung pada tab Gudang."""
    try:
        koneksi = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="db_restoran"
        )
        cursor = koneksi.cursor()

        query = "SELECT nama, harga, stok, deskripsi FROM produk WHERE kategori = %s"
        cursor.execute(query, (kategori_dipilih,))
        tabel_data = cursor.fetchall()

        return tabel_data
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Gagal mengambil data produk:\n{err}")
        return []
    finally:
        if 'koneksi' in locals() and koneksi.is_connected():
            cursor.close()
            koneksi.close()


def jumlah_di_keranjang(nama_produk):
    """Menghitung berapa banyak produk dengan nama tertentu yang sudah
    ada di keranjang saat ini (agar validasi stok tetap akurat sebelum
    pembayaran benar-benar disimpan ke database)."""
    return sum(order['jumlah'] for order in keranjang_saat_ini if order['menu'] == nama_produk)


def _isi_ulang_striping(tree):
    """Memberi warna selang-seling (zebra stripe) pada baris Treeview
    agar tabel lebih mudah dibaca."""
    for i, row_id in enumerate(tree.get_children()):
        tag = "genap" if i % 2 == 0 else "ganjil"
        tree.item(row_id, tags=(tag,))


def update_tampilan_produk_kasir():
    """Menampilkan daftar produk sesuai kategori terpilih di tab Kasir."""
    global produk_kasir_terpilih
    for row in tree_produk_kasir.get_children():
        tree_produk_kasir.delete(row)

    kategori_terpilih = var_kategori_kasir.get()
    daftar_menu = ambil_produk_untuk_kasir(kategori_terpilih)

    for item in daftar_menu:
        nama, harga, stok, deskripsi = item
        tag_stok = "stok_habis" if stok <= 0 else ""
        tree_produk_kasir.insert("", tk.END, values=(nama, f"Rp {harga:,}", stok, deskripsi), tags=(tag_stok,))

    _isi_ulang_striping(tree_produk_kasir)
    produk_kasir_terpilih = None
    label_pilihan_kasir.config(text="Belum ada produk dipilih", fg=WARNA_TEKS_MUTED)


def pilih_produk_kasir(event):
    """Dipanggil saat user memilih salah satu baris produk di Treeview."""
    global produk_kasir_terpilih
    selected = tree_produk_kasir.selection()
    if not selected:
        produk_kasir_terpilih = None
        label_pilihan_kasir.config(text="Belum ada produk dipilih", fg=WARNA_TEKS_MUTED)
        return

    nilai = tree_produk_kasir.item(selected[0], "values")
    nama, harga_str, stok, deskripsi = nilai
    harga = int(str(harga_str).replace("Rp", "").replace(",", "").strip())
    produk_kasir_terpilih = {
        'nama': nama,
        'harga': harga,
        'stok': int(stok),
        'deskripsi': deskripsi
    }
    label_pilihan_kasir.config(text=f"Dipilih: {nama}  •  Rp {harga:,}  •  Stok {stok}", fg=WARNA_PRIMER)


def tambah_ke_keranjang():
    """Menambahkan produk terpilih ke keranjang, mengikuti alur validasi
    yang sama seperti fungsi kasir() pada kasir.py."""
    if produk_kasir_terpilih is None:
        messagebox.showwarning("Peringatan", "Pilih produk terlebih dahulu!")
        return

    try:
        jumlah = int(spin_jumlah.get())
    except ValueError:
        messagebox.showerror("Input Salah", "Jumlah harus berupa angka!")
        return

    if jumlah <= 0:
        messagebox.showwarning("Peringatan", "Jumlah harus lebih dari 0!")
        return

    sisa_stok = produk_kasir_terpilih['stok'] - jumlah_di_keranjang(produk_kasir_terpilih['nama'])
    if jumlah > sisa_stok:
        messagebox.showwarning("Stok Tidak Cukup", f"Sisa stok {produk_kasir_terpilih['nama']}: {sisa_stok}")
        return

    note = entry_note_kasir.get().strip() or "Tidak ada"
    waktu_sekarang = datetime.now().strftime("%H:%M:%S")

    data_order = {
        "menu": produk_kasir_terpilih['nama'],
        "harga": produk_kasir_terpilih['harga'],
        "jumlah": jumlah,
        "total": produk_kasir_terpilih['harga'] * jumlah,
        "note": note,
        "time": waktu_sekarang
    }
    keranjang_saat_ini.append(data_order)

    entry_note_kasir.delete(0, tk.END)
    spin_jumlah.delete(0, tk.END)
    spin_jumlah.insert(0, "1")

    update_tampilan_keranjang()


def update_tampilan_keranjang():
    """Merender ulang isi keranjang & total belanja di panel kanan."""
    for row in tree_keranjang.get_children():
        tree_keranjang.delete(row)

    total_semua = 0
    for idx, order in enumerate(keranjang_saat_ini):
        tree_keranjang.insert("", tk.END, iid=str(idx),
                               values=(order['menu'], order['jumlah'], f"Rp {order['total']:,}"))
        total_semua += order['total']

    _isi_ulang_striping(tree_keranjang)
    label_total_kasir.config(text=f"Total: Rp {total_semua:,}")
    label_jumlah_item_kasir.config(text=f"{len(keranjang_saat_ini)} item di keranjang")
    btn_bayar.config(state=("normal" if keranjang_saat_ini else "disabled"))


def hapus_item_keranjang():
    """Menghapus satu item yang dipilih di keranjang."""
    selected = tree_keranjang.selection()
    if not selected:
        messagebox.showwarning("Peringatan", "Pilih item keranjang yang ingin dihapus!")
        return

    idx = int(selected[0])
    del keranjang_saat_ini[idx]
    update_tampilan_keranjang()


def proses_bayar():
    """Menyimpan seluruh isi keranjang ke tabel log_pesanan, mengurangi
    stok di tabel produk, lalu menampilkan struk seperti pada kasir.py."""
    global nomor_order_global

    if not keranjang_saat_ini:
        messagebox.showwarning("Peringatan", "Keranjang masih kosong!")
        return

    try:
        koneksi = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="db_restoran"
        )
        cursor = koneksi.cursor()

        query_insert_log = """
        INSERT INTO log_pesanan (nomor_order, time, menu, harga, jumlah, total, note)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        query_update_stok = "UPDATE produk SET stok = stok - %s WHERE nama = %s"

        total_final = 0
        struk_baris = []
        for order in keranjang_saat_ini:
            cursor.execute(query_insert_log, (
                nomor_order_global, order['time'], order['menu'], order['harga'],
                order['jumlah'], order['total'], order['note']
            ))
            cursor.execute(query_update_stok, (order['jumlah'], order['menu']))
            total_final += order['total']
            struk_baris.append(f"{order['menu']:<20} x{order['jumlah']:<3} Rp{order['total']:>10,}")

        koneksi.commit()

    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Gagal menyimpan pesanan:\n{err}")
        return
    finally:
        if 'koneksi' in locals() and koneksi.is_connected():
            cursor.close()
            koneksi.close()

    struk_teks = (
        f"STRUK PEMBELIAN - Order #{nomor_order_global:0>4}\n"
        + "-" * 40 + "\n"
        + "\n".join(struk_baris)
        + "\n" + "-" * 40
        + f"\nTOTAL BAYAR: Rp{total_final:,}"
    )
    messagebox.showinfo("Pembayaran Berhasil", struk_teks)

    keranjang_saat_ini.clear()
    nomor_order_global += 1
    update_tampilan_keranjang()
    update_tampilan_produk_kasir()


# ======================================================
# FUNGSI-FUNGSI UNTUK TAB DAPUR
# ======================================================

def ambil_pesanan_dari_db():
    """Mengambil seluruh antrean pesanan dari tabel log_pesanan."""
    try:
        koneksi = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="db_restoran"
        )
        cursor = koneksi.cursor()

        query = "SELECT id_log, nomor_order, time, menu, jumlah, note FROM log_pesanan ORDER BY nomor_order, id_log"
        cursor.execute(query)
        tabel_data = cursor.fetchall()

        return tabel_data
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Gagal mengambil data pesanan:\n{err}")
        return []
    finally:
        if 'koneksi' in locals() and koneksi.is_connected():
            cursor.close()
            koneksi.close()


def update_tampilan_dapur():
    """Merender ulang antrean pesanan di tab Dapur.
    id_log tiap baris disimpan sebagai iid (bukan sebagai kolom yang
    tampil) agar setiap MENU bisa ditandai selesai satu per satu,
    tanpa menghapus baris menu lain dalam order yang sama."""
    for row in tree_dapur.get_children():
        tree_dapur.delete(row)

    data = ambil_pesanan_dari_db()
    for id_log, nomor, waktu, menu, jumlah, note in data:
        tree_dapur.insert("", tk.END, iid=str(id_log),
                           values=(f"{nomor:0>4}", str(waktu), menu, jumlah, note))

    _isi_ulang_striping(tree_dapur)

    if not data:
        label_status_dapur.config(text="Belum ada pesanan masuk.", fg=WARNA_TEKS_MUTED)
    else:
        jumlah_order_unik = len({row[1] for row in data})
        label_status_dapur.config(text=f"{jumlah_order_unik} order aktif  •  {len(data)} baris pesanan", fg=WARNA_PRIMER)


def selesaikan_pesanan_dapur():
    """Menghapus HANYA satu baris menu yang dipilih (berdasarkan id_log)
    dari log_pesanan — bukan seluruh order — karena satu order bisa
    berisi beberapa menu yang selesai di waktu berbeda."""
    selected = tree_dapur.selection()
    if not selected:
        messagebox.showwarning("Peringatan", "Pilih salah satu baris menu yang ingin diselesaikan!")
        return

    id_log_terpilih = int(selected[0])
    nomor_order_terpilih, waktu, menu_terpilih, jumlah, note = tree_dapur.item(selected[0], "values")

    konfirmasi = messagebox.askyesno(
        "Konfirmasi",
        f"Tandai \"{menu_terpilih}\" (Order #{nomor_order_terpilih}) sebagai selesai?\n(Baris menu ini akan dihapus dari antrean)"
    )
    if not konfirmasi:
        return

    try:
        koneksi = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="db_restoran"
        )
        cursor = koneksi.cursor()
        cursor.execute("DELETE FROM log_pesanan WHERE id_log = %s", (id_log_terpilih,))
        koneksi.commit()
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Gagal menyelesaikan pesanan:\n{err}")
        return
    finally:
        if 'koneksi' in locals() and koneksi.is_connected():
            cursor.close()
            koneksi.close()

    messagebox.showinfo("Berhasil", f"\"{menu_terpilih}\" (Order #{nomor_order_terpilih}) berhasil diselesaikan.")
    update_tampilan_dapur()


def on_tab_changed(event):
    """Menyegarkan data setiap kali user berpindah tab, karena data
    di database bisa berubah dari tab lain."""
    tab_terpilih = event.widget.tab(event.widget.select(), "text").strip()
    if tab_terpilih == "Dapur":
        update_tampilan_dapur()
    elif tab_terpilih == "Gudang":
        update_tampilan_tabel()
    elif tab_terpilih == "Kasir":
        update_tampilan_produk_kasir()


def update_tampilan_tabel():
    """Fungsi memperbarui isi tabel Treeview di menu Gudang"""
    for row in tree.get_children():
        tree.delete(row)
        
    kategori_terpilih = var_kategori.get()
    daftar_menu = ambil_data_dari_db(kategori_terpilih)
    
    for item in daftar_menu:
        tag_stok = "stok_habis" if item[2] <= 0 else ("stok_menipis" if item[2] <= 5 else "")
        tree.insert("", tk.END, values=(item[0], f"Rp {item[1]:,}", item[2], item[3]), tags=(tag_stok,))

    _isi_ulang_striping(tree)
    label_status_gudang.config(text=f"{len(daftar_menu)} item pada kategori \"{kategori_terpilih}\"")


# ======================================================
# WIDGET-WIDGET BANTUAN UNTUK TAMPILAN YANG KONSISTEN
# ======================================================

def buat_tombol(parent, text, command, warna, warna_hover, fg="white", font=FONT_SUBJUDUL, padx=16, pady=8):
    """Membuat tombol flat bergaya modern dengan efek hover sederhana."""
    btn = tk.Button(
        parent, text=text, command=command,
        bg=warna, fg=fg, activebackground=warna_hover, activeforeground=fg,
        font=font, relief="flat", bd=0, padx=padx, pady=pady, cursor="hand2"
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=warna_hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=warna))
    return btn


def gaya_radiobutton(rb):
    rb.config(
        font=FONT_NORMAL, bg=WARNA_PANEL, fg=WARNA_TEKS,
        activebackground=WARNA_PANEL, selectcolor=WARNA_SELECT,
        indicatoron=True, cursor="hand2", padx=6, pady=3
    )


def buat_judul_aksen(parent, text, bg=WARNA_BG, warna_aksen=WARNA_AKSEN,
                      fill="x", side="top", **pack_opts):
    """Membuat judul section dengan garis aksen di sisi kiri,
    memberi identitas visual brand tanpa mengubah struktur/UX asli."""
    bungkus = tk.Frame(parent, bg=bg)
    bungkus.pack(fill=fill, side=side, **pack_opts)
    tk.Frame(bungkus, bg=warna_aksen, width=5, height=26).pack(side="left", padx=(0, 10))
    label = tk.Label(bungkus, text=text, font=FONT_JUDUL, bg=bg, fg=WARNA_TEKS)
    label.pack(side="left", anchor="w")
    return bungkus, label


# --- KONFIGURASI WINDOW UTAMA ---
root = tk.Tk()
root.title("Sistem Utama Restoran")
root.geometry("1080x660")
root.minsize(950, 560)
root.configure(bg=WARNA_NAVY)

# --- TOP BAR BRAND (navy, dengan aksen emas) ---
frame_topbar = tk.Frame(root, bg=WARNA_NAVY, height=58)
frame_topbar.pack(fill="x", side="top")
frame_topbar.pack_propagate(False)

frame_brand = tk.Frame(frame_topbar, bg=WARNA_NAVY)
frame_brand.pack(side="left", padx=22, pady=8)
tk.Label(frame_brand, text="🍽", font=("Segoe UI", 18), bg=WARNA_NAVY, fg=WARNA_AKSEN).pack(side="left", padx=(0, 10))
frame_brand_teks = tk.Frame(frame_brand, bg=WARNA_NAVY)
frame_brand_teks.pack(side="left")
tk.Label(frame_brand_teks, text="Sistem Utama Restoran", font=FONT_BRAND,
         bg=WARNA_NAVY, fg=WARNA_TEKS_TERANG).pack(anchor="w")
tk.Label(frame_brand_teks, text="Kasir  •  Dapur  •  Gudang", font=FONT_KECIL,
         bg=WARNA_NAVY, fg=WARNA_AKSEN).pack(anchor="w")

# garis aksen emas tipis pemisah top bar
tk.Frame(root, bg=WARNA_AKSEN, height=3).pack(fill="x", side="top")

# --- STYLE TTK GLOBAL (Notebook & Treeview) ---
style = ttk.Style(root)
style.theme_use("clam")

style.configure("TNotebook", background=WARNA_NAVY, borderwidth=0, tabmargins=(14, 10, 14, 0))
style.configure("TNotebook.Tab", font=FONT_TAB, padding=(22, 12),
                background=WARNA_NAVY_MUTED, foreground=WARNA_TEKS_TERANG, borderwidth=0)
style.map("TNotebook.Tab",
          background=[("selected", WARNA_BG)],
          foreground=[("selected", WARNA_PRIMER)])

style.configure("Treeview", font=FONT_NORMAL, rowheight=30,
                background=WARNA_PANEL, fieldbackground=WARNA_PANEL,
                foreground=WARNA_TEKS, borderwidth=0)
style.configure("Treeview.Heading", font=FONT_SUBJUDUL,
                background=WARNA_HEADER, foreground=WARNA_HEADER_TEKS,
                relief="flat", padding=(8, 9))
style.map("Treeview.Heading", background=[("active", WARNA_HEADER)])
style.map("Treeview",
          background=[("selected", WARNA_SELECT)],
          foreground=[("selected", WARNA_TEKS)])

style.configure("Vertical.TScrollbar", background=WARNA_NAVY_MUTED, troughcolor=WARNA_BG,
                borderwidth=0, arrowsize=12)
style.map("Vertical.TScrollbar", background=[("active", WARNA_NAVY)])

# --- MEMBUAT NAVIGASI TAB (MENU BESAR) ---
notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=0, pady=0)
notebook.bind("<<NotebookTabChanged>>", lambda event: on_tab_changed(event))

# Daftar kategori dipakai bersama oleh tab Kasir & Gudang
kategori_opsi = ["Makanan Ringan", "Makanan Berat", "Makanan Penutup", "Minuman", "Menu Tambahan"]

# ======================================================
# 1. FRAME MENU KASIR
# ======================================================
tab_kasir = tk.Frame(notebook, bg=WARNA_BG)
notebook.add(tab_kasir, text="  🧾  Kasir  ")

# --- Panel kiri: kategori + daftar produk ---
frame_kiri_kasir = tk.Frame(tab_kasir, bg=WARNA_BG)
frame_kiri_kasir.pack(side="left", fill="both", expand=True, padx=(15, 8), pady=15)

buat_judul_aksen(frame_kiri_kasir, "Pilih Menu", bg=WARNA_BG, pady=(0, 12))

frame_kategori_kasir = tk.LabelFrame(frame_kiri_kasir, text=" Kategori ", font=FONT_SUBJUDUL,
                                      bg=WARNA_PANEL, fg=WARNA_TEKS, padx=12, pady=10,
                                      relief="flat", highlightbackground=WARNA_BORDER, highlightthickness=1)
frame_kategori_kasir.pack(fill="x")

var_kategori_kasir = tk.StringVar(value="Makanan Ringan")
for kat in kategori_opsi:
    rb = tk.Radiobutton(
        frame_kategori_kasir,
        text=kat,
        variable=var_kategori_kasir,
        value=kat,
        command=lambda: update_tampilan_produk_kasir()
    )
    gaya_radiobutton(rb)
    rb.pack(side="left", padx=6)

frame_produk_kasir = tk.Frame(frame_kiri_kasir, bg=WARNA_PANEL, highlightbackground=WARNA_BORDER, highlightthickness=1)
frame_produk_kasir.pack(fill="both", expand=True, pady=10)

kolom_produk_kasir = ("nama", "harga", "stok", "deskripsi")
tree_produk_kasir = ttk.Treeview(frame_produk_kasir, columns=kolom_produk_kasir, show="headings")

tree_produk_kasir.heading("nama", text="Nama Menu")
tree_produk_kasir.heading("harga", text="Harga")
tree_produk_kasir.heading("stok", text="Stok")
tree_produk_kasir.heading("deskripsi", text="Deskripsi")

tree_produk_kasir.column("nama", width=150)
tree_produk_kasir.column("harga", width=100, anchor="center")
tree_produk_kasir.column("stok", width=60, anchor="center")
tree_produk_kasir.column("deskripsi", width=260)

tree_produk_kasir.tag_configure("genap", background=WARNA_ROW_GENAP)
tree_produk_kasir.tag_configure("ganjil", background=WARNA_ROW_GANJIL)
tree_produk_kasir.tag_configure("stok_habis", foreground="#8A90A8")

tree_produk_kasir.pack(side="left", fill="both", expand=True, padx=1, pady=1)
tree_produk_kasir.bind("<<TreeviewSelect>>", pilih_produk_kasir)

scrollbar_produk_kasir = ttk.Scrollbar(frame_produk_kasir, orient="vertical", command=tree_produk_kasir.yview)
tree_produk_kasir.configure(yscrollcommand=scrollbar_produk_kasir.set)
scrollbar_produk_kasir.pack(side="right", fill="y")

frame_tambah_kasir = tk.LabelFrame(frame_kiri_kasir, text=" Tambah ke Keranjang ", font=FONT_SUBJUDUL,
                                    bg=WARNA_PANEL, fg=WARNA_TEKS, padx=12, pady=12,
                                    relief="flat", highlightbackground=WARNA_BORDER, highlightthickness=1)
frame_tambah_kasir.pack(fill="x", pady=(0, 4))

label_pilihan_kasir = tk.Label(frame_tambah_kasir, text="Belum ada produk dipilih",
                                font=FONT_KECIL, bg=WARNA_PANEL, fg=WARNA_TEKS_MUTED)
label_pilihan_kasir.grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 8))

tk.Label(frame_tambah_kasir, text="Jumlah:", font=FONT_NORMAL, bg=WARNA_PANEL, fg=WARNA_TEKS).grid(row=1, column=0, sticky="w")
spin_jumlah = tk.Spinbox(frame_tambah_kasir, from_=1, to=999, width=6, font=FONT_NORMAL,
                          relief="flat", highlightbackground=WARNA_BORDER, highlightthickness=1, justify="center")
spin_jumlah.grid(row=1, column=1, padx=(6, 20), ipady=3)

tk.Label(frame_tambah_kasir, text="Catatan:", font=FONT_NORMAL, bg=WARNA_PANEL, fg=WARNA_TEKS).grid(row=1, column=2, sticky="w")
entry_note_kasir = tk.Entry(frame_tambah_kasir, width=28, font=FONT_NORMAL,
                             relief="flat", highlightbackground=WARNA_BORDER, highlightthickness=1)
entry_note_kasir.grid(row=1, column=3, padx=6, ipady=3)

btn_tambah_keranjang = buat_tombol(frame_tambah_kasir, "+ Tambah", tambah_ke_keranjang, WARNA_PRIMER, WARNA_PRIMER_HOVER)
btn_tambah_keranjang.grid(row=1, column=4, padx=(15, 0))

# --- Panel kanan: keranjang belanja ---
frame_kanan_kasir = tk.Frame(tab_kasir, bg=WARNA_PANEL, width=320,
                              highlightbackground=WARNA_BORDER, highlightthickness=1)
frame_kanan_kasir.pack(side="right", fill="y", padx=(8, 15), pady=15)
frame_kanan_kasir.pack_propagate(False)

buat_judul_aksen(frame_kanan_kasir, "Keranjang Belanja", bg=WARNA_PANEL,
                  warna_aksen=WARNA_PRIMER, padx=16, pady=(16, 2))
label_jumlah_item_kasir = tk.Label(frame_kanan_kasir, text="0 item di keranjang", font=FONT_KECIL, bg=WARNA_PANEL, fg=WARNA_TEKS_MUTED)
label_jumlah_item_kasir.pack(anchor="w", padx=16, pady=(0, 10))

frame_tree_keranjang = tk.Frame(frame_kanan_kasir, bg=WARNA_PANEL)
frame_tree_keranjang.pack(fill="both", expand=True, padx=16)

kolom_keranjang = ("menu", "jumlah", "total")
tree_keranjang = ttk.Treeview(frame_tree_keranjang, columns=kolom_keranjang, show="headings", height=13)

tree_keranjang.heading("menu", text="Menu")
tree_keranjang.heading("jumlah", text="Qty")
tree_keranjang.heading("total", text="Total")

tree_keranjang.column("menu", width=150)
tree_keranjang.column("jumlah", width=45, anchor="center")
tree_keranjang.column("total", width=95, anchor="e")

tree_keranjang.tag_configure("genap", background=WARNA_ROW_GENAP)
tree_keranjang.tag_configure("ganjil", background=WARNA_ROW_GANJIL)

tree_keranjang.pack(side="left", fill="both", expand=True)

scrollbar_keranjang = ttk.Scrollbar(frame_tree_keranjang, orient="vertical", command=tree_keranjang.yview)
tree_keranjang.configure(yscrollcommand=scrollbar_keranjang.set)
scrollbar_keranjang.pack(side="right", fill="y")

frame_total_kasir = tk.Frame(frame_kanan_kasir, bg=WARNA_PANEL)
frame_total_kasir.pack(fill="x", padx=16, pady=(14, 4))

label_total_kasir = tk.Label(frame_total_kasir, text="Total: Rp 0", font=FONT_TOTAL, bg=WARNA_PANEL, fg=WARNA_PRIMER)
label_total_kasir.pack(anchor="w")

frame_aksi_keranjang = tk.Frame(frame_kanan_kasir, bg=WARNA_PANEL)
frame_aksi_keranjang.pack(fill="x", padx=16, pady=(10, 16), side="bottom")

btn_hapus_item_keranjang = buat_tombol(frame_aksi_keranjang, "Hapus Item Terpilih", hapus_item_keranjang,
                                        WARNA_NETRAL, WARNA_NETRAL_HOVER, fg=WARNA_TEKS, font=FONT_NORMAL, pady=9)
btn_hapus_item_keranjang.pack(fill="x", pady=(0, 8))

btn_bayar = buat_tombol(frame_aksi_keranjang, "BAYAR", proses_bayar, WARNA_PRIMER, WARNA_PRIMER_HOVER,
                         font=("Segoe UI", 13, "bold"), pady=12)
btn_bayar.pack(fill="x")
btn_bayar.config(state="disabled")

# Ambil data produk kasir untuk pertama kali
update_tampilan_produk_kasir()

# ======================================================
# 2. FRAME MENU DAPUR
# ======================================================
tab_dapur = tk.Frame(notebook, bg=WARNA_BG)
notebook.add(tab_dapur, text="  🍳  Dapur  ")

frame_header_dapur = tk.Frame(tab_dapur, bg=WARNA_BG)
frame_header_dapur.pack(fill="x", padx=20, pady=(18, 6))

buat_judul_aksen(frame_header_dapur, "Antrean Pesanan", bg=WARNA_BG,
                  warna_aksen=WARNA_AKSEN, fill=None, side="left")

label_status_dapur = tk.Label(frame_header_dapur, text="", font=FONT_NORMAL, bg=WARNA_BG, fg=WARNA_TEKS_MUTED)
label_status_dapur.pack(side="right")

frame_tree_dapur = tk.Frame(tab_dapur, bg=WARNA_PANEL, highlightbackground=WARNA_BORDER, highlightthickness=1)
frame_tree_dapur.pack(fill="both", expand=True, padx=20, pady=5)

kolom_dapur = ("nomor_order", "waktu", "menu", "jumlah", "note")
tree_dapur = ttk.Treeview(frame_tree_dapur, columns=kolom_dapur, show="headings")

tree_dapur.heading("nomor_order", text="No. Order")
tree_dapur.heading("waktu", text="Waktu")
tree_dapur.heading("menu", text="Menu")
tree_dapur.heading("jumlah", text="Qty")
tree_dapur.heading("note", text="Catatan")

tree_dapur.column("nomor_order", width=90, anchor="center")
tree_dapur.column("waktu", width=90, anchor="center")
tree_dapur.column("menu", width=200)
tree_dapur.column("jumlah", width=60, anchor="center")
tree_dapur.column("note", width=280)

tree_dapur.tag_configure("genap", background=WARNA_ROW_GENAP)
tree_dapur.tag_configure("ganjil", background=WARNA_ROW_GANJIL)

tree_dapur.pack(side="left", fill="both", expand=True, padx=1, pady=1)

scrollbar_dapur = ttk.Scrollbar(frame_tree_dapur, orient="vertical", command=tree_dapur.yview)
tree_dapur.configure(yscrollcommand=scrollbar_dapur.set)
scrollbar_dapur.pack(side="right", fill="y")

frame_aksi_dapur = tk.Frame(tab_dapur, bg=WARNA_BG)
frame_aksi_dapur.pack(fill="x", padx=20, pady=15)

btn_refresh_dapur = buat_tombol(frame_aksi_dapur, "⟳ Refresh", update_tampilan_dapur,
                                 WARNA_NETRAL, WARNA_NETRAL_HOVER, fg=WARNA_TEKS)
btn_refresh_dapur.pack(side="left", padx=(0, 10))

btn_selesai_dapur = buat_tombol(frame_aksi_dapur, "✓ Tandai Pesanan Selesai", selesaikan_pesanan_dapur,
                                 WARNA_AKSEN, WARNA_AKSEN_HOVER)
btn_selesai_dapur.pack(side="left")

# Ambil data antrean pesanan untuk pertama kali
update_tampilan_dapur()

# ======================================================
# 3. FRAME MENU GUDANG
# ======================================================
tab_gudang = tk.Frame(notebook, bg=WARNA_BG)
notebook.add(tab_gudang, text="  📦  Gudang  ")

var_kategori = tk.StringVar(value="Makanan Ringan")

frame_header_gudang = tk.Frame(tab_gudang, bg=WARNA_BG)
frame_header_gudang.pack(fill="x", padx=20, pady=(18, 6))

buat_judul_aksen(frame_header_gudang, "Data Stok Produk", bg=WARNA_BG,
                  warna_aksen=WARNA_PRIMER, fill=None, side="left")
label_status_gudang = tk.Label(frame_header_gudang, text="", font=FONT_NORMAL, bg=WARNA_BG, fg=WARNA_TEKS_MUTED)
label_status_gudang.pack(side="right")

# Frame Radiobutton di dalam Gudang
frame_radio = tk.LabelFrame(tab_gudang, text=" Pilih Kategori Menu ", font=FONT_SUBJUDUL,
                             bg=WARNA_PANEL, fg=WARNA_TEKS, padx=12, pady=10,
                             relief="flat", highlightbackground=WARNA_BORDER, highlightthickness=1)
frame_radio.pack(fill="x", padx=20, pady=10)

for kat in kategori_opsi:
    rb = tk.Radiobutton(
        frame_radio, 
        text=kat, 
        variable=var_kategori, 
        value=kat, 
        command=update_tampilan_tabel
    )
    gaya_radiobutton(rb)
    rb.pack(side="left", padx=10)

# Frame Tabel di dalam Gudang
frame_tabel = tk.Frame(tab_gudang, bg=WARNA_PANEL, highlightbackground=WARNA_BORDER, highlightthickness=1)
frame_tabel.pack(fill="both", expand=True, padx=20, pady=(5, 20))

kolom = ("nama", "harga", "stok", "deskripsi")
tree = ttk.Treeview(frame_tabel, columns=kolom, show="headings")

tree.heading("nama", text="Nama Menu")
tree.heading("harga", text="Harga")
tree.heading("stok", text="Stok")
tree.heading("deskripsi", text="Deskripsi")

tree.column("nama", width=160)
tree.column("harga", width=110, anchor="center")
tree.column("stok", width=70, anchor="center")
tree.column("deskripsi", width=380)

tree.tag_configure("genap", background=WARNA_ROW_GENAP)
tree.tag_configure("ganjil", background=WARNA_ROW_GANJIL)
tree.tag_configure("stok_habis", foreground=WARNA_BAHAYA)
tree.tag_configure("stok_menipis", foreground=WARNA_AKSEN)

tree.pack(side="left", fill="both", expand=True, padx=1, pady=1)

scrollbar = ttk.Scrollbar(frame_tabel, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")

# Ambil data gudang untuk pertama kali
update_tampilan_tabel()
ambil_nomor_order_terakhir()

root.mainloop()