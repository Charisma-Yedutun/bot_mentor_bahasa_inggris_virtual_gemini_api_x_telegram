import src.core.supabase as supabase

# typing adalah modul bawaan Python yang menyediakan
# perlengkapan untuk menuliskan Type Hinting.
# sedangkan Literal berfungsi untuk membatasi isi
# dari sebuah variabel atau argumen hanya pada
# nilai-nilai spesifik yang telah didaftarkan, bukan
# sekadar tipe datanya saja.
from typing import Literal
from loguru import logger


class ChatRepository:
    # saat proses instansiasi terjadi, terdapat satu fungsi
    # yang akan otomatis tereksekusi yaitu __init__()
    def __init__(self):
        # secara otomatis function ini sudah memiliki argumen self.
        # self akan mereferensikan kelas/diri nya sendiri.
        self.supabase = supabase.get_supabase_client()
        # artinya setiap kali class ChatRepository digunakan, maka
        # akan secara otomatis menginisialisasikan koneksi ke supabase.
        # ---
        # fungsi dari variabel 'self.supabase' adalah agar class
        # ChatRepository dapat terhubung ke database supabase.

    def save_message(self, user_id: int, role: Literal["user", "model"], message_text: str):
        # karena variabel self.supabase sudah di-inisialisasi pada function, maka
        # pada function lain sudah dapat terhubung ke database menggunakan
        # variabel tersebut.
        # NOTE: 'self' merupakan instance atau referensi objek itu sendiri,
        # sedangkan 'self.supabase' merupakan variabel yang sudah diinisialisasi
        # secara otomatis pada function/constructor __init__ sebelumnya.
        self.supabase.table("chat_histories").insert(
            {
                "user_id": user_id,
                "role": role,
                "message_text": message_text,
            }
        ).execute()

    def load_history_by_user_id(self, user_id: int):
        result = (
            self.supabase.table("chat_histories")
            .select("role", "message_text")  # ambil kolom role dan message_text
            .eq("user_id", user_id)  # kondisi kolom user_id = nilai argumen user_id
            .order("created_at", desc=False)
            # urutkan secara ascending (dari lama ke baru), berdasarkan tanggal di buat
            .execute()
        )

        return result

    def save_user(self, user_id: int, chat_id: int, username: str):
        # tujuan fungsi ini adalah untuk menambahkan user baru ke dalam tabel chat_users
        exist_user = (
            self.supabase.table("chat_users").select("user_id").eq("user_id", user_id).execute()
        )
        # tujuan dari exist_user adalah untuk mencari data user_id yang masuk sebagai argumen
        # di dalam database.

        if len(exist_user.data) > 0:
            # jika ada, maka terdeteksi bahwa id (bukan akun user) sudah ada!
            logger.debug(f"user {user_id} sudah terdaftar")
            return  # hentikan proses di sini

        result = (
            self.supabase.table("chat_users")
            .insert({"user_id": user_id, "username": username, "chat_id": chat_id})
            .execute()
        )

        return result

    def save_artifact(self, user_id: int, artifact_path):
        # fungsi ini berperan khusus untuk fitur listening karena memiliki file audio yang perlu
        # di simpan.
        self.supabase.table("chat_histories").insert(
            {
                "user_id": user_id,
                "role": "model",
                "message_text": "[audio]",
                "artifact": str(artifact_path),
            }
        ).execute()

    def get_last_artifact_by_user_id(self, user_id: int):
        result = (
            self.supabase.table("chat_histories")
            .select("artifact")
            .eq("user_id", user_id)
            .not_.is_("artifact", "null")  # artifact tidak kosong (null)
            .order("created_at", desc=True)  # urutkan menurut data yang paling baru
            .limit(1)  # hanya mengambil 1 data yang paling baru saja
            .execute()
        )

        return result

    def get_users(self):
        return self.supabase.table("chat_users").select("user_id").execute()
