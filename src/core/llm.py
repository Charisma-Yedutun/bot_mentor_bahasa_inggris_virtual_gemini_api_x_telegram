# file llm.py ini menyiapkan object gemini client siap pakai
# sehingga dapat digunakan di file lain tanpa perlu membuat
# ulang instance/object baru.

import src.core.env as env

from functools import lru_cache

from google import genai
from google.genai import types


# @lru_cache merupakan dekorator yang secara dinamis mengubah perilaku fungsi
# lain tanpa mengubah kode asli di dalam fungsi target tersebut.
# dekorator ditandai dengan simbol @ di atas fungsi.
# lebih spesifik @lru_cache berguna untuk menyimpan hasil return dari sebuah
# proses sehingga sebuah function tidak perlu dijalankan secara berulang.
# hasil tersebut disimpan di dalam memori (teknik caching).
@lru_cache(maxsize=1)
# parameter maxsize berarti cache hanya akan menyimpan satu hasil karena pada
# aplikasi ini memang hanya membutuhkan hanya satu client gemini.
# secara fungsi: Parameter maxsize=1 berfungsi untuk membatasi kapasitas
# penyimpanan cache hanya untuk 1 hasil (1 slot) di dalam memori.
def get_gemini_client():
    gemini_client = genai.Client(
        api_key=env.GEMINI_API_KEY, http_options=types.HttpOptions(api_version="v1beta")
    )

    return gemini_client
