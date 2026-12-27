# README --- Sistem Analisis Transaksi E-Commerce Berbasis Graph Database Neo4j dan LLM Lokal

## 1. Gambaran Umum

Proyek ini mengembangkan aplikasi analisis transaksi e-commerce
menggunakan **Graph Database Neo4j**, **Neo4j wd
(GDS)**, dan **Large Language Model (LLM) lokal Qwen3 melalui Ollama**.

Pengguna dapat mengajukan pertanyaan bisnis dalam bahasa Indonesia.
Sistem menerjemahkan pertanyaan tersebut menjadi query Cypher, mengambil
data dari Neo4j, menjalankan analisis graf jika diperlukan, kemudian
menyajikan hasilnya dalam bahasa yang mudah dipahami.

Sistem dirancang agar dapat berjalan secara lokal di Windows 11 tanpa
menggunakan API LLM berbayar.

### Judul proyek

**Sistem Analisis dan Rekomendasi Penjualan E-Commerce Berbasis Graph
Database Neo4j dan Large Language Model (LLM) Lokal**

### Tujuan

1.  Mengubah data transaksi e-commerce menjadi struktur graf yang
    merepresentasikan hubungan antarentitas.
2.  Mengimplementasikan operasi dasar baca dan tulis, agregasi,
    multi-hop traversal, variable-length pattern, dan shortest path pada
    Neo4j.
3.  Menerapkan algoritma Graph Data Science, khususnya PageRank dan
    Louvain Community Detection.
4.  Mengintegrasikan Qwen3 lokal agar pengguna dapat mengajukan
    pertanyaan bisnis menggunakan bahasa alami.
5.  Mengevaluasi ketepatan query, hasil analisis, interpretasi jawaban,
    dan keterbatasan sistem.

------------------------------------------------------------------------

## 2. Dataset

Dataset yang digunakan adalah **Indonesia E-Commerce Sales & Shipping
2023--2025**, yang disediakan dalam arsip ZIP.

### Struktur arsip

Arsip memuat dua kelompok data:

-   `Clean_Dataset/CLEAN/`: file Excel bulanan yang telah dibersihkan.
-   `RAW_PUBLIC_Dataset/RAW_PUBLIC/`: file Excel bulanan versi
    raw/public.
-   `all_months_clean.csv`: data gabungan yang digunakan sebagai sumber
    utama proses impor awal.

**Rekomendasi:** gunakan `all_months_clean.csv` sebagai sumber utama
agar proses impor tidak menggandakan transaksi dari file bulanan. File
CSV tersebut menggunakan pemisah titik koma (`;`), bukan koma.

### Ringkasan hasil pemeriksaan dataset

  Informasi                                         Hasil
  ---------------------------------------------- --------
  Jumlah baris transaksi                           20.848
  Jumlah kolom                                         19
  Jumlah `order_id` unik                           20.848
  Nilai `Waktu Pesanan Dibuat` terisi              18.868
  Nilai `Alasan Pembatalan` terisi                  2.830
  Kategori produk unik pada nilai kolom mentah        679
  Kota/kabupaten unik                                 424
  Provinsi unik                                        34
  Opsi pengiriman unik                                 45
  Metode pembayaran unik                               12

Rentang tanggal yang berhasil dibaca dari kolom `Waktu Pesanan Dibuat`
adalah **1 Desember 2023 sampai 30 November 2025**. Kolom waktu memiliki
nilai kosong, sehingga analisis berbasis bulan/tahun harus menangani
transaksi yang tidak memiliki tanggal.

