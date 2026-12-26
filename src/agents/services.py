import random
import json
import wave
import time
import io

import src.core.env as env
import src.core.llm as llm
import src.core.prompts as prompts
import src.core.artifacts as artifacts
import src.core.supabase as supabase

from datetime import datetime
from pathlib import Path
from google.genai import types
from markdown_pdf import MarkdownPdf, Section
from typing import Literal
from loguru import logger


from src.core.schemas import (
    LearningReportSchema,
    ListeningExerciseSchema,
    EvaluateUserIntentionSchema,
    EvaluateSpeakingSchema,
)

gemini_client = llm.get_gemini_client()
timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")

supabase_client = supabase.get_supabase_client()


def generate_exercise(text: str, skill_types: Literal["reading", "speaking", "listening", "writing"]):
    match skill_types:
        case "writing":
            return writing_exercise(text=text)
        case "speaking":
            return speaking_exercise(text=text)
        case "listening":
            return listening_exercise(text=text)
        case "reading":
            return reading_exercise(text=text)


def writing_exercise(text: str):
    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-writing-exercise")
    prompt = f"Buatkan latihan writing berdasarkan permintaan user berikut ini: \n {text}"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system_instruction),
    )

    return response.text


def speaking_exercise(text: str):
    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-speaking-exercise")
    prompt = f"Buatkan latihan speaking berdasarkan permintaan user berikut ini: \n {text}"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system_instruction),
    )

    return response.text


def reading_exercise(text: str):
    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-reading-exercise")
    prompt = f"Buatkan latihan reading berdasarkan permintaan user berikut ini: \n {text}"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system_instruction),
    )

    return response.text


def _listening_generate_script(text: str):
    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-generate-script")
    prompt = f"buatkan 1 latihan listening berdasarkan permintaan peserta berikut ini: \n {text}"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_json_schema=ListeningExerciseSchema.model_json_schema(),
        ),
    )

    data = ListeningExerciseSchema.model_validate(json.loads(response.text))

    return data


def _listening_generate_audio_script(generate_script: ListeningExerciseSchema):
    model = env.GEMINI_MODEL_TTS

    script = generate_script.script
    speaker_one = generate_script.speaker_one
    speaker_two = generate_script.speaker_two

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
    # untuk mengubah setiap item dari Pydantic menjadi dictionary part yang dikenali oleh gemini model tts
    parts = [line.model_dump() for line in script]

    # dengan adanya variabel parts, maka variabel prompt tidak lagi digunakan
    # prompt = f"Buatkan audio (text-to-speech) dari percakapan antara dua orang pada script berikut ini: \n{script}"

    response = gemini_client.models.generate_content(
        model=model,
        # variabel prompt tidak lagi digunakan, dan digantikan oleh variabel parts:
        # contents=prompt,
        contents=[{"role": "user", "parts": parts}],
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                multi_speaker_voice_config=types.MultiSpeakerVoiceConfig(
                    speaker_voice_configs=[
                        types.SpeakerVoiceConfig(
                            speaker=speaker_one,
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
                            ),
                        ),  # speaker_one -> laki -> Puck
                        types.SpeakerVoiceConfig(
                            speaker=speaker_two,
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore")
                            ),
                        ),  # speaker_two -> perempuan -> Kore
                    ]
                )
            ),
        ),
    )

    # untuk menakses metadata dari response, maka akan menggunakan properti dari candidates.
    # candidates merupakan beberapa calon jawaban yang diberikan oleh AI nya.
    candidates = response.candidates or []
    # artinya kalau response.candidates kosong, maka variabel candidates akan berupa list kosong
    for candidate in candidates:
        parts = candidate.content.parts if candidate.content else []
        # artinya jika candidate.content nya ada maka isikan dengan candidate.content.parts, namun jika tidak maka isi kan dengan list kosong
        for part in parts:
            if part.inline_data and part.inline_data.data:
                return part.inline_data.data
                # ini merupakan file audio yang dikembalikan oleh function _listening_generate_audio_script()


# TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
# function _write_wave_file() di bawah ini akan dialih fungsikan dari yang sekedar menyimpan dilokal, menjadi menyimpan
# di supabase storage. NOTE: code function _write_wave_file() yang lama tidak dihapus.


