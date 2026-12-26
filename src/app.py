import src.core.env as env
import src.core.supabase as supabase

import os
import random

from zoneinfo import ZoneInfo  # membuat aplikasi berjalan di zona waktu tertentu.

from telegram import Update, InputFile
from telegram.error import BadRequest
from telegram.ext import (
    ContextTypes,
    Application,
    CommandHandler,  # berguna untuk menangani command yang akan digunakan di telegram seperti '/start' atau '/report'
    MessageHandler,  # berguna untuk menangani pesan yang dikirimkan, mau itu dalam bentuk teks ataupun voice note
    Defaults,
    filters,
)

from telegram.constants import (
    ParseMode,
)  # membuat format teks yang ditampilkan di telegram (MarkdownV2)

from loguru import logger
from datetime import time, date, timedelta  #

from src.agents.lead import LeadAgent
from src.repository.chat_repository import ChatRepository
from src.core.format import to_telegram_markdown
from src.core.artifacts import Artifact

timezone = ZoneInfo("Asia/Jakarta")  # WIB

chat_repository = ChatRepository()
# TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
# karena terdapat perubahan di Class LeadAgent() -> kali ini membutuhkan parameter user_id,
# maka posisi inisialisasi lead_agent di pindahkan ke setiap function yang membutuhkan atau
# memanggil variabel lead_agent:
# lead_agent = LeadAgent()

supabase_client = supabase.get_supabase_client()

bot_config = Defaults(parse_mode=ParseMode.MARKDOWN_V2, tzinfo=timezone)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    username = update.message.from_user.username
    chat_id = update.effective_chat.id
    # tiga variabel diatas berguna untuk menyimpan data chat dan data pengguna

    # save user:
    chat_repository.save_user(user_id=user_id, username=username, chat_id=chat_id)

    safe_text = to_telegram_markdown(
        f"Halo! Selamat datang {username} di Mentor Bahasa Inggris Virtual.\n"
        "Aku siap bantu kamu untuk belajar bahasa inggris! \n"
        "Kamu bisa langsung coba ketik pesan seperti ini: \n"
        "- *buatkan soal reading*\n"
        "- *periksa: I goes to school*\n"
        "- *kasih tips belajar*\n"
        "atau ngobrol bebas untuk melatih *speaking atau writing* kamu!\n"
        "- Ketik /start untuk mendaftarkan akun dan mulai belajar\n"
        "- Ketik /report untuk membuat laporan belajar\n"
    )
    # safe_text untuk menyimpan nilai markdown yang sudah diformat menjadi string
    # agar bisa ditampilkan di telegram

    await update.message.reply_text(safe_text)
    # merupakan kembalian akhir dari start_command() yang memanggil fungsi
    # reply_text() untuk memicu aksi pengiriman pesan dari sistem ke telegram
    # agar pesan dapat tampil sebagai bubble chat.


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    intro_text = to_telegram_markdown("Laporan sedang kami buat, mohon tunggu...")
    await update.message.reply_text(intro_text)
    # harus selalu menggunakan to_telegram_markdown() pada setiap pesan yang ingin
    # dikembalikan ke pengguna telegram.

    # data pengguna:
    user_id = update.message.from_user.id
    username = update.message.from_user.username

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
    # posisi inisialisasi LeadAgent terbaru (sebelumnya di luar function):
    lead_agent = LeadAgent(user_id=user_id)

    # laporan akan dibuat per-7 hari kebelakang, maka ambil dulu tanggal hari ini:
    end_date = date.today()
    # setelah itu kurangkan 7 hari ke belakang:
    start_date = end_date - timedelta(days=7)

    # note tentang timedelta:
    # Kegunaan utama:
    # (1) Menggeser tanggal/waktu (relatif): Menambah atau mengurangi hari, minggu,
    # jam, menit, detik, hingga mikrodetik dari objek date atau datetime.
    # (2) Menghitung selisih dua waktu: Hasil dari tanggal_a - tanggal_b otomatis
    # bertipe timedelta, yang bisa Anda baca propertinya seperti .days atau .total_seconds().
    # (3) Parameter yang didukung secara langsung: weeks, days, hours, minutes, seconds, milliseconds, dan microseconds.

    # generate laporan belajarnya:
    # report_file_path = lead_agent.handle_report(
    #     user_id=user_id, username=username, start_date=start_date, end_date=end_date
    # ) # parameter user_id tidak lagi diisikan di app.py, namun langsung di lead.py
    report_file_path = lead_agent.handle_report(
        username=username, start_date=start_date, end_date=end_date
    )

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
    # karena tidak lagi menyimpan di hard-disk, maka section open tidak lagi digunakan, namun
    # update messagenya tetap digunakan:

    # baca lokasi file laporan tersebut agar dapat dikirimkan ke telegram:
    # with open(report_file_path, "rb") as report_pdf:
    # rb artinya 'read-binary' yang bertujuan untuk menampung nilai binary suatu
    # file agar dapat dibaca oleh mesin dan diteruskan ke telegram:
    # await update.message.reply_document(
    # document=report_pdf,
    # caption=to_telegram_markdown(
    # f"Laporan belajar bahasa inggris dari tanggal {start_date.isoformat()} - {end_date.isoformat()}"
    # ),
    # argument caption memungkinkan sistem ini meneruskan sebuah penjelasan teks ke telegram mengenai file
    # atau dokumen yang dikirimkan. function 'isoformat()' berguna untuk merapikan penulisan tanggal saja.
    # )

    # download dulu laporan belajar dari supabase storagenya:
    result_download = supabase_client.storage.from_("artifacts").download(
        report_file_path,
    )

    #
    report_file_pdf = InputFile(result_download, filename="laporan-belajar.pdf")

    await update.message.reply_document(
        document=report_file_pdf,
        caption=to_telegram_markdown(
            f"Laporan belajar bahasa inggris dari tanggal {start_date.isoformat()} - {end_date.isoformat()}"
        ),
        # argument caption memungkinkan sistem ini meneruskan sebuah penjelasan teks ke telegram mengenai file
        # atau dokumen yang dikirimkan. function 'isoformat()' berguna untuk merapikan penulisan tanggal saja.
    )