### Atribut dataset

  --------------------------------------------------------------------------
  Kolom                                  Kegunaan dalam sistem
  -------------------------------------- -----------------------------------
  `order_id`                             Identitas unik pesanan

  `total_qty`                            Jumlah produk dalam pesanan

  `total_weight_gr`                      Total berat pesanan dalam gram

  `total_returned_qty`                   Jumlah produk yang dikembalikan

  `Total Diskon`                         Nilai diskon

  `product_categories`                   Satu atau beberapa kategori produk
                                         dalam pesanan

  `num_product_categories`               Jumlah kategori pada pesanan

  `Status Pesanan`                       Status transaksi/pesanan

  `Alasan Pembatalan`                    Alasan pembatalan jika tersedia

  `Opsi Pengiriman`                      Layanan atau opsi pengiriman

  `Metode Pembayaran`                    Metode pembayaran

  `Kota/Kabupaten`                       Wilayah kota/kabupaten tujuan

  `Provinsi`                             Provinsi tujuan

  `Ongkos Kirim Dibayar oleh Pembeli`    Biaya kirim yang dibayar pembeli

  `Estimasi Potongan Biaya Pengiriman`   Potongan biaya pengiriman

  `Total Pembayaran`                     Total pembayaran transaksi

  `Perkiraan Ongkos Kirim`               Perkiraan biaya pengiriman

  `Waktu Pesanan Dibuat`                 Waktu pesanan dibuat

  `source_file`                          Asal file bulanan
  --------------------------------------------------------------------------

### Catatan kualitas dan batasan data

1.  `product_categories` dapat berisi beberapa kategori yang dipisahkan
    koma. Saat impor, nilai tersebut perlu dipecah menjadi beberapa node
    `ProductCategory` dan setiap kategori dihubungkan ke pesanan yang
    sama.
2.  `Waktu Pesanan Dibuat` memiliki 1.980 nilai kosong. Jangan mengarang
    bulan atau tahun untuk transaksi tersebut. Gunakan nilai waktu tidak
    diketahui atau keluarkan transaksi itu hanya dari analisis temporal.
3.  `Alasan Pembatalan` tersedia pada 2.830 baris, sesuai jumlah
    transaksi berstatus `Batal` pada pemeriksaan awal. Tetap lakukan
    validasi ulang setelah preprocessing.
4.  Kolom `Status Pesanan` memiliki beberapa teks status yang sangat
    mirip dan mengandung tanggal batas pengajuan pengembalian. Simpan
    nilai asli (`rawStatus`) dan buat kategori status yang dinormalisasi
    hanya jika aturan normalisasinya didokumentasikan.
5.  Dataset tidak menyediakan identitas pelanggan yang stabil dan tidak
    menyediakan SKU/ID produk individual. Oleh karena itu, sistem tidak
    boleh mengklaim melakukan analisis pelanggan individual, customer
    lifetime value, deteksi akun fraud, atau rekomendasi SKU individual.
6.  Dataset tidak menyediakan koordinat geografis. Shortest path pada
    proyek ini adalah jalur relasi di dalam graf, bukan jarak jalan atau
    jarak geografis antarkota.
7.  Angka jumlah transaksi, total pembayaran, dan jumlah produk harus
    dihitung dari data aktual melalui query. Jangan menuliskan angka
    hasil analisis sebelum query dijalankan.

------------------------------------------------------------------------

## 3. Alasan Menggunakan Graph Database

Data transaksi mengandung hubungan antara pesanan, kategori produk,
wilayah, metode pembayaran, opsi pengiriman, status, dan waktu.
Pertanyaan analisis dapat melibatkan beberapa hubungan sekaligus,
misalnya:

-   kategori apa yang sering muncul pada pesanan dari suatu provinsi;
-   opsi pengiriman apa yang paling sering berkaitan dengan pesanan
    batal;
-   kategori apa yang memiliki hubungan transaksi kuat dengan wilayah
    tertentu;
-   bagaimana hubungan antarentitas dapat ditelusuri melalui beberapa
    pesanan.

Dalam model relasional, analisis tersebut umumnya memerlukan beberapa
tabel dan operasi `JOIN`. Neo4j menyimpan hubungan sebagai relasi
eksplisit sehingga penelusuran hubungan bertingkat dapat dinyatakan
secara langsung menggunakan Cypher.

Graph Database bukan otomatis lebih baik untuk seluruh jenis data.
Pemilihannya dalam proyek ini didasarkan pada kebutuhan analisis
keterhubungan dan traversal antarentitas. Perhitungan agregasi numerik
sederhana tetap dapat dilakukan secara efisien dengan query agregasi
yang sesuai.

------------------------------------------------------------------------

## 4. Rancangan Graph Data Model

