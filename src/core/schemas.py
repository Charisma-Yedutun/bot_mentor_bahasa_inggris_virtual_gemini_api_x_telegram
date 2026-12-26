# structur output
from pydantic import BaseModel, Field
from typing import Literal


# TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
# class ini untuk menampung metadata ketika menggunakan fitur Gemini TTS
class ScriptSpeechMetadata(BaseModel):
    speaker: str = Field(..., description="nama dari salah satu speaker")
    style: str = Field(
        ...,
        description="gaya bicara dari salah satu speaker. Untuk pria isi dengan: calm and relaxed. Untuk wanita isi dengan cheerful and friendly",
    )


# class ini untuk list of schemas yang akan digunakan oleh variabel script:
class ListeningExerciseScriptSchema(BaseModel):
    text: str = Field(..., description="kalimat yang disampaikan oleh speaker")
    speech_metadata: ScriptSpeechMetadata


# skema
class ListeningExerciseSchema(BaseModel):
    speaker_one: str = Field(..., description="Nama pembicara pertama, misalnya: 'Joe'")
    # tanda '...' disebut sebagai Ellipsis, yang mengartikan bahwa Field() ini wajib diisi
    # Contoh penerapan lain selain '...':
    # Field("Joe", description="...") → Opsional, nilai default-nya "Joe".
    # Field(None, description="...") → Opsional, nilai default-nya None.
    # Field(..., description="...") → Wajib diisi, tidak ada nilai default. Di JSON
    # Schema yang dikirim ke LLM, field ini otomatis masuk ke daftar "required".

    # parameter description berfungsi sebagai panduan untuk AI dalam mengisi Field.
    # jadi bukan deskripsi yang tidak memiliki peran di dalam alur kerja sistem.
    speaker_two: str = Field(..., description="Nama pembicara kedua, misalnya: 'Jane")

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
    # ini variabel script yang LAMA:
    # script: str = Field(
    #     ...,
    #     description="Dialog yang dibacakan oleh TTS(Text-to-speech), format: 'Joe: ...\\nJane:...",
    # )

    # ini variable script yang BARU:
    script: list[ListeningExerciseScriptSchema] = Field(
        ..., description="Dialog yang dibacakan oleh TTS(Text-to-speech)"
    )
    # variabel script yang beru berisikan list dari schema (list of schemas)

    question: list[str] = Field(
        ..., description="Daftar pertanyaan untuk menguji pemahaman peserta berdasarkan `script`"
    )


class EvaluateUserIntentionSchema(BaseModel):
    skill_types: Literal["reading", "speaking", "writing", "listening"] = Field(
        ..., description="pilihan salah satu skill_types yang dibutuhkan peserta"
    )
    # Literal dari modul typing berfungsi untuk membatasi suatu variabel, parameter
    # atau atribut kelas agar HANYA BOLEH DIISI OLEH SATU NILAI PERSIS DARI DAFTAR
    # YANG DITENTUKAN!
    # dari penerapan skill_types di atas, mengartikan bahwa variabel tersebut hanya
    # boleh berisi salah satu dari nilai-nilai tersebut.


class LearningSkillTypesSchema(BaseModel):  # Item latihan yang dilakukan peserta
    category: str = Field(..., description="salah satu category skill_types")
    title: str = Field(..., description="judul latihan")
    feedback: str = Field(..., description="penilaian objective dengan metode sandwich feedback")
    score: int = Field(..., description="nilai kemampuan dalam rentang 1 - 10")


class LearningReportSchema(BaseModel):  # Laporan belajar
    start_date: str = Field(..., description="tanggal mulai belajar")
    end_date: str = Field(..., description="tanggal akhir belajar")
    username: str = Field(..., description="username dari peserta")
    global_score: int = Field(..., description="nilai keseluruhan")
    skill_types: list[LearningSkillTypesSchema]  # list dari LearningSkillTypesSchema
    markdown_content: str = Field(..., description="seluruh isi laporan dalam format markdown")


class EvaluateSpeakingSchema(BaseModel):
    correction: str = Field(
        ..., description="catatan perbaikan pengucapan bahasa inggris untuk peserta"
    )
    score: str = Field(
        ..., description="rentang nilai dari 1 - 10 untuk pengucapan bahasa inggris dari peserta"
    )
    summary: str = Field(..., description="gabungan antara correction dan score")
