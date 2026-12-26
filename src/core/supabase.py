import src.core.env as env

from functools import lru_cache

# Client merupakan tipe datanya, dan create_client merupakan functionya
from supabase import Client, create_client


# @lru_cache merupakan dekorator yang secara dinamis mengubah perilaku fungsi
# lain tanpa mengubah kode asli di dalam fungsi target tersebut.
# dekorator ditandai dengan simbol @ di atas fungsi.
# lebih spesifik @lru_cache berguna untuk menyimpan hasil return dari sebuah
# proses sehingga sebuah function tidak perlu dijalankan secara berulang.
# hasil tersebut disimpan di dalam memori (teknik caching).
@lru_cache
def get_supabase_client():
    supabase: Client = create_client(supabase_url=env.SUPABASE_URL, supabase_key=env.SUPABASE_KEY)
    # Client merepresentasikan keseluruhan koneksi dan fitur database.
    # sedangkan fungsi create_client adalah meracik jalur komunikasi
    # dari server aplikasi ke server Supabase.
    return supabase