### Node

  ---------------------------------------------------------------------------
  Label node              Properti utama             Sumber
  ----------------------- -------------------------- ------------------------
  `Order`                 `orderId`, `totalQty`,     Data transaksi
                          `totalWeightGr`,           
                          `returnedQty`, `discount`, 
                          `totalPayment`,            
                          `buyerShippingCost`,       
                          `shippingDiscount`,        
                          `estimatedShippingCost`,   
                          `createdAt`, `rawStatus`,  
                          `normalizedStatus`,        
                          `cancellationReason`       

  `ProductCategory`       `name`                     `product_categories`

  `Region`                `city`, `province`         Kolom kota dan provinsi

  `PaymentMethod`         `name`                     `Metode Pembayaran`

  `ShippingOption`        `name`                     `Opsi Pengiriman`

  `OrderStatus`           `name`                     `Status Pesanan` atau
                                                     kategori status
                                                     normalisasi

  `Month`                 `month`, `year`, `key`     Turunan dari
                                                     `Waktu Pesanan Dibuat`
  ---------------------------------------------------------------------------

### Relationship

``` text
(:Order)-[:CONTAINS_CATEGORY]->(:ProductCategory)
(:Order)-[:SHIPPED_TO]->(:Region)
(:Order)-[:PAID_USING]->(:PaymentMethod)
(:Order)-[:USES_SHIPPING]->(:ShippingOption)
(:Order)-[:HAS_STATUS]->(:OrderStatus)
(:Order)-[:CREATED_IN]->(:Month)
```

Satu pesanan dapat terhubung ke lebih dari satu `ProductCategory`.
Hubungan kategori harus dibuat dari hasil pemisahan nilai
`product_categories`, bukan dengan membuat satu kategori gabungan yang
tidak dapat dianalisis secara individual.

### Constraint yang disarankan

``` cypher
CREATE CONSTRAINT order_id_unique IF NOT EXISTS
FOR (o:Order)
REQUIRE o.orderId IS UNIQUE;

CREATE CONSTRAINT category_name_unique IF NOT EXISTS
FOR (c:ProductCategory)
REQUIRE c.name IS UNIQUE;

CREATE CONSTRAINT region_unique IF NOT EXISTS
FOR (r:Region)
REQUIRE (r.city, r.province) IS NODE KEY;
```

Jika versi Neo4j yang digunakan tidak mendukung sintaks node key,
gunakan constraint uniqueness pada properti kunci wilayah yang dibentuk
secara konsisten, misalnya `regionKey`.

------------------------------------------------------------------------

## 5. Operasi dan Pola Query yang Wajib Diimplementasikan

### 5.1 Basic Read

Contoh mengambil beberapa transaksi:

``` cypher
MATCH (o:Order)
RETURN o.orderId, o.totalQty, o.totalPayment, o.normalizedStatus
LIMIT 10;
```

### 5.2 Basic Write

Contoh membuat satu node kategori uji. Jalankan pada database
pengembangan, bukan data produksi:

``` cypher
MERGE (c:ProductCategory {name: "Kategori Uji"})
RETURN c;
```

Setelah pengujian, node uji dapat dihapus secara eksplisit:

``` cypher
MATCH (c:ProductCategory {name: "Kategori Uji"})
DELETE c;
```

### 5.3 Aggregation

Contoh menghitung transaksi dan total kuantitas berdasarkan kategori:

``` cypher
MATCH (o:Order)-[:CONTAINS_CATEGORY]->(c:ProductCategory)
RETURN
    c.name AS kategori,
    count(DISTINCT o) AS jumlah_transaksi,
    sum(o.totalQty) AS total_kuantitas
ORDER BY jumlah_transaksi DESC
LIMIT 10;
```

Perlu diperhatikan: jika satu pesanan memiliki beberapa kategori,
`sum(o.totalQty)` pada setiap kategori berarti seluruh kuantitas pesanan
terasosiasi ke masing-masing kategori. Angka tersebut **bukan** jumlah
unit spesifik per kategori karena dataset tidak menyediakan kuantitas
per kategori.

### 5.4 Multi-hop Traversal

Contoh menelusuri pesanan menuju kategori, lalu menuju pesanan lain yang
memiliki kategori sama, dan akhirnya menuju wilayah:

