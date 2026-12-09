import streamlit as st
import pandas as pd
import numpy as np
import os
from datetime import datetime

from modules.products import load_products
from modules.calculations import (
    calculate_subtotal,
    calculate_total,
    calculate_discount,
    calculate_final_total
)
from modules.statistics import analyze_transactions
from modules.charts import (
    create_sales_chart,
    create_product_chart
)

# ==========================================
# KONFIGURASI
# ==========================================

st.set_page_config(
    page_title="MiniStore",
    page_icon="🛍️",
    layout="wide"
)

PRODUCT_FILE = "data/products.csv"
ORDER_FILE = "data/orders.csv"
DETAIL_FILE = "data/order_details.csv"

ORDER_COLUMNS = [
    "id_pesanan", "tanggal", "nama_pelanggan",
    "total_belanja", "diskon",
    "total_pembayaran", "status"
]

DETAIL_COLUMNS = [
    "id_pesanan", "id_produk", "nama_produk",
    "harga", "jumlah", "subtotal"
]

# ==========================================
# MENYIAPKAN DATA & HELPER
# ==========================================

def prepare_data():
    os.makedirs("data", exist_ok=True)

    if not os.path.exists(ORDER_FILE):
        pd.DataFrame(columns=ORDER_COLUMNS).to_csv(
            ORDER_FILE, index=False
        )

    if not os.path.exists(DETAIL_FILE):
        pd.DataFrame(columns=DETAIL_COLUMNS).to_csv(
            DETAIL_FILE, index=False
        )


def read_csv_safe(file_path, columns):
    try:
        return pd.read_csv(file_path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=columns)


def get_sold_items_count(orders_df, details_df):
    if details_df.empty or "jumlah" not in details_df.columns:
        return 0

    active_details = details_df.copy()

    if not orders_df.empty and "status" in orders_df.columns:
        valid_orders = orders_df[orders_df["status"] != "Dibatalkan"]
        if "id_pesanan" in active_details.columns and "id_pesanan" in valid_orders.columns:
            active_details = active_details[
                active_details["id_pesanan"].isin(valid_orders["id_pesanan"])
            ]

    return int(
        pd.to_numeric(active_details["jumlah"], errors="coerce")
        .fillna(0)
        .sum()
    )


def build_cart_summary(cart_dict, products_df):
    rows = []
    subtotals = []

    for product_id, quantity in cart_dict.items():
        matched = products_df[products_df["id"] == product_id]
        if matched.empty:
            continue

        item = matched.iloc[0]
        harga = float(item["harga"])
        qty = int(quantity)
        subtotal = calculate_subtotal(harga, qty)

        subtotals.append(subtotal)
        rows.append({
            "id_produk": int(product_id),
            "nama_produk": item["nama"],
            "harga": harga,
            "jumlah": qty,
            "subtotal": subtotal
        })

    total = calculate_total(subtotals)
    discount = calculate_discount(total)
    final_total = calculate_final_total(total)

    return rows, total, discount, final_total


prepare_data()

# ==========================================
# GAMBAR PRODUK
# ==========================================

image_names = {
    "Buku Tulis": "buku_tulis.jpg",
    "Pulpen": "pulpen.jpg",
    "Stabilo": "stabilo.jpg",
    "Tempat Pensil": "tempat_pensil.jpg",
    "Kalkulator": "kalkulator.jpg",
    "Map Dokumen": "map_dokumen.jpg",
    "Penggaris": "penggaris.jpg",
    "Spidol": "spidol.jpg",
    "Sticky Notes": "sticky_notes.jpg",
    "Flashdisk 32GB": "flashdisk.jpg"
}

# ==========================================
# SESSION STATE
# ==========================================

if "cart" not in st.session_state:
    st.session_state.cart = {}

if "last_order" not in st.session_state:
    st.session_state.last_order = None

if "show_order_celebration" not in st.session_state:
    st.session_state.show_order_celebration = False

if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False


