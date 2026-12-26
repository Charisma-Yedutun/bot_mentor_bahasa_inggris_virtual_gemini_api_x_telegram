import src.core.env as env
import src.core.llm as llm
import src.agents.services as services
import src.core.prompts as prompts
import src.core.artifacts as artifacts

from src.repository.chat_repository import ChatRepository
from google.genai import types

from loguru import logger

# TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
# tambahkan variabel konstanta untuk maksimal history yang diperbolehkan:
MAX_HISTORY_ITEMS = 10  # maksimal hanya 10 riwayat percakapan yang diperbolehkan masuk ke LLM


class LeadAgent:
    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
    # menambahkan satu argument 'user_id pada function __init__():
    def __init__(self, user_id):
        self.user_id = user_id

        # gemini
        self.gemini_client = llm.get_gemini_client()

        # agents
        self.tools = [
            services.skill_type_classification,
            services.evaluate_writing,
            services.get_learning_tip,
        ]

        # chat
        self.chat_repository = ChatRepository()

        # lead agent instruction
        self.lead_agent_instruction = prompts.load_instruction("agent-lead")

        # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI CONTEX WINDOW):
        # menambahkan 2 variabel self untuk management history chat:
        self.chat_model = None
        self.history = []

    # python way: nama function dengan awalan '_' akan dipanggil secara private
    def _load_history(self, user_id: int):
        """Mengambil history chat dari supabase kemudian diubah ke format Gemini"""

        response = self.chat_repository.load_history_by_user_id(user_id=user_id)

        return [
            types.Content(role=row["role"], parts=[types.Part(text=row["message_text"])])
            for row in response.data
            # mengembalikan 2 kembalian:
            # 1. memberikan model 'ingatan' dengan cara memberikan percakapan sebelumnya yang ditarik dari database.
            # 2. mengembalikan data hasil dari query database.
            # pada types.Content terdapat 2 parameter utama, yakni role yang dapat diisi "user" atau "model", sedangkan
            # parts merupakan tempat yang dapat dimanfaatkan untuk mengirimkan teks history hasil query database.
            # alasan kenapa variabel row tetap dapat ditulis duluan di 'types.Content' padahal baru dilakukan perulangan
            # pada baris selanjutnya adalah karena sebenarnya sintaks tersebut dibaca oleh Python dalam satu ekspresi utuh
            # [ EKSPRESI   for VARIABEL in KUMPULAN_DATA ]
            #    ↑ ditulis duluan     ↑ tapi bagian ini yang jalan duluan
            # Kode di atas setara dengan for loop biasa berikut:
            # hasil = []
            # for row in response.data:                      # 1. ambil satu row
            #     hasil.append(                              # 2. baru hitung ekspresinya
            #         types.Content(role=row["role"], parts=[types.Part(text=row["message_text"])])
            #     )
            # return hasil
        ]

    def start_or_resume(self, init_history=None):
        # jika percakapan sudah memiliki history, maka langsung masukkan ke self.history
        if init_history:
            self.history = init_history

        # periksa apakah isi history yang sekarang sudah lebih dari batas maksimum:
        if len(self.history) > MAX_HISTORY_ITEMS:
            # jika panjang history sudah lebih dari batasnya, maka lakukan pemotongan:
            self.history = self.history[-MAX_HISTORY_ITEMS:]
            # penjelasan dari penggunaan '[-MAX_HISTORY_ITEMS]':
            # history = [10, 20, 30, 40, 50]
            # cut_history = history[-3:]
            # NOTE: artinya cut_history hanya mengambil 3 index terakhir dari variabel history.
            # HASIL TERMINAL: [30, 40, 50]

        # definiskan self.chat_model:
        self.chat_model = self.gemini_client.chats.create(
            model=env.GEMINI_MODEL,
            config=types.GenerateContentConfig(
                system_instruction=self.lead_agent_instruction, tools=self.tools
            ),
            history=self.history,
        )

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
    # karena terdapat penambahan argumen 'user_id' pada function __init__() di atas, maka
    # parameter 'user_id' pada function handle_send_message() dapat dihapuskan.
    # def handle_send_message(self, user_id: int, message_text: str): # -> function sebelumnya
    def handle_send_message(self, message_text: str):
        # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI CONTEXT WINDOW):
        # kondisi untuk memeriksa variabel self.chat_model:
        if not self.chat_model:
            # jika chat_model belum terinisialisasi, maka panggil function start_or_resume
            # dan kemudian isi argument init_history nya dengan hasil dari load history.
            self.start_or_resume(
                init_history=self._load_history(user_id=self.user_id)
            )  # diubah dari user_id menjadi self.user_id

        self.chat_repository.save_message(
            user_id=self.user_id, role="user", message_text=message_text
        )

        # contents = self._load_history(user_id=user_id) # tidak lagi digunakan karena digantikan dengan function start_or_resume()

        # pemanggilan model untuk menghitung token yang digunakan (hanya untuk kebutuhan debug):
        response_token_count = self.gemini_client.models.count_tokens(
            model=env.GEMINI_MODEL, contents=message_text
        )

        logger.debug(f"Token yang digunakan: {response_token_count.total_tokens}")

        # siapkan keranjang artifact untuk setiap request
        artifacts.start()

        # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI GEMINI TTS):
        # variabel dan pemrosesan berikut ini tidak digunakan lagi:
        # response = self.gemini_client.models.generate_content(
        #     model=env.GEMINI_MODEL,
        #     config=types.GenerateContentConfig(
        #         system_instruction=self.lead_agent_instruction, tools=self.tools
        #     ),
        #     contents=contents,
        # )

        # variabel response digantikan dengan yang baru:
        response = self.chat_model.send_message(message_text)

        answer = response.text
        artifacts_data = artifacts.collect()

        # handle artifact
        for item in artifacts_data:
            self.chat_repository.save_artifact(user_id=self.user_id, artifact_path=item["path"])

        # menyimpan jawaban dari AI ke database
        self.chat_repository.save_message(role="model", user_id=self.user_id, message_text=answer)

        # return tipe data dictionary
        return {"text": answer, "artifacts": artifacts_data}

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
    # karena terdapat penambahan argumen 'user_id' pada function __init__() di atas, maka
    # parameter 'user_id' pada function handle_send_message() dapat dihapuskan.
    # def handle_send_voice(self, user_id: int, voice_file_path: str): # -> function sebelumnya
    def handle_send_voice(self, voice_file_path: str):
        self.chat_repository.save_message(
            user_id=self.user_id, role="user", message_text="[voice note]"
        )

        evaluation_speaking_result = services.evaluate_speaking(voice_file_path=voice_file_path)

        self.chat_repository.save_message(
            user_id=self.user_id, role="model", message_text=evaluation_speaking_result
        )

        return evaluation_speaking_result

    # TERDAPAT PERUBAHAN/PENYESUAIAN DI EPS FASE 2 (MENGENAI PRODUCTION READY):
    # karena terdapat penambahan argumen 'user_id' pada function __init__() di atas, maka
    # parameter 'user_id' pada function handle_send_message() dapat dihapuskan.
    # def handle_report(self, user_id: int, username: str, start_date: str, end_date: str): # function sebelumnya
    def handle_report(self, username: str, start_date: str, end_date: str):
        self.chat_repository.save_message(
            user_id=self.user_id,
            role="user",
            message_text=f"[generate learning: {start_date} - {end_date}]",
        )

        history = self._load_history(user_id=self.user_id)

        report_file_path = services.generate_report(
            conversation_history=history, start_date=start_date, end_date=end_date, username=username
        )

        self.chat_repository.save_message(
            user_id=self.user_id,
            role="model",
            message_text=f"[generate learning report {start_date} - {end_date} sudah selesai dicetak]",
        )

        return report_file_path