``` cypher
MATCH
  (o1:Order)-[:CONTAINS_CATEGORY]->(c:ProductCategory)
  <-[:CONTAINS_CATEGORY]-(o2:Order)
  -[:SHIPPED_TO]->(r:Region)
WHERE o1.orderId = $order_id
  AND o1 <> o2
RETURN DISTINCT
    c.name AS kategori_yang_sama,
    o2.orderId AS pesanan_terkait,
    r.city AS kota,
    r.province AS provinsi
LIMIT 50;
```

### 5.5 Variable-length Pattern

Contoh menelusuri hubungan kategori yang sama melalui beberapa pesanan.
Pola ini digunakan untuk memperlihatkan kemampuan variable-length
traversal; batas kedalaman tetap diberikan agar hasil tidak terlalu
besar.

``` cypher
MATCH p =
  (c1:ProductCategory)
  <-[:CONTAINS_CATEGORY]-
  (:Order)
  -[:CONTAINS_CATEGORY]->
  (c2:ProductCategory)
WHERE c1.name = $category
RETURN p
LIMIT 100;
```

Untuk pola variable-length yang eksplisit, misalnya traversal hubungan
kategori:

``` cypher
MATCH p =
  (c1:ProductCategory)
  <-[:CONTAINS_CATEGORY]-(:Order)
  -[:CONTAINS_CATEGORY]->
  (c2:ProductCategory)
  <-[:CONTAINS_CATEGORY]-(:Order)
  -[:CONTAINS_CATEGORY]->
  (c3:ProductCategory)
WHERE c1.name = $category
RETURN p
LIMIT 100;
```

Pola di atas menunjukkan lintasan dengan panjang tertentu. Implementasi
akhir dapat menggunakan kuantifikasi relasi sesuai versi Cypher/Neo4j
yang terpasang.

### 5.6 Shortest Path

Contoh mencari jalur relasi terpendek antara dua kategori melalui
pesanan:

``` cypher
MATCH
  (start:ProductCategory {name: $category_awal}),
  (finish:ProductCategory {name: $category_tujuan})
MATCH p = shortestPath(
  (start)-[:CONTAINS_CATEGORY|SHIPPED_TO|USES_SHIPPING|PAID_USING|HAS_STATUS|CREATED_IN*..8]-(finish)
)
RETURN p;
```

Contoh tersebut harus diuji terhadap versi Cypher yang digunakan dan
model relasi aktual. Untuk shortest path yang lebih terkontrol, buat
proyeksi graf yang berisi tipe relasi yang memang relevan. Hasil
shortest path menunjukkan jalur relasi di graf, bukan jarak fisik.

------------------------------------------------------------------------

## 6. Graph Data Science (GDS)

Dua algoritma yang direncanakan adalah PageRank dan Louvain Community
Detection.

### 6.1 PageRank

Tujuan:

-   Mengidentifikasi node yang memiliki posisi penting berdasarkan
    struktur hubungan graf.
-   Membandingkan skor node kategori, wilayah, atau entitas lain pada
    proyeksi graf yang dirancang.

**Batas interpretasi:** PageRank bukan ukuran langsung jumlah penjualan,
omzet, atau popularitas produk. Jika ingin menyimpulkan kategori dengan
transaksi terbanyak, gunakan agregasi transaksi. PageRank digunakan
sebagai ukuran sentralitas berdasarkan struktur graf.

### 6.2 Louvain Community Detection

Tujuan:

-   Mengidentifikasi kelompok node yang memiliki keterhubungan relatif
    kuat.
-   Mengeksplorasi kelompok kategori, wilayah, dan entitas transaksi
    berdasarkan proyeksi graf.

**Batas interpretasi:** komunitas yang terbentuk adalah pola
konektivitas pada graf, bukan bukti otomatis adanya segmen pelanggan
atau kelompok perilaku yang memiliki hubungan sebab-akibat.

### Rencana implementasi GDS

1.  Pastikan plugin Neo4j Graph Data Science terpasang dan versinya
    kompatibel dengan Neo4j.
2.  Tentukan node dan relationship yang akan dimasukkan ke proyeksi.
3.  Gunakan proyeksi yang konsisten untuk PageRank dan Louvain.
4.  Jalankan algoritma pada graf proyeksi.
5.  Simpan atau tampilkan skor dan community ID sebagai properti hasil
    analisis.
