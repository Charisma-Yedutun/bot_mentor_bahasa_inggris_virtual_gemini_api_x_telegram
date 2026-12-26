import telegramify_markdown

# library telegramify_markdown bertugas untuk mengubah markdown dari gemini menjadi
# markdown yang dikenali oleh Telegram.
# karena Gemini LLM akan menghasilkan markdown, namun Telegram memiliki aturan
# tersendiri untuk dapat membaca sebuah markdown. sehingga perbedaan ini membutuhkan
# 'pengubah format' dari markdown yang dibuat oleh Gemini menjadi markdown yang dapat
# dipahami oleh Telegram


def to_telegram_markdown(text: str) -> str:
    """Ubah markdown standard (output dari LLM) menjadi Telegram MarkdownV2 yang valid"""
    return telegramify_markdown.markdownify(text)
