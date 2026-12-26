import contextvars  # fitur keranjang
from typing import Optional, TypedDict  # mengolah struktur datanya

# NOTE ContextVar:
# ContextVar secara bawaan memiliki dua method utama:
# [1] '.set(value)' untuk menyimpan nilai ke dalam context saat ini.
# [2] '.get(default)' untuk mengambil nilai dari context saat ini. Parameter
# 'default' opsional digunakan jika nilai belum pernah di-set.

# ContextVar bekerja seperti variabel global, TETAPI setiap
# eksekusi (atau setiap "konteks/request") memiliki salinan
# ruangnya masing-masing.

# BAGIAN PENTING ContextVar:
# (1) Ketika User A me-request sesuatu (Konteks A), lalu memanggil
# _artifacts.set([]), ini hanya mengubah keranjang khusus untuk Konteks A.
# (2) Ketika User B me-request di waktu bersamaan (Konteks B), lalu
# sistem memanggil _artifacts.set([]), ini membuat keranjang baru khusus
# untuk Konteks B.
# Saat AI User A selesai memanggil add(...) dan melakukan _artifacts.get(),
# ia hanya akan mengambil data milik Konteks A.


class Artifact(TypedDict):
    path: str
    kind: str  # untuk menyimpan jenis file (audio | document)
    caption: Optional[str]
    # Optional memperbolehkan properti ini bisa diisi maupun tidak.
    # namun jika diisikan, maka tipenya harus string

    # mengenai class Artifact():
    # Artifact mewarisi TypedDict dari library typing, maka ia berfungsi
    # sebagai Cetakan Tipe Data (Type Hinting) untuk Dictionary, bukan
    # sebuah Class Object-Oriented Programming (OOP) yang memiliki
    # fungsi (method) atau __init__.


_artifacts: contextvars.ContextVar[Optional[list[Artifact]]] = contextvars.ContextVar(
    "artifacts", default=None
)

# bedah variabel private '_artifacts':
# Variabel _artifacts adalah sebuah objek ContextVar yang digunakan sebagai keranjang (state).
# Keranjang ini ditujukan untuk menampung List (array) yang berisi dictionary sesuai bentuk TypedDict Artifact.
# Tipe datanya dibungkus dengan Optional, yang berarti sebelum fungsi start() dipanggil,
# variabel ini diizinkan untuk memiliki nilai bawaan (default) None.


def start() -> None:
    """Mulai keranjang artifact baru untuk request saat ini."""
    _artifacts.set([])  # list kosong


def add(path: str, kind: str = "audio", caption: Optional[str] = None) -> None:
    """Catat satu artifact untuk dikirimkan oleh layer pengiriman (CLI/Telegram)"""
    bucket = _artifacts.get()
    if bucket is None:
        return

    bucket.append({"path": path, "kind": kind, "caption": caption})


def collect() -> list[Artifact]:
    """Ambil semua artifact yang terkumpul pada request ini"""
    return (
        _artifacts.get() or []
    )  # jika _artifacts.get() dipanggil dan belum ada isinya, maka kembalikan list kosong
