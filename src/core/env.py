import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

SRC_DIR = Path(__file__).resolve().parent.parent
INSTRUCTIONS_DIR = SRC_DIR / "agents" / "instructions"
DOCS_DIR = SRC_DIR / "docs"
OUTPUT_DIR = SRC_DIR / "output"
TEMP = SRC_DIR / "temp"  # digunakan untuk penyimpanan sementara file voice note dari pengguna
# __file__ adalah variabel bawaan Python yang berisi teks (string) alamat dari file
# yang sedang dijalankan (di sini adalah env.py). Saat digabungkan menjadi
# Path(__file__), string lokasi env.py tersebut diubah menjadi objek Path agar
# fitur-fitur pathlib bisa langsung digunakan pada alamat tersebut.

# .resolve() mengubah path menjadi alamat absolut lengkap dari root drive sekaligus
# menghilangkan simbol relatif (.., .) atau symlink, sehingga alamatnya selalu
# konsisten dari direktori mana pun skrip dijalankan.

# .parent berfungsi untuk naik satu tingkat ke folder induk dari posisi
# path saat ini.

# Berdasarkan struktur proyek, hasil Path(__file__).resolve() adalah
# D:\Berkas\Belajar Python\mentor_bahasa_inggris_virtual\src\core\env.py.
# Penggunaan '.parent.parent' (2 kali .parent) hasilnya mengarah ke folder src


def _required_env(name: str) -> str:
    """Ambil env wajib. apa bila gagal, tampilkan pesan error."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"env variabel {name} belum di inisialisasi")
    # RuntimeError() merupakan exception bawaan Python yang berguna untuk menangkap
    # error ketika terdapat error yang tidak mengarah ke dalam kategori spesifik
    # lainnya seperti ValueError, TypeError, KeyError, dan lainnya.

    return value


GEMINI_API_KEY = _required_env("GEMINI_API_KEY")
GEMINI_MODEL = _required_env("GEMINI_MODEL")
GEMINI_MODEL_TTS = _required_env("GEMINI_MODEL_TTS")

SUPABASE_URL = _required_env("SUPABASE_URL")
SUPABASE_KEY = _required_env("SUPABASE_KEY")

TELEGRAM_BOT_TOKEN = _required_env("TELEGRAM_BOT_TOKEN")
TELEGRAM_WEBHOOK_URL = _required_env("TELEGRAM_WEBHOOK_URL")
TELEGRAM_SECRET_TOKEN = _required_env("TELEGRAM_SECRET_TOKEN")
