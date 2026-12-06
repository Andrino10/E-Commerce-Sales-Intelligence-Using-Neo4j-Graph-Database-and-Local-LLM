from ollama import Client

from app.config import settings


class OllamaService:
    def __init__(self) -> None:
        self.client = Client(host=settings.ollama_url)

    def is_available(self) -> bool:
        try:
            self.client.list()
            return True
        except Exception:
            return False

    def chat(self, question: str, cypher: str, rows: list[dict]) -> str:
        prompt = (
            "Anda adalah analis data berbahasa Indonesia. "
            "Gunakan hanya hasil Neo4j berikut untuk menjawab. "
            "Jangan mengarang angka atau klaim. "
            "Bedakan jumlah transaksi dari sentralitas atau community. "
            "Jika hasil kosong, katakan data tidak ditemukan.\n\n"
            f"Pertanyaan: {question}\n"
            f"Cypher: {cypher}\n"
            f"Hasil: {rows[:50]!r}"
        )
        try:
            response = self.client.chat(
                model=settings.ollama_model,
                messages=[{"role": "user", "content": prompt}],
                think=False,
                options={"temperature": 0.2, "num_ctx": 4096, "num_predict": 512},
            )
            return str(response["message"]["content"]).strip()
        except Exception as exc:
            return f"Tidak dapat menjalankan model lokal: {exc}"
