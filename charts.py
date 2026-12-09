
import matplotlib.pyplot as plt


def create_sales_chart(dates, sales):
    fig, ax = plt.subplots(figsize=(8, 4))

    ax.plot(dates, sales, marker="o")

    ax.set_title("Grafik Penjualan MiniStore")
    ax.set_xlabel("Tanggal")
    ax.set_ylabel("Total Penjualan (Rp)")

    ax.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()

    return fig


def create_product_chart(products, quantities):
    fig, ax = plt.subplots(figsize=(8, 4))

    ax.bar(products, quantities)

    ax.set_title("Produk Terlaris MiniStore")
    ax.set_xlabel("Nama Produk")
    ax.set_ylabel("Jumlah Terjual")

    plt.xticks(rotation=45)
    plt.tight_layout()

    return fig