6.  Validasi hasil algoritma menggunakan query agregasi dan pemeriksaan
    sampel.

Contoh nama proyeksi dan konfigurasi final akan ditetapkan setelah versi
Neo4j/GDS dan skema graf aktual dipastikan.

------------------------------------------------------------------------

## 7. Model LLM Lokal

### Model utama

-   **Model:** Qwen3 4B
-   **Runtime:** Ollama
-   **Mode:** local inference
-   **Integrasi:** Python melalui library Ollama atau HTTP API lokal
-   **API eksternal berbayar:** tidak digunakan

Tag model awal yang digunakan:

``` powershell
ollama pull qwen3:4b
```

Menjalankan model:

``` powershell
ollama run qwen3:4b
```

Gunakan tag model resmi yang tersedia pada library Ollama saat
instalasi. Jangan mengasumsikan semua nama varian kuantisasi dapat
dipanggil dengan format tag yang sama.

### Alasan pemilihan

Qwen3 4B dipilih sebagai titik awal karena perangkat pengembangan
memiliki RAM 12 GB dan GPU NVIDIA dengan VRAM sekitar 4--6 GB. Model 4B
lebih realistis untuk diuji bersamaan dengan Neo4j dan backend
dibandingkan langsung menggunakan model 8B.

Performa aktual tetap bergantung pada tipe GPU, VRAM yang benar-benar
tersedia, kuantisasi model, context length, dan aplikasi lain yang
berjalan. Model lokal tidak memerlukan biaya token API, tetapi tetap
menggunakan sumber daya komputer dan listrik.

### Konfigurasi awal inferensi

  Parameter                          Nilai awal
  -------------------------------- ------------
  Model                              `qwen3:4b`
  Context (`num_ctx`)                      4096
  Temperature                               0.2
  Maximum output (`num_predict`)            512
  Parallel request                            1

Contoh pemanggilan melalui Python:

``` python
import ollama

response = ollama.chat(
    model="qwen3:4b",
    messages=[
        {
            "role": "user",
            "content": "Jelaskan ringkasan transaksi berdasarkan hasil query Neo4j."
        }
    ],
    options={
        "temperature": 0.2,
        "num_ctx": 4096,
        "num_predict": 512
    }
)

print(response["message"]["content"])
```

Instalasi library:

``` powershell
pip install ollama
```

### Pengaturan sumber daya

Mulai dengan satu model yang dimuat dan satu permintaan inferensi pada
satu waktu. Tutup aplikasi berat yang tidak diperlukan ketika menguji
sistem.

Pengaturan environment Ollama yang dapat dipertimbangkan:

``` text
OLLAMA_NUM_PARALLEL=1
OLLAMA_MAX_LOADED_MODELS=1
```

Atur melalui Windows Environment Variables, kemudian mulai ulang Ollama
agar perubahan terbaca. Jangan menaikkan context length sebelum
penggunaan RAM/VRAM diuji.

Periksa pembagian pemrosesan dengan:

``` powershell
ollama ps
```

Periksa tipe GPU dan VRAM:

``` powershell
nvidia-smi
```

------------------------------------------------------------------------

## 8. Arsitektur Aplikasi

``` mermaid
flowchart TD
    A[Pengguna] --> B[Frontend HTML CSS JavaScript]
    B --> C[Backend Python FastAPI]
    C --> D[Qwen3 4B melalui Ollama]
    D --> E[Cypher Query]
    E --> F[Validasi Query dan Hak Akses]
    F --> G[Neo4j Database]
    G --> H[Hasil Query]
    G --> I[Neo4j GDS]
    I --> H
    H --> D
    D --> C
    C --> B
```

### Tanggung jawab komponen

  -----------------------------------------------------------------------
  Komponen                            Tanggung jawab
  ----------------------------------- -----------------------------------
  Frontend                            Menerima pertanyaan dan menampilkan
                                      jawaban

  FastAPI                             Mengelola request, validasi, dan
                                      komunikasi antarkomponen

  Ollama + Qwen3                      Memahami pertanyaan dan menyusun
                                      Cypher berdasarkan skema

  Query validator                     Memeriksa keamanan dan membatasi
                                      operasi query

  Neo4j                               Menyimpan data graf dan
                                      mengeksekusi Cypher

  Neo4j GDS                           Menghitung centrality dan community
                                      detection

  Python data loader                  Membersihkan, mentransformasi, dan
                                      mengimpor dataset
  -----------------------------------------------------------------------