def add_to_cart(product_id, stock):
    current = st.session_state.cart.get(product_id, 0)

    if current < stock:
        st.session_state.cart[product_id] = current + 1
        st.toast("Produk berhasil ditambahkan ke keranjang!")
    else:
        st.toast("Stok produk tidak mencukupi!")


# ==========================================
# JUDUL DAN NAVIGASI
# ==========================================

st.title("🛍️ MiniStore")
st.subheader("Sistem Pemesanan Perlengkapan Mahasiswa")

with st.sidebar:
    st.subheader("🔐 Login Admin")

    if not st.session_state.admin_logged_in:
        with st.form("login_admin"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")

            login = st.form_submit_button("Login")

            if login:
                if username == "admin" and password == "ministore123":
                    st.session_state.admin_logged_in = True
                    st.success("Login berhasil!")
                    st.rerun()
                else:
                    st.error("Username atau password salah.")
    else:
        st.success("Admin sudah login.")

        if st.button("Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

menu_options = ["Beranda", "Katalog Produk", "Keranjang"]

if st.session_state.admin_logged_in:
    menu_options.append("Admin")

menu = st.sidebar.selectbox("Pilih Menu", menu_options)

products = load_products()
orders = read_csv_safe(ORDER_FILE, ORDER_COLUMNS)
details = read_csv_safe(DETAIL_FILE, DETAIL_COLUMNS)

# ==========================================
# BERANDA (HANYA JUMLAH PRODUK TERJUAL)
# ==========================================

if menu == "Beranda":

    st.title("Selamat Datang di MiniStore!")

    st.write(
        "Temukan berbagai perlengkapan mahasiswa "
        "dengan harga terjangkau."
    )

    sold_items_count = get_sold_items_count(orders, details)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Jumlah Produk", len(products))

    with col2:
        st.metric("Jumlah Pesanan", len(orders))

    with col3:
        st.metric("Produk Terjual", f"{sold_items_count} item")

    st.info(
        "Kunjungi Katalog Produk untuk mulai berbelanja!"
    )

# ==========================================
# KATALOG PRODUK + RESUME BELANJA
# ==========================================

elif menu == "Katalog Produk":

    st.header("🛒 Katalog Produk")

    # Bersihkan item keranjang jika produk sudah tidak ada
    if not products.empty and st.session_state.cart:
        valid_ids = set(products["id"].astype(int).tolist())
        st.session_state.cart = {
            pid: qty for pid, qty in st.session_state.cart.items()
            if pid in valid_ids
        }

    # Resume belanja sementara di halaman katalog
    cart_rows, cart_total, cart_discount, cart_final = build_cart_summary(
        st.session_state.cart, products
    )

    with st.expander(
        f"🧾 Resume Belanja Sementara ({sum(r['jumlah'] for r in cart_rows)} item)",
        expanded=bool(cart_rows)
    ):
        if not cart_rows:
            st.caption(
                "Belum ada produk di keranjang. Klik **Tambah ke Keranjang** "
                "pada produk di bawah untuk melihat ringkasan belanja."
            )
        else:
            resume_df = pd.DataFrame([
                {
                    "Produk": r["nama_produk"],
                    "Harga Satuan": f"Rp{r['harga']:,.0f}",
                    "Jumlah": r["jumlah"],
                    "Subtotal": f"Rp{r['subtotal']:,.0f}"
                }
                for r in cart_rows
            ])
            st.dataframe(resume_df, use_container_width=True, hide_index=True)

            r_col1, r_col2, r_col3 = st.columns(3)
            r_col1.metric("Total Belanja", f"Rp{cart_total:,.0f}")
            r_col2.metric("Potongan / Voucher", f"Rp{cart_discount:,.0f}")
            r_col3.metric("Estimasi Bayar", f"Rp{cart_final:,.0f}")

    st.divider()

    filter_col1, filter_col2 = st.columns([3, 1])

    with filter_col1:
        search = st.text_input("🔍 Cari nama produk")

    with filter_col2:
        num_cols = st.selectbox(
            "Jumlah Kolom Katalog",
            options=[2, 3, 4],
            index=1,
            format_func=lambda x: f"{x} Kolom"
        )

    filtered_products = products.copy()

    if search and not filtered_products.empty:
        filtered_products = filtered_products[
            filtered_products["nama"].str.contains(
                search, case=False, na=False
            )
        ]

    if filtered_products.empty:
        st.warning("Produk tidak ditemukan.")

    else:
        for i in range(0, len(filtered_products), num_cols):

            cols = st.columns(num_cols)

            for j, col in enumerate(cols):

                index = i + j

                if index < len(filtered_products):

                    product = filtered_products.iloc[index]

                    with col:

                        image_file = image_names.get(
                            product["nama"]
                        )

                        image_path = (
                            f"assets/{image_file}"
                            if image_file else None
                        )

                        if image_path and os.path.exists(image_path):
                            st.image(
                                image_path,
                                use_container_width=True
                            )
                        else:
                            st.caption("Gambar belum tersedia.")

                        st.markdown(f"**{product['nama']}**")
                        st.caption(f"Harga: Rp{product['harga']:,.0f}")
                        st.caption(f"Stok: {product['stok']}")

                        in_cart = st.session_state.cart.get(
                            int(product["id"]), 0
                        )
                        if in_cart > 0:
                            st.caption(f"Di keranjang: {in_cart} item")

                        st.button(
                            "Tambah ke Keranjang",
                            key=f"produk_{product['id']}",
                            disabled=int(product["stok"]) <= 0,
                            on_click=add_to_cart,
                            args=(
                                int(product["id"]),
                                int(product["stok"])
                            ),
                            use_container_width=True
                        )

                        st.divider()

# ==========================================
# KERANJANG BELANJA RINCI + KONFIRMASI CO
# ==========================================

elif menu == "Keranjang":

    st.header("🛍️ Keranjang Belanja")

    # Efek & notifikasi sukses pesanan
    if st.session_state.show_order_celebration:
        st.balloons()
        st.toast("🎉 Selamat, pesanan Anda berhasil!", icon="✅")
        st.session_state.show_order_celebration = False

    if st.session_state.last_order is not None:
        last_ord = st.session_state.last_order
        st.success(
            f"🎉 **Selamat, pesanan Anda berhasil!** "
            f"Terima kasih **{last_ord['nama_pelanggan']}**, "
            f"pesanan dengan ID **`{last_ord['id_pesanan']}`** telah diproses."
        )

        with st.expander("🧾 Bukti & Rincian Pesanan Terakhir", expanded=True):
            st.write(f"**Tanggal Pesanan:** {last_ord['tanggal']}")
            st.write(f"**Nama Pembeli:** {last_ord['nama_pelanggan']}")
            st.write(f"**Status:** {last_ord['status']}")
            st.dataframe(
                pd.DataFrame(last_ord["items"]),
                use_container_width=True,
                hide_index=True
            )
            st.write(f"**Total Belanja:** Rp{last_ord['total_belanja']:,.0f}")
            st.write(f"**Potongan / Voucher:** Rp{last_ord['diskon']:,.0f}")
            st.write(f"**Total Pembayaran:** Rp{last_ord['total_pembayaran']:,.0f}")

        if st.button("Tutup Notifikasi Pesanan"):
            st.session_state.last_order = None
            st.rerun()

        st.divider()

    cart = st.session_state.cart

    if not cart:

        st.info("Keranjang belanja masih kosong.")

    else:

        st.subheader("Atur Jumlah Item di Keranjang")

        for product_id in list(cart.keys()):

            product = products[
                products["id"] == product_id
            ]

            if product.empty:
                del st.session_state.cart[product_id]
                continue

            product = product.iloc[0]
            max_stok = max(1, int(product["stok"]))
            current_qty = min(int(cart[product_id]), max_stok)

            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])

            with col1:
                st.write(f"**{product['nama']}**")
                st.caption(f"Sisa stok: {int(product['stok'])}")

            with col2:
                st.write("Harga Satuan")
                st.write(f"**Rp{product['harga']:,.0f}**")

            with col3:
                quantity = st.number_input(
                    "Jumlah",
                    min_value=1,
                    max_value=max_stok,
                    value=current_qty,
                    key=f"jumlah_{product_id}"
                )
                st.session_state.cart[product_id] = quantity

            with col4:
                st.write("")
                if st.button(
                    "Hapus",
                    key=f"hapus_{product_id}"
                ):
                    del st.session_state.cart[product_id]
                    st.rerun()

        # Hitung ulang rincian setelah jumlah diperbarui
        cart_rows, total, discount, final_total = build_cart_summary(
            st.session_state.cart, products
        )

        st.divider()
        st.subheader("Rincian Item & Pembayaran")

        if cart_rows:
            detail_table = pd.DataFrame([
                {
                    "Nama Produk": r["nama_produk"],
                    "Harga Satuan": f"Rp{r['harga']:,.0f}",
                    "Jumlah": r["jumlah"],
                    "Subtotal": f"Rp{r['subtotal']:,.0f}"
                }
                for r in cart_rows
            ])
            st.dataframe(detail_table, use_container_width=True, hide_index=True)

        rate = discount / total if total > 0 else 0

        sum_col1, sum_col2, sum_col3, sum_col4 = st.columns(4)
        sum_col1.metric("Total Item", sum(r["jumlah"] for r in cart_rows))
        sum_col2.metric("Total Belanja", f"Rp{total:,.0f}")
        sum_col3.metric(
            f"Voucher ({rate * 100:.0f}%)",
            f"-Rp{discount:,.0f}"
        )
        sum_col4.metric("Total Pembayaran", f"Rp{final_total:,.0f}")

        st.success(
            f"Total yang harus dibayarkan: **Rp{final_total:,.0f}**"
        )

        # CHECKOUT + KONFIRMASI KEYAKINAN
        st.divider()
        st.subheader("Konfirmasi & Checkout")

        with st.form("checkout_form"):

            customer = st.text_input("Nama Pembeli")
            yakin_beli = st.checkbox(
                "Saya sudah memeriksa rincian produk, jumlah, dan total harga, "
                "serta sudah yakin untuk membeli produk-produk ini."
            )

            checkout = st.form_submit_button(
                "Buat Pesanan"
            )

            if checkout:

                if not customer.strip():
                    st.error("Nama pembeli harus diisi terlebih dahulu.")

                elif not yakin_beli:
                    st.warning(
                        "Silakan centang kotak konfirmasi terlebih dahulu "
                        "untuk menyatakan bahwa Anda sudah yakin membeli produk ini."
                    )

                else:

                    current_products = load_products()
                    valid = True

                    for product_id, quantity in st.session_state.cart.items():

                        item = current_products[
                            current_products["id"] == product_id
                        ]

                        if (
                            item.empty
                            or int(item.iloc[0]["stok"]) < quantity
                        ):
                            valid = False
                            break

                    if not valid:
                        st.error(
                            "Stok tidak mencukupi. "
                            "Silakan periksa kembali jumlah item di keranjang."
                        )

                    else:

                        order_id = datetime.now().strftime(
                            "ORD%Y%m%d%H%M%S%f"
                        )

                        date = datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        )

                        new_order = {
                            "id_pesanan": order_id,
                            "tanggal": date,
                            "nama_pelanggan": customer.strip(),
                            "total_belanja": total,
                            "diskon": discount,
                            "total_pembayaran": final_total,
                            "status": "Diproses"
                        }

                        orders = read_csv_safe(
                            ORDER_FILE, ORDER_COLUMNS
                        )

                        orders = pd.concat(
                            [orders, pd.DataFrame([new_order])],
                            ignore_index=True
                        )

                        orders.to_csv(
                            ORDER_FILE, index=False
                        )

                        new_details = []

                        for product_id, quantity in st.session_state.cart.items():

                            item = current_products[
                                current_products["id"] == product_id
                            ].iloc[0]

                            subtotal = (
                                item["harga"] * quantity
                            )

                            new_details.append({
                                "id_pesanan": order_id,
                                "id_produk": product_id,
                                "nama_produk": item["nama"],
                                "harga": item["harga"],
                                "jumlah": quantity,
                                "subtotal": subtotal
                            })

                            current_products.loc[
                                current_products["id"] == product_id,
                                "stok"
                            ] -= quantity

                        current_products.to_csv(
                            PRODUCT_FILE, index=False
                        )

                        details = read_csv_safe(
                            DETAIL_FILE, DETAIL_COLUMNS
                        )

                        details = pd.concat(
                            [details, pd.DataFrame(new_details)],
                            ignore_index=True
                        )

                        details.to_csv(
                            DETAIL_FILE, index=False
                        )

                        st.session_state.last_order = {
                            "id_pesanan": order_id,
                            "tanggal": date,
                            "nama_pelanggan": customer.strip(),
                            "status": "Diproses",
                            "total_belanja": total,
                            "diskon": discount,
                            "total_pembayaran": final_total,
                            "items": [
                                {
                                    "Produk": d["nama_produk"],
                                    "Harga Satuan": f"Rp{d['harga']:,.0f}",
                                    "Jumlah": d["jumlah"],
                                    "Subtotal": f"Rp{d['subtotal']:,.0f}"
                                }
                                for d in new_details
                            ]
                        }
                        st.session_state.show_order_celebration = True
                        st.session_state.cart = {}

                        st.rerun()