async def _send_artifact(update: Update, artifact: Artifact):
    artifact_path = artifact.get("path")
    kind = artifact.get("kind")
    caption = artifact.get("caption")

    safe_caption_text = to_telegram_markdown(caption)

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
    # pada service.py sudah terdapat proses upload file audio nya di function listening_exercise(), namun path
    # dari file tersebut tetap tersimpan di artifact untuk dipakai pada proses yang lain termasuk pada proses download ini:
    # (1) download file nya berdasarkan path yang sudah tersimpan:
    result_download = supabase_client.storage.from_("artifacts").download(artifact_path)

    # InputFile dari package telegram di atas
    artifact_file = InputFile(result_download, filename=artifact_path)

    # sebelumnya membaca pada file system: apakah ada file audio tersebut. namun karena file sekarang sudah tersimpan
    # di supabase storage, maka kondisi di bawah ini tidak berlaku lagi.
    # if not os.path.exists(artifact_path):
    #     logger.warning("Artifact tidak ditemukan!")

    # mengirimkan ke telegram:
    # with open(artifact_path, "rb") as artifact_file: # -> tidak digunakan lagi pada penggunaan supabase
    # # pilah jenis file nya (karena bisa saja antara audio atau dokumen):
    # if kind == "audio":
    #     await update.message.reply_audio(audio=artifact_file, caption=safe_caption_text)
    # else:
    #     await update.message.reply_document(document=artifact_file, caption=safe_caption_text)

    # logic pengecekan kind untuk menentukan tindakan pada audio atau document tetap digunakan:
    if kind == "audio":
        await update.message.reply_audio(audio=artifact_file, caption=safe_caption_text)
    else:
        await update.message.reply_document(document=artifact_file, caption=safe_caption_text)

    # setelah file dikirimkan ke telegram, maka langsung dihapus agar penyimpanan tidak penuh:
    # os.remove(path=artifact_path) # -> tidak digunakan lagi pada penggunaan supabase


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    intro_text = to_telegram_markdown("Mentor sedang menyiapkan jawaban...")
    # agar hasil dari AI tidak membuat bubble chat baru, maka untuk bubble chat pembuka
    # ditampung pada variabel di bawah ini:
    reply_text = await update.message.reply_text(intro_text)

    # tampung data user dan pesan yang dikirim dari telegram:
    user_id = update.message.from_user.id
    user_message = update.message.text

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
    # posisi inisialisasi LeadAgent terbaru (sebelumnya di luar function):
    lead_agent = LeadAgent(user_id=user_id)

    # proses pesannya:
    # response = lead_agent.handle_send_message(user_id=user_id, message_text=user_message) # parameter user_id tidak lagi diisikan di app.py, namun langsung di lead.py
    response = lead_agent.handle_send_message(message_text=user_message)

    # sesuaikan format teks hasil response nya:
    safe_text = to_telegram_markdown(response["text"])

    # update bubble chat sebelumnya yang telah ditampung di reply_text:
    await reply_text.edit_text(safe_text)

    # periksa apa bila responsenya mengandung artifact:
    if response["artifacts"]:
        artifact = Artifact(response["artifacts"][0])
        await _send_artifact(update, artifact)


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    intro_text = to_telegram_markdown("Mentor sedang menyiapkan audio...")
    # agar hasil dari AI tidak membuat bubble chat baru, maka untuk bubble chat pembuka
    # ditampung pada variabel di bawah ini:
    reply_text = await update.message.reply_text(intro_text)

    user_id = update.message.from_user.id

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
    # posisi inisialisasi LeadAgent terbaru (sebelumnya di luar function):
    lead_agent = LeadAgent(user_id=user_id)

    # saat pengguna telegram mengirimkan voice note, maka ada sistem upload yang berjalan
    # di telegram. sistem harus mendownload file voice note tersebut:

    # buat dulu folder untuk menampungnya jika belum ada:
    env.TEMP.mkdir(parents=True, exist_ok=True)
    # cara untuk mendapatkan filenya:
    voice_file = await context.bot.get_file(update.message.voice.file_id)
    # agar file ditemukan, maka dicari menggunakan file id milik file voice tersebut.
    # return dari get_file() di atas merupakan sebuah class yang memiliki beberapar function.
    # salah satu functionya berguna untuk mendownload file. berikut tahapannya:
    # [1] buat dulu pathnya:
    voice_file_path = env.TEMP / f"{update.message.voice.file_id}.ogg"
    # [2] gunakan function downloadnya:
    await voice_file.download_to_drive(str(voice_file_path))

    # setelah berhasil memperoleh file tersebut, maka teruskan ke gemini untuk dievaluasi:
    # evaluation_speaking_result = lead_agent.handle_send_voice(
    #     user_id=user_id, voice_file_path=voice_file_path
    # ) # parameter user_id tidak lagi diisikan di app.py, namun langsung di lead.py
    evaluation_speaking_result = lead_agent.handle_send_voice(voice_file_path=voice_file_path)

    # karena kembaliannya merupakan text/str summary (rangkuman), maka harus diformat:
    safe_text = to_telegram_markdown(evaluation_speaking_result)

    # update bubble chat sebelumnya yang telah ditampung di reply_text:
    await reply_text.edit_text(safe_text)

    # hapus file voice note yang sudah di-download tadi:
    os.remove(str(voice_file_path))


