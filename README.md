# Sistem Analisis Transaksi E-Commerce Berbasis Graph Database Neo4j dan LLM Lokal

Aplikasi web untuk menganalisis transaksi e-commerce Indonesia dengan **Neo4j**, **FastAPI**, dan **Ollama**. Pengguna dapat melihat dashboard serta mengajukan pertanyaan bisnis dalam bahasa Indonesia. Sistem membuat query Cypher baca-saja, mengambil data dari Neo4j, lalu menyajikan jawaban, tabel, grafik, dan subgraf pendukung.

> Dataset tidak memiliki identitas pelanggan atau SKU produk individual. Analisis dilakukan pada tingkat pesanan, kategori, wilayah, pembayaran, pengiriman, status, dan waktu.

## Fitur

- Dashboard statistik transaksi, pendapatan, kategori, provinsi, status, dan pengiriman.
- Tanya-jawab bisnis dalam bahasa Indonesia.
- Pembuatan dan validasi query Cypher read-only.
- Visualisasi tabel, grafik, dan subgraf dari hasil analisis.
- Impor CSV menjadi model graph Neo4j.

## Teknologi

| Komponen | Teknologi |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn |
| Database graph | Neo4j |
| Model bahasa lokal | Ollama (default: `qwen3.5:0.8b`) |
| Pemrosesan data | Pandas |
| Frontend | HTML, CSS, JavaScript |
| Pengujian | Pytest |

## Model Data Graph

```text
(:Order)-[:CONTAINS_CATEGORY]->(:ProductCategory)
(:Order)-[:SHIPPED_TO]->(:Region)
(:Order)-[:PAID_USING]->(:PaymentMethod)
(:Order)-[:USES_SHIPPING]->(:ShippingOption)
(:Order)-[:HAS_STATUS]->(:OrderStatus)
(:Order)-[:CREATED_IN]->(:Month)
```

| Node | Properti utama |
| --- | --- |
| `Order` | `orderId`, `totalQty`, `totalPayment`, `normalizedStatus`, `createdAt` |
| `ProductCategory` | `name` |
| `Region` | `city`, `province` |
| `PaymentMethod` | `name` |
| `ShippingOption` | `name` |
| `OrderStatus` | `name` |
| `Month` | `key`, `year`, `month` |

Satu pesanan dapat terhubung ke lebih dari satu kategori. Dataset tidak menyediakan kuantitas per kategori, sehingga total kuantitas pesanan tidak dapat ditafsirkan sebagai jumlah unit untuk satu kategori tertentu.

## Prasyarat

- Python 3.10 atau lebih baru.
- Neo4j yang sedang berjalan dan dapat diakses.
- Ollama yang berjalan secara lokal.
- File `all_months_clean.csv` di direktori utama proyek.

## Instalasi dan Menjalankan Aplikasi

1. Buat serta aktifkan virtual environment.

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Instal dependensi.

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. Jalankan Neo4j, lalu buat file `.env` di direktori utama proyek.

   ```env
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=ganti_dengan_password_neo4j
   NEO4J_DATABASE=neo4j
   OLLAMA_URL=http://localhost:11434
   OLLAMA_MODEL=qwen3.5:0.8b
   ```

4. Unduh model Ollama.

   ```powershell
   ollama pull qwen3.5:0.8b
   ```

5. Impor dataset ke Neo4j. Perintah ini membuat constraint serta memasukkan transaksi dari `all_months_clean.csv`.

   ```powershell
   python -m app.data_pipeline.import_to_neo4j
   ```

   Untuk memilih file CSV lain:

   ```powershell
   python -m app.data_pipeline.import_to_neo4j --csv "C:\path\ke\data.csv"
   ```

6. Jalankan aplikasi.

   ```powershell
   uvicorn app.main:app --reload
   ```

7. Buka `http://127.0.0.1:8000` pada browser.

## Penggunaan

Contoh pertanyaan untuk menguji sistem:

- Kategori produk apa yang memiliki jumlah transaksi terbanyak?
- Provinsi mana yang memiliki jumlah transaksi terbanyak?
- Opsi pengiriman apa yang paling sering digunakan pada pesanan batal?

Endpoint yang tersedia:

| Endpoint | Fungsi |
| --- | --- |
| `GET /api/health` | Memeriksa koneksi Neo4j dan Ollama. |
| `GET /api/dashboard` | Mengambil statistik dashboard. |
| `POST /api/ask` | Mengirim pertanyaan bisnis. |

Contoh isi request `POST /api/ask`:

```json
{
  "question": "Kategori produk apa yang memiliki jumlah transaksi terbanyak?"
}
```

## Keamanan Query

Query yang dihasilkan dari pertanyaan pengguna diverifikasi sebelum dijalankan. Validator menolak operasi yang dapat mengubah atau memuat data, termasuk `CREATE`, `MERGE`, `SET`, `DELETE`, `DROP`, `LOAD CSV`, serta prosedur `CALL DB.` dan `CALL APOC.`.

Operasi tulis hanya digunakan oleh pipeline impor melalui backend, bukan melalui endpoint pertanyaan pengguna.

## Struktur Proyek

```text
.
├── app/
│   ├── api/routes.py                 # Endpoint API
│   ├── data_pipeline/
│   │   ├── preprocess.py             # Transformasi data
│   │   └── import_to_neo4j.py        # Impor CSV ke Neo4j
│   ├── services/
│   │   ├── cypher_generator.py       # Pembuatan Cypher
│   │   ├── neo4j_service.py          # Koneksi Neo4j
│   │   ├── ollama_service.py         # Komunikasi Ollama
│   │   ├── query_validator.py        # Validasi query
│   │   ├── answer_chart.py           # Spesifikasi grafik
│   │   └── answer_graph.py           # Subgraf hasil
│   ├── config.py                     # Konfigurasi environment
│   └── main.py                       # Aplikasi FastAPI
├── frontend/                         # Antarmuka web
├── tests/                            # Pengujian otomatis
├── all_months_clean.csv              # Dataset utama
├── requirements.txt
└── README.md
```

## Pengujian

Jalankan seluruh pengujian dengan:

```powershell
pytest
```

## Batasan

- Analisis temporal hanya memakai pesanan dengan waktu pembuatan yang valid.
- Shortest path pada graph menunjukkan hubungan data, bukan jarak geografis atau waktu pengiriman.
- PageRank dan Louvain bergantung pada proyeksi graph yang digunakan; hasilnya bukan bukti sebab-akibat.
- Kualitas jawaban bergantung pada cakupan generator Cypher, model Ollama, serta data yang telah diimpor.

## Referensi

- [Neo4j Documentation](https://neo4j.com/docs/)
- [Cypher Manual](https://neo4j.com/docs/cypher-manual/)
- [Ollama Documentation](https://docs.ollama.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
