# isi dari main.py ini hampir mirip dengan app.py
# oleh karena itu untuk catatan lebih lengkapnya
# dapat bolak-balik ke app.py

import src.core.env as env
import src.core.supabase as supabase
import src.app as app_telegram_bot

from loguru import logger
from fastapi import FastAPI, Request, Response, status

from contextlib import asynccontextmanager
from src.repository.chat_repository import ChatRepository

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, Defaults

from telegram.constants import ParseMode
from zoneinfo import ZoneInfo

from datetime import time

timezone = ZoneInfo("Asia/Jakarta")  # WIB

# menyimpan konfigurasi default:
bot_config = Defaults(parse_mode=ParseMode.MARKDOWN_V2, tzinfo=timezone)

# variabel untuk menyimpan instance Python Telegram BOT:
app_bot = Application.builder().token(env.TELEGRAM_BOT_TOKEN).defaults(bot_config).build()
# kegunaannya: agar layer API yang dibuat dengan FastAPI bisa berkomunikasi
# dengan telegram BOT

# registrasi semua handler pada app.py:
app_bot.add_handler(CommandHandler("start", app_telegram_bot.start_command))
# add_handler merupakan function bawaan Application, sedangkan untuk
# logic functionnya menggunakan function handle_text() dari app.py.
# begitu seterusnya pada handler lain:
app_bot.add_handler(CommandHandler("report", app_telegram_bot.report_command))

app_bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, app_telegram_bot.handle_text))
# menambahkan message handler namun dengan memastikan bahwa nilai yang dilempar dari
# telegram merupakan teks dan bukan command yang telah didaftarkan sebelumnya.
# pengkondisian tersebut terjadi pada bagian "filters.TEXT & ~filters.COMMAND,"
app_bot.add_handler(MessageHandler(filters.VOICE, app_telegram_bot.handle_voice))
# message handler ini cukup menggunakan satu kondisi saja, yaitu pesan bertipe suara.

# reminder
target_time = time(hour=8, minute=0, second=0, tzinfo=timezone)  # 8 WIB

# buat job queue untuk reminder nya:
app_bot.job_queue.run_daily(
    callback=app_telegram_bot.task_reminder, time=target_time, name="task_reminder"
)

# error handler
app_bot.add_error_handler(app_telegram_bot.error_handler)

# buat instance chat_repository dan supabase:
chat_repository = ChatRepository()
supabase_client = supabase.get_supabase_client()


# PENTING -> membuat lifespan menggunakan dekorator dari library contextlib.
# dengan lifespan, FastAPI mengizinkan developer untuk menuliskan logic
# saat service API nya dalam kodisi mati/shutdown ataupun nyala/startup.


@asynccontextmanager  # menggunakan dekorator asynccontextmanager
async def lifespan(app: FastAPI):
    # FASE 1: Server Menyala/Startup
    await app_bot.initialize()  # mengeinisialisasi python telegram service nya
    await app_bot.start()  # mulai mesin nya
    await app_bot.bot.set_webhook(
        url=env.TELEGRAM_WEBHOOK_URL,
        secret_token=env.TELEGRAM_SECRET_TOKEN,
        connect_timeout=30,  # best-practice -> error handling bawaan jika tidak ada response dalam 30 detik
    )  # setup webhooknya: telegram service harus tau webhooknya ke mana

    yield  # diantara kedua fase terdapat sintaks/keyword 'yield'

    # FASE 2: Server Mati/Shutdown
    # tahapan telegram service untuk mati:
    # 1. putuskan webhooknya
    # 2. hentikan mesinnya
    # 3. matikan service nya
    # await app_bot.bot.delete_webhook()
    await app_bot.stop()
    await app_bot.shutdown()


# gunakan function lifespan diatas pada inisialisasi FastAPI:
app = FastAPI(lifespan=lifespan)

# untuk menjalankan mode development pada FastAPI
# jalankan perintah terminal: uv run fastapi dev

# untuk menguji POST dapat menggunakan perintah:
# curl -X POST localhost:8000/[route] \
# -H "Content-Type: application/json" \
# -d '{"data": "ini contoh data dari telegram"}'


# rooting:
@app.get("/")
async def root():
    # response:
    return {"status": "ini dari root"}  # json


@app.post("/webhook")
async def webhook(request: Request):
    # pengecekan/validasi secret token:
    api_secret_token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    # key header "X-Telegram-Bot-Api-Secret-Token" berasal dari dokumentasi
    # pada https://core.telegram.org/bots/api yang bertuliskan:
    # If you'd like to make sure that the webhook was set by you, you can specify
    # secret data in the parameter secret_token. If specified, the request will
    # contain a header “X-Telegram-Bot-Api-Secret-Token” with the secret token as content.

    # nilai secret_token dikirim ke key tersebut pada SETIAP request webhook. isinya
    # berupa 1-256 karakter: A-Z, a-z, 0-9, _ dan -
    # dan nilai secret_token tersebut akan kita set sendiri dan disimpan di .env

    if api_secret_token != env.TELEGRAM_SECRET_TOKEN:
        return Response(status_code=status.HTTP_403_FORBIDDEN)
        # kode 403 digunakan karena di sini kondisinya adalah:
        # key-nya benar, namun valuenya salah

    try:
        # request yang dikirim via POST pada umumnya bertipe JSON:
        req_body = await request.json()  # merupakan data yang dikirim oleh request telegram server

        # konversi data dari server telegram ke dalam format python-telegram-bot/telegram service.
        # yang dalam arti lain, menghubungkan request yang diterima dari server telegram ke
        # telegram service yang sedang berjalan:
        telegram_bot_data = Update.de_json(req_body, app_bot.bot)

        # setelah di konversi/dihubungkan, maka perubahannya diproses:
        await app_bot.process_update(telegram_bot_data)

        return Response(status_code=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Error processing data telegram: {e}")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