### Dashboard statistik

Frontend menampilkan statistik yang diambil langsung dari Neo4j melalui
`GET /api/dashboard`, meliputi total transaksi dan pembayaran, rata-rata
pembayaran per pesanan, pesanan batal, tren bulanan, kategori dan provinsi
teratas, distribusi status, serta opsi pengiriman pada pesanan batal.
Dashboard juga menampilkan jumlah provinsi, kota/kabupaten, kategori,
metode pembayaran, dan opsi pengiriman yang tercatat, serta rincian
jumlah transaksi untuk seluruh provinsi.
Tren bulanan hanya mencakup transaksi dengan waktu pesanan tercatat.
Pesanan yang terhubung ke beberapa kategori dapat muncul pada lebih dari
satu kategori; jumlah kategori bukan pembagian unit produk.

Setelah pertanyaan dijawab, UI juga menampilkan subgraf sampel yang
diambil dari relasi Neo4j aktual. Jawaban kategori menampilkan
`Order`--`CONTAINS_CATEGORY`--`ProductCategory`, jawaban wilayah
menampilkan `Order`--`SHIPPED_TO`--`Region`, dan jawaban pembatalan
menampilkan `Order` ke `OrderStatus` serta `ShippingOption`. Untuk
menjaga keterbacaan dan beban query, visualisasi dibatasi maksimal 12
pesanan sampel; angka agregasi tetap ditampilkan terpisah sebagai grafik
dan tabel. Subgraf tersebut merupakan contoh relasi yang cocok dengan
hasil, bukan seluruh isi database.

### Alur pertanyaan pengguna

1.  Pengguna mengirim pertanyaan dalam bahasa Indonesia.
2.  Backend mengirim pertanyaan dan skema graf yang relevan kepada
    Qwen3.
3.  Qwen3 menghasilkan query Cypher.
4.  Backend memvalidasi query dan memastikan query hanya menjalankan
    operasi baca yang diizinkan.
5.  Neo4j mengeksekusi query.
6.  Hasil query dikirim kembali kepada Qwen3 sebagai konteks jawaban.
7.  Qwen3 menyusun penjelasan berdasarkan hasil aktual.
8.  Frontend menampilkan jawaban dan, bila relevan, tabel hasil.

LLM tidak boleh diberi akses langsung untuk menjalankan Cypher bebas.
Operasi tulis hanya boleh dilakukan melalui fungsi backend yang telah
ditentukan, dengan validasi dan otorisasi terpisah.

------------------------------------------------------------------------

## 9. Teknologi dan Dependensi

  Bagian               Teknologi
  -------------------- --------------------------------------------
  Sistem operasi       Windows 11
  Bahasa pemrograman   Python
  LLM                  Qwen3 4B
  LLM runtime          Ollama
  Backend              FastAPI
  Graph database       Neo4j
  Graph analytics      Neo4j Graph Data Science
  Data processing      Pandas
  Frontend             HTML, CSS, JavaScript
  Visualisasi graf     Neo4j Browser atau library visualisasi web

Versi Neo4j, GDS, Python, dan dependensi lain harus dikunci dalam file
konfigurasi proyek setelah proses instalasi dan uji kompatibilitas.

### Instalasi paket Python awal

``` powershell
python -m venv .venv
.venv\Scripts\activate

python -m pip install --upgrade pip
pip install fastapi uvicorn neo4j pandas python-dotenv ollama openpyxl
```

------------------------------------------------------------------------

## 10. Struktur Folder yang Direncanakan

``` text
ecommerce-graph-llm/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── app/
│   ├── main.py
│   ├── config.py
│   │
│   ├── api/
│   │   └── routes.py
│   │
│   ├── services/
│   │   ├── ollama_service.py
│   │   ├── neo4j_service.py
│   │   ├── cypher_generator.py
│   │   ├── query_validator.py
│   │   └── graph_analytics.py
│   │
│   ├── data_pipeline/
│   │   ├── preprocess.py
│   │   └── import_to_neo4j.py
│   │
│   └── prompts/
│       └── text_to_cypher.txt
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
│
├── tests/
│   ├── test_cypher.py
│   └── test_business_questions.py
│
├── .env.example
├── requirements.txt
└── README.md
```