# def _write_wave_file( # -> nama function sebelumnya
def _raw_audio_to_bytes(
    # raw audio adalah format PCM hasil generate audio dari gemini
    # audio_output_path: Path, -> tidak lagi digunakan
    pcm: bytes,
    channels: int = 1,
    rate: int = 24000,
    sample_width: int = 2,
):
    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
    # audio yang sudah dibuat dalam format PCM yang sebelumnya disimpan di storage, sekarang akan disimpan di RAM/Memory = konsep 'on-the-fly'.
    # agar dapat disimpan di RAM, maka perlu dijadikan bytes:
    # (1) siapkan bytes IO nya untuk audio:
    audio_bytes = io.BytesIO()
    # with wave.open(str(audio_output_path), "wb") as wf: # -> logic lama
    with wave.open(str(audio_bytes), "wb") as wf:  # sekarang menggunakan audio_bytes
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)

    # return nilai bytes audionya:
    return audio_bytes.getvalue()


def listening_exercise(text: str):
    # env.OUTPUT_DIR.mkdir(parents=True, exist_ok=True) -> tidak lagi digunakan karena sudah tidak disimpan di storage, tapi di RAM
    # akan membuat folder (arti dari parents=True), dan jika sudah ada tidak akan dibuat ulang (arti dari exist_ok=True).

    # lokasi audio (variabel lama):
    # audio_output_path = env.OUTPUT_DIR / f"listening-{timestamp}.wav"

    # diganti menjadi penampung nama file saja (bukan path):
    file_name = f"listening-{timestamp}.wav"

    # 1. "model" untuk generate script percakapan dua orang (membuat narasi/teks nya)
    generate_script = _listening_generate_script(text=text)

    # 2. "model" untuk generate audio berdasarkan `generate_script` (berdasarkan narasi/teks nya)
    # bagian 2 dan 3 terkena dampak perubahan, namun hanya pada nama variabel nya saja!
    raw_audio = _listening_generate_audio_script(generate_script=generate_script)

    # 3. generate wave file (menyimpan file audionya)
    audio_wave_bytes = _raw_audio_to_bytes(raw_audio)

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
    # file yang telah berhasil dibuat pada tahap _write_wave_file(audio_output_path, audio)
    # tidak lagi disimpan pada penyimpanan sementara, melainkan disimpan di supabase storage.

    # 3.1 (Tahapan Baru) -> upload ke supabase storage:
    result_upload = supabase_client.storage.from_("artifacts").upload(
        path=file_name,  # nama file nya
        file=audio_wave_bytes,  # file yang ingin diupload (berikan dalam bentu bytes)
        file_option={
            "content-type": "audio/wav"
        },  # untuk mengetahui jenis file apa yang diupload ke bucket
    )
    # client dari supabase memungkinkan untuk menggunakan storage supabase. untuk memilih bucketnya (yang sudah disiapkan di dashboard supabase)
    # maka gunakan .from_() lalu masukkan nama bucket nya (lihat di dashboard supabase)

    # 4. catat file audio ke channel atau jalur artifacts (penyimpanan sementara)
    artifacts.add(
        path=result_upload.path,  # kembalian dari result_upload ini memiliki nilai path
        kind="audio",
        caption="dengarkan audio latihan listening ini, lalu jawab pertanyaannya.",
    )

    # hasilnya tersimpan di dalam supabase storage dan juga artifact. artifact tetap digunakan untuk dikirimkan ke Telegram.
    # namun perlu dipahami bahwa artifacts.add() di atas BUKAN MENYIMPAN FILE-NYA, namun hanya menyimpan pathnya saja.
    # sehingga pada app.py tetap terdapat proses download dari supabase storage agar file dapat dikirimkan ke Telegram.

    # 5. kembalikan daftar pertanyaan (berdasarkan dialog yang sudah dibuat)
    question_text = "\n".join(f"- {question}" for question in generate_script.question)

    logger.info("Berhasil menjalankan listening excercise")

    return (
        "Audio latihan listening sudah berhasil dibuat dan terlampir otomatis"
        f"Pertanyaan: {question_text}"
    )


def skill_type_classification(text: str):  # prompt dari user
    """Menentukan kebutuhan latihan yang tepat berdasarkan pesan yang disampaikan oleh peserta"""

    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-skill-type-classifier")
    prompt = f"Analisa pesan yang disampaikan oleh peserta kemudian tentukan latihan `skill_types` yang tepat:\n{text}"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_json_schema=EvaluateUserIntentionSchema.model_json_schema(),
            temperature=0.3,
        ),
    )

    data = EvaluateUserIntentionSchema.model_validate(json.loads(response.text))

    return generate_exercise(text=text, skill_types=data.skill_types)


