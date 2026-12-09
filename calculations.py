
import numpy as np


def calculate_subtotal(harga, jumlah):
    return harga * jumlah


def calculate_total(subtotals):
    return np.sum(subtotals)


def get_discount_rate(total):
    if total >= 200000:
        return 0.15
    elif total >= 100000:
        return 0.10
    elif total >= 50000:
        return 0.05
    else:
        return 0


def calculate_discount(total):
    return total * get_discount_rate(total)


def calculate_final_total(total):
    return total - calculate_discount(total)