Folder dan file tersebut merupakan rancangan awal. Implementasi aktual
dapat disesuaikan setelah skema data dan koneksi Neo4j diuji.

------------------------------------------------------------------------

## 11. Skenario Pertanyaan Bisnis

Tiga pertanyaan berikut menjadi skenario pengujian awal. Pertanyaan
harus dijawab menggunakan query terhadap data aktual, bukan berdasarkan
pengetahuan bawaan LLM.

### Pertanyaan 1 --- Analisis kategori transaksi

**Pertanyaan:**\
"Kategori produk apa yang memiliki jumlah transaksi terbanyak dan
bagaimana posisi sentralitasnya berdasarkan PageRank?"

Data yang dibutuhkan:

-   `Order`
-   `ProductCategory`
-   Relationship `CONTAINS_CATEGORY`
-   Hasil agregasi jumlah pesanan
-   Skor PageRank pada proyeksi graf yang ditetapkan

Evaluasi:

-   Apakah query menghitung transaksi unik?
-   Apakah urutan kategori sesuai hasil query?
-   Apakah LLM membedakan jumlah transaksi dari skor PageRank?

### Pertanyaan 2 --- Analisis wilayah dan komunitas

**Pertanyaan:**\
"Provinsi mana yang memiliki aktivitas transaksi tertinggi, kategori apa
yang paling banyak terhubung dengan provinsi tersebut, dan bagaimana
hasil pengelompokan Louvain?"

Data yang dibutuhkan:

-   `Order`
-   `Region`
-   `ProductCategory`
-   Relationship `SHIPPED_TO` dan `CONTAINS_CATEGORY`
-   Hasil agregasi per provinsi
-   Community ID hasil Louvain

Evaluasi:

-   Apakah jumlah transaksi dihitung secara benar?
-   Apakah kategori yang dilaporkan benar-benar berasal dari provinsi
    tersebut?
-   Apakah interpretasi komunitas sesuai struktur proyeksi graf?

### Pertanyaan 3 --- Analisis pembatalan dan pengiriman

**Pertanyaan:**\
"Opsi pengiriman apa yang paling sering digunakan pada pesanan batal dan
wilayah mana yang memiliki jumlah pembatalan tertinggi?"

Data yang dibutuhkan:

-   `Order`
-   `OrderStatus`
-   `ShippingOption`
-   `Region`
-   Relationship `HAS_STATUS`, `USES_SHIPPING`, dan `SHIPPED_TO`

Evaluasi:

-   Apakah sistem hanya menghitung pesanan dengan status batal?
-   Apakah pengelompokan opsi pengiriman dan wilayah sesuai hasil query?
-   Apakah jawaban menyebutkan keterbatasan kolom alasan pembatalan bila
    relevan?

------------------------------------------------------------------------

## 12. Evaluasi Sistem

Evaluasi dilakukan pada tiga pertanyaan bisnis yang sama. Setiap jawaban
dibandingkan dengan hasil query Cypher yang telah diperiksa secara
manual atau dihitung langsung dari dataset.

### Aspek evaluasi

  -----------------------------------------------------------------------
  Aspek                               Indikator
  ----------------------------------- -----------------------------------
  Ketepatan query                     Query valid dan sesuai maksud
                                      pertanyaan

  Ketepatan data                      Angka dan kategori sesuai hasil
                                      Neo4j

  Ketepatan interpretasi              Penjelasan tidak mengubah makna
                                      hasil

  Konsistensi                         Pertanyaan yang sama menghasilkan
                                      jawaban yang konsisten

  Waktu respons                       Waktu dari pertanyaan diterima
                                      hingga jawaban ditampilkan

  Keamanan                            Query yang tidak diizinkan ditolak
  -----------------------------------------------------------------------

### Rencana pengujian

