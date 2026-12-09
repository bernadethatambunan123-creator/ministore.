
from scipy import stats


def analyze_transactions(amounts):
    if len(amounts) == 0:
        return None

    result = stats.describe(amounts, ddof=0)

    return {
        "jumlah_transaksi": result.nobs,
        "rata_rata": result.mean,
        "transaksi_terendah": result.minmax[0],
        "transaksi_tertinggi": result.minmax[1],
        "variasi_transaksi": result.variance
    }