def get_learning_tip():
    """Memberikan 1 tips berguna untuk belajar bahasa inggris"""
    tips = [
        "Latihan berbicara 10 menit sehari lebih efektif daripada belajar 2 jam seminggu sekali.",
        "Tonton film atau series berbahasa Inggris dengan subtitle bahasa Inggris, bukan Indonesia.",
        "Catat 5 kata baru setiap hari dan coba gunakan masing-masing dalam satu kalimat.",
        "Jangan takut salah — kesalahan adalah bagian dari proses belajar yang paling berharga.",
        "Coba berpikir dalam Bahasa Inggris saat melakukan aktivitas sehari-hari.",
    ]

    return random.choice(tips)


def evaluate_writing(text: str):
    """Melakukan evaluasi dan review terhadap grammar dan penulisan dari teks bahasa inggris yang dikirim oleh peserta"""

    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-evaluate-writing")
    prompt = f"Periksa grammar dari tulisan bahasa inggris berikut ini: \n{text}"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        system_instruction=types.GenerateContentConfig(system_instruction=system_instruction),
    )

    return response.text


def evaluate_speaking(voice_file_path: str):
    # tidak akan langsung dieksekusi oleh lead agent, melainkan ketika user mengirimkan voicenote
    """ "Periksa pelafalan dari file voice note (.ogg) yang dikirim oleh peserta"""
    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-evaluate-speaking")
    prompt = "Dengarkan reakaman voice note berikut ini, dan berikan penilaian kamu."

    # perlu mengupload file yang dikirim oleh pengguna
    voice_file = gemini_client.files.upload(file=voice_file_path)

    # memastikan apakah berhasil atau gagal
    while voice_file.state.name == "PROCESSING":
        logger.info("file audio sedang diproses")
        time.sleep(5)
        voice_file = gemini_client.files.get(name=voice_file.name)

    if voice_file.state.name == "FAILED":
        raise ValueError("file audio gagal diupload")

    response = gemini_client.models.generate_content(
        model=model,
        contents=[voice_file, prompt],  # mengirimkan konten file dan prompt
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_json_schema=EvaluateSpeakingSchema.model_json_schema,
            temperature=0.3,
        ),
    )

    data = EvaluateSpeakingSchema.model_validate(json.loads(response.text))

    return data.summary


def generate_report(
    conversation_history: list[types.Content],  # tipe contents Gemini
    username: str,
    start_date: str,
    end_date: str,
):
    """Membuat laporan belajar bahasa inggris dalam rentang waktu tertentu"""
    # juga akan dieksekusi secara langsung (sama seperti evaluate_speaking yang bukan bagian dari mekanisme function calling)
    model = env.GEMINI_MODEL
    system_instruction = prompts.load_instruction("agent-report")
    prompt = f"Buatkan laporan belajar bahasa inggirs atas nama {username} dari tanggal {start_date} sampai {end_date} dengan me-analisis riwayat latihan berikut ini:\n{conversation_history}"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_json_schema=LearningReportSchema.model_json_schema(),
        ),
    )

    data = LearningReportSchema.model_validate(json.loads(response.text))
    report_content = data.markdown_content

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
    # env.OUTPUT_DIR.mkdir(parent=True, exist_ok=True) # -> tidak lagi digunakan
    # report_file_path = env.OUTPUT_DIR / f"laporan-belajar-{timestamp}.pdf" # -> disesuaikan menjadi:
    report_file_path = f"laporan-belajar-{timestamp}.pdf"

    pdf_bytes = io.BytesIO()

    pdf = MarkdownPdf(toc_level=2)
    pdf.add_section(Section(report_content))
    # pdf.save(report_file_path)  # -> disesuaikan menjadi:
    pdf.save_bytes(pdf_bytes)  # untuk penerapan konsep 'on-the-fly' (menggunakan RAM)

    pdf_file_bytes = pdf_bytes.getvalue()  # dapatkan nilai bytes dari file nya

    # upload ke supabase storage:
    result_upload = supabase_client.storage.from_("artifacts").upload(
        path=report_file_path,
        file=pdf_file_bytes,
        file_options=[{"content-type": "application/json"}],
    )

    logger.success(f"berhasil membuat laporan: {result_upload.path}")

    return result_upload.path