1.  Susun jawaban acuan dari query Cypher yang telah diverifikasi.
2.  Jalankan tiga pertanyaan bisnis melalui aplikasi.
3.  Catat Cypher yang dihasilkan Qwen3.
4.  Bandingkan hasil query sistem dengan jawaban acuan.
5.  Periksa apakah penjelasan LLM sesuai dengan data.
6.  Catat waktu respons dan kesalahan yang terjadi.
7.  Dokumentasikan keterbatasan model dan dataset.

Jangan menyatakan sistem memiliki akurasi tertentu sebelum seluruh
pengujian dilakukan. Jika diperlukan, evaluasi dapat menambahkan
perbandingan dengan model lokal lain menggunakan perangkat dan
pertanyaan yang sama.

------------------------------------------------------------------------

## 13. Keterbatasan Penelitian

1.  Qwen3 4B memiliki kapasitas lebih terbatas dibandingkan model
    berukuran lebih besar. Query kompleks mungkin memerlukan prompt yang
    lebih terarah dan validasi tambahan.
2.  Dataset tidak memiliki identitas pelanggan stabil, sehingga analisis
    perilaku pelanggan individual tidak dapat dilakukan.
3.  Dataset tidak memiliki identitas SKU produk individual dan kuantitas
    per kategori. Analisis hanya dapat dilakukan pada tingkat kategori
    yang tercatat.
4.  Sebagian waktu pesanan kosong sehingga analisis tren temporal tidak
    mencakup seluruh transaksi.
5.  Nilai status pesanan perlu dinormalisasi secara hati-hati agar
    variasi teks tidak menghasilkan kategori analisis yang menyesatkan.
6.  PageRank dan Louvain bergantung pada desain proyeksi graf. Hasilnya
    tidak boleh ditafsirkan di luar struktur dan bobot graf yang
    digunakan.
7.  Shortest path pada graf menunjukkan jalur relasional, bukan jarak
    geografis atau waktu pengiriman.
8.  Model lokal tidak memerlukan biaya API, tetapi membutuhkan kapasitas
    RAM, VRAM, penyimpanan, dan listrik.

------------------------------------------------------------------------

## 14. Tahapan Pengembangan

  -----------------------------------------------------------------------
  Tahap                   Aktivitas               Luaran
  ----------------------- ----------------------- -----------------------
  1                       Pemeriksaan dataset dan Dataset siap impor
                          preprocessing           

  2                       Instalasi Neo4j dan GDS Database siap digunakan

  3                       Perancangan node,       Graph data model
                          relationship, dan       
                          constraint              

  4                       Import data transaksi   Graf transaksi
                                                  terbentuk

  5                       Implementasi query      Operasi graf berjalan
                          dasar dan traversal     

  6                       Implementasi PageRank   Hasil analisis GDS
                          dan Louvain             

  7                       Instalasi Ollama dan    LLM lokal berjalan
                          Qwen3                   

  8                       Integrasi FastAPI,      Backend aplikasi
                          Qwen3, dan Neo4j        

  9                       Pembuatan antarmuka     Aplikasi dapat
                                                  digunakan

  10                      Pengujian tiga          Hasil evaluasi dan
                          pertanyaan bisnis       dokumentasi
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 15. Dokumentasi Resmi

-   Ollama: https://ollama.com/
-   Model Qwen3 di Ollama: https://ollama.com/library/qwen3
-   Dokumentasi Ollama: https://docs.ollama.com/
-   Neo4j: https://neo4j.com/docs/
-   Neo4j Graph Data Science: https://neo4j.com/docs/graph-data-science/
-   Cypher Manual: https://neo4j.com/docs/cypher-manual/
-   FastAPI: https://fastapi.tiangolo.com/

------------------------------------------------------------------------

## 16. Status Dokumen

Dokumen ini merupakan **rancangan awal (project blueprint)**. Belum ada
klaim bahwa aplikasi, query, model, atau algoritma GDS telah berhasil
dijalankan.

Implementasi dimulai setelah rancangan disetujui, dengan urutan yang
disarankan: validasi dataset, instalasi Neo4j, pembentukan graph data
model, impor data, pengujian query, implementasi GDS, lalu integrasi
Qwen3 dan antarmuka.
#   S i s t e m - A n a l i s i s - d a n - R e k o m e n d a s i - P e n j u a l a n - E - C o m m e r c e - B e r b a s i s - G r a p h - D a t a b a s e  
 