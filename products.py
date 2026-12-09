
import pandas as pd

PRODUCT_FILE = "data/products.csv"


def load_products():
    return pd.read_csv(PRODUCT_FILE)


def add_product(nama, harga, stok, kategori):
    products = load_products()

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

    products.to_csv(PRODUCT_FILE, index=False)
    return products


def delete_product(product_id):
    products = load_products()
    products = products[products["id"] != product_id]
    products.to_csv(PRODUCT_FILE, index=False)
    return products