async def task_reminder(context: ContextTypes.DEFAULT_TYPE):
    # function ini bertujuan untuk mengirimkan pengingat ke seluruh pengguna
    # yang terdaftar di tabel chat_users.
    users = chat_repository.get_users()

    # pengingat yang dikirimkan bertujuan untuk meluangkan waktu sekitar
    # 5 menit untuk latihan (sesuai dengan latihan yang tersedia):
    skill_types = ["reading", "writing", "listening", "speaking"]

    # kirim semua reminder ke user yang terdaftar:
    for user in users.data:
        user_id = user["user_id"]
        message = f"Hai! Yuk, luangkan 5 menit untuk latihan {random.choice(skill_types)} hari ini."

        # pesan ini perlu disimpan agar tetap dibaca oleh AI. tujuannya agar AI tetap paham
        # konteksnya, misalnya: hari ini ada pengingat untuk latihan reading (hasil dari random.choice)
        # maka pengguna cukup menyetujui atau membalas tanpa secara explisit menyebutkan ingin latihan
        # reading, dan AI langsung membuat latihannya:
        chat_repository.save_message(user_id=user_id, role="model", message_text=message)

        # tampilkan pesan ke telegram, namun lakukan format dulu:
        safe_text = to_telegram_markdown(message)
        await context.bot.send_message(chat_id=user_id, text=safe_text)


def run():
    app = Application.builder().token(env.TELEGRAM_BOT_TOKEN).defaults(bot_config).build()
    # var app di atas menggunakan mekanisme chaining function / fungsi berantai
    # app memicu inisialisasi bot telegram berjalan.

    # register route handler
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("report", report_command))
    # menambahkan/mendaftarkan command yang nantinya digunakan di telegram.

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    # menambahkan message handler namun dengan memastikan bahwa nilai yang dilempar dari
    # telegram merupakan teks dan bukan command yang telah didaftarkan sebelumnya.
    # pengkondisian tersebut terjadi pada bagian "filters.TEXT & ~filters.COMMAND,"
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    # message handler ini cukup menggunakan satu kondisi saja, yaitu pesan bertipe suara.

    # fitur reminder:
    # tentukan mau reminder setiap jam berapa:
    target_time = time(
        hour=8, minute=0, second=0, tzinfo=timezone
    )  # setiap jam 8 pagi sesuai nilai variabel timezone di atas

    # untuk mengaktifkannya diperlukan function job queue:
    app.job_queue.run_daily(callback=task_reminder, time=target_time, name="task_reminder")
    # karena menggunakan 'run_daily()', remindernya akan berjalan setiap hari di jam 8 WIB.

    # tambahkan error_handler menggunakan function error_handler yang sudah dibuat di bawah
    app.add_error_handler(error_handler)

    # untuk menaktifkan keseluruhan dari botnya, maka jalankan perintah app.run_polling()
    # sistematisnya menggunakan polling, namun mungkin pada tahap deployment akan berubah
    # menjadi Webhook.
    print("Mentor Bahasa Inggris Virtual berhasil dijalankan.")
    app.run_polling(allowed_updates=Update.ALL_TYPES, timeout=30)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Error: {context.error}")

    # lakukan pengecekan jika terdapat percakapan yang sedang berlangsung:
    if update.effective_message:
        await update.effective_message.reply_text(
            to_telegram_markdown(f"Terjadi error: {context.error}!\n Silahkan hubungi pengembang!")
        )
