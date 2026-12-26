import src.core.env as env
from functools import lru_cache
from google import genai


# @lru_cache merupakan dekorator yang secara dinamis mengubah perilaku fungsi
# lain tanpa mengubah kode asli di dalam fungsi target tersebut.
# dekorator ditandai dengan simbol @ di atas fungsi.
# lebih spesifik @lru_cache berguna untuk menyimpan hasil return dari sebuah
# proses sehingga sebuah function tidak perlu dijalankan secara berulang.
# hasil tersebut disimpan di dalam memori (teknik caching).
@lru_cache
def load_instruction(name: str):
    # kegunaan parameter name adalah untuk menampung nama file markdown
    # yang berada pada direktori src\agents\instruction, yang merupakan
    # file instruksi untuk gemini LLM
    """Baca file instruksi berdasarkan nama file, contoh: load_instruction('agent-lead')"""

    path = env.INSTRUCTIONS_DIR / f"{name}.md"
    # tanda slash '/' bukan tanda bagi, melainkan pembentuk path.
    # ini tidak error karena sudah menggunakan library pathlib
    # di file env.py

    if not path.exists():
        raise FileNotFoundError(
            f"File instruksi tidak ditemukan: {path}. \nCek nama file di {env.INSTRUCTIONS_DIR}"
        )

    return path.read_text(encoding="utf-8")
    # funciton read.text merupakan salah satu function dari pathlib yang membaca seluruh
    # isi file menjadi string. menambangkan encoding="utf-8" agar karaketer non-ascii
    # seperti emoji atau kareakter lainnya terbaca dengan benar di semua sistem operasi