# ==========================================
# DASHBOARD ADMIN (TOTAL PENJUALAN HANYA DI SINI)
# ==========================================

elif menu == "Admin":

    st.header("📊 Dashboard Admin")

    products = load_products()
    orders = read_csv_safe(ORDER_FILE, ORDER_COLUMNS)
    details = read_csv_safe(DETAIL_FILE, DETAIL_COLUMNS)

    active_orders = (
        orders[orders["status"] != "Dibatalkan"]
        if not orders.empty and "status" in orders.columns
        else orders
    )

    total_sales = (
        active_orders["total_pembayaran"].sum()
        if not active_orders.empty else 0
    )

    sold_items_count = get_sold_items_count(orders, details)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Jumlah Produk", len(products))
    col2.metric("Jumlah Pesanan", len(orders))
    col3.metric("Produk Terjual", f"{sold_items_count} item")
    col4.metric("Total Penjualan", f"Rp{total_sales:,.0f}")

    st.divider()

    # MENGELOLA PRODUK

    st.subheader("📦 Kelola Produk")

    with st.expander("Tambah Produk Baru"):

        with st.form("add_product_form"):

            nama = st.text_input("Nama Produk")
            harga = st.number_input(
                "Harga", min_value=0, step=1000
            )
            stok = st.number_input(
                "Stok", min_value=0, step=1
            )
            kategori = st.selectbox(
                "Kategori",
                [
                    "Alat Tulis",
                    "Aksesoris",
                    "Elektronik",
                    "Perlengkapan"
                ]
            )

            submit = st.form_submit_button(
                "Simpan Produk"
            )

            if submit:

                if not nama.strip():
                    st.error("Nama produk harus diisi.")

                elif nama in products["nama"].values:
                    st.error("Nama produk sudah tersedia.")

                else:

                    new_id = (
                        int(products["id"].max()) + 1
                        if not products.empty else 1
                    )

                    new_product = pd.DataFrame([{
                        "id": new_id,
                        "nama": nama,
                        "harga": harga,
                        "stok": stok,
                        "kategori": kategori
                    }])

                    products = pd.concat(
                        [products, new_product],
                        ignore_index=True
                    )

                    products.to_csv(
                        PRODUCT_FILE, index=False
                    )

                    st.success("Produk berhasil ditambahkan!")
                    st.rerun()

    with st.expander("Edit Harga dan Stok Produk"):

        if not products.empty:

            selected = st.selectbox(
                "Pilih Produk",
                products["nama"].tolist()
            )

            item = products[
                products["nama"] == selected
            ].iloc[0]

            with st.form("edit_product_form"):

                new_price = st.number_input(
                    "Harga Baru",
                    min_value=0,
                    value=int(item["harga"]),
                    step=1000
                )

                new_stock = st.number_input(
                    "Stok Baru",
                    min_value=0,
                    value=int(item["stok"]),
                    step=1
                )

                update = st.form_submit_button(
                    "Perbarui Produk"
                )

                if update:

                    products.loc[
                        products["nama"] == selected,
                        "harga"
                    ] = new_price

                    products.loc[
                        products["nama"] == selected,
                        "stok"
                    ] = new_stock

                    products.to_csv(
                        PRODUCT_FILE, index=False
                    )

                    st.success("Produk berhasil diperbarui!")
                    st.rerun()

    with st.expander("Hapus Produk"):

        if not products.empty:

            selected_delete = st.selectbox(
                "Pilih produk yang ingin dihapus",
                products["nama"].tolist(),
                key="delete_product"
            )

            if st.button("Hapus Produk Ini"):

                products = products[
                    products["nama"] != selected_delete
                ]

                products.to_csv(
                    PRODUCT_FILE, index=False
                )

                st.success("Produk berhasil dihapus!")
                st.rerun()

    st.subheader("Daftar Produk")
    st.dataframe(products, use_container_width=True)

    st.divider()

    # DAFTAR PESANAN

    st.subheader("📋 Daftar Pesanan")

    if orders.empty:

        st.info("Belum ada pesanan.")

    else:

        st.dataframe(
            orders,
            use_container_width=True
        )

        selected_order = st.selectbox(
            "Pilih Nomor Pesanan",
            orders["id_pesanan"].tolist()
        )

        selected_status = st.selectbox(
            "Ubah Status Pesanan",
            [
                "Diproses",
                "Dikirim",
                "Selesai",
                "Dibatalkan"
            ]
        )

        if st.button("Simpan Status"):

            orders.loc[
                orders["id_pesanan"] == selected_order,
                "status"
            ] = selected_status

            orders.to_csv(
                ORDER_FILE, index=False
            )

            st.success("Status pesanan diperbarui!")
            st.rerun()

    st.divider()

    # GRAFIK DAN STATISTIK

    st.subheader("📈 Laporan Penjualan")

    if not active_orders.empty:

        sales_data = active_orders.copy()
        sales_data["tanggal"] = pd.to_datetime(
            sales_data["tanggal"]
        )

        daily_sales = (
            sales_data.groupby(
                sales_data["tanggal"].dt.date
            )["total_pembayaran"]
            .sum()
            .reset_index()
        )

        chart = create_sales_chart(
            daily_sales["tanggal"].astype(str).tolist(),
            daily_sales["total_pembayaran"].tolist()
        )

        st.pyplot(chart)

        if not details.empty:

            valid_details = details[
                details["id_pesanan"].isin(active_orders["id_pesanan"])
            ] if "id_pesanan" in details.columns else details

            if not valid_details.empty:
                best_products = (
                    valid_details.groupby("nama_produk")["jumlah"]
                    .sum()
                    .sort_values(ascending=False)
                )

                product_chart = create_product_chart(
                    best_products.index.tolist(),
                    best_products.values.tolist()
                )

                st.pyplot(product_chart)

        st.subheader("Analisis Statistik Transaksi")

        amounts = sales_data[
            "total_pembayaran"
        ].astype(float).tolist()

        analysis = analyze_transactions(amounts)

        if analysis:

            col1, col2 = st.columns(2)

            col1.metric(
                "Rata-rata Transaksi",
                f"Rp{analysis['rata_rata']:,.0f}"
            )

            col2.metric(
                "Jumlah Transaksi",
                analysis["jumlah_transaksi"]
            )

            st.write(
                "Transaksi Terendah: "
                f"Rp{analysis['transaksi_terendah']:,.0f}"
            )

            st.write(
                "Transaksi Tertinggi: "
                f"Rp{analysis['transaksi_tertinggi']:,.0f}"
            )

    else:

        st.info(
            "Grafik dan analisis akan muncul "
            "setelah ada transaksi."
        )