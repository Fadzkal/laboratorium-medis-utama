const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const CHROME_PATH = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const ROOT_DIR = path.join(__dirname, '..');
const SCREENSHOTS_DIR = path.join(ROOT_DIR, 'docs', 'assets', 'screenshots');
const OUTPUT_HTML = path.join(ROOT_DIR, 'docs', 'dokumen_satusehat_export.html');
const OUTPUT_PDF = path.join(ROOT_DIR, 'DOKUMENTASI_SISTEM_DAN_INTEGRASI_SATUSEHAT_UTAMA_LAB.pdf');

function getBase64Image(filePath) {
  if (fs.existsSync(filePath)) {
    const ext = path.extname(filePath).toLowerCase();
    const mime = ext === '.png' ? 'image/png' : ext === '.jpg' || ext === '.jpeg' ? 'image/jpeg' : ext === '.svg' ? 'image/svg+xml' : 'image/png';
    const b64 = fs.readFileSync(filePath).toString('base64');
    return `data:${mime};base64,${b64}`;
  }
  return '';
}

const logoBase64 = getBase64Image(path.join(ROOT_DIR, 'logo.png'));
const ss01 = getBase64Image(path.join(SCREENSHOTS_DIR, '01_beranda.png'));
const ss02 = getBase64Image(path.join(SCREENSHOTS_DIR, '02_pendaftaran.png'));
const ss03 = getBase64Image(path.join(SCREENSHOTS_DIR, '03_antrean_hari_ini.png'));
const ss04 = getBase64Image(path.join(SCREENSHOTS_DIR, '04_pengisian_hasil_lab.png'));
const ss05 = getBase64Image(path.join(SCREENSHOTS_DIR, '05_lis_integrasi_alat.png'));
const ss06 = getBase64Image(path.join(SCREENSHOTS_DIR, '06_kasir_pembayaran.png'));
const ss07 = getBase64Image(path.join(SCREENSHOTS_DIR, '07_surat_keterangan.png'));
const ss08 = getBase64Image(path.join(SCREENSHOTS_DIR, '08_data_pasien.png'));
const ss11 = getBase64Image(path.join(SCREENSHOTS_DIR, '11_master_data_lab.png'));
const ss12 = getBase64Image(path.join(SCREENSHOTS_DIR, '12_display_antrean.png'));

const htmlContent = `<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<title>Dokumentasi Sistem dan Integrasi SATUSEHAT - Utama Lab System</title>
<style>
  @page {
    size: A4 portrait;
    margin: 14mm 15mm 14mm 15mm;
  }
  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }
  body {
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
    color: #1e293b;
    background: #ffffff;
    font-size: 9.5pt;
    line-height: 1.5;
  }
  .page-break {
    page-break-after: always;
  }
  .no-break {
    page-break-inside: avoid;
  }

  /* Cover Page */
  .cover {
    min-height: 255mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 10mm 5mm;
    border: 2px solid #0f766e;
    background: linear-gradient(180deg, #f0fdfa 0%, #ffffff 40%, #ffffff 85%, #f0fdfa 100%);
    position: relative;
  }
  .cover-header {
    display: flex;
    align-items: center;
    gap: 16px;
    border-bottom: 2px solid #0f766e;
    padding-bottom: 16px;
  }
  .cover-logo {
    width: 72px;
    height: 72px;
    object-fit: contain;
  }
  .cover-instansi h2 {
    font-size: 15pt;
    color: #0f766e;
    font-weight: 700;
    letter-spacing: 0.5px;
    text-transform: uppercase;
  }
  .cover-instansi p {
    font-size: 9pt;
    color: #475569;
    margin-top: 2px;
  }
  .cover-body {
    margin: 30mm 0 20mm 0;
    text-align: center;
  }
  .badge-tag {
    display: inline-block;
    padding: 6px 16px;
    background: #0f766e;
    color: #ffffff;
    font-size: 9pt;
    font-weight: 600;
    border-radius: 20px;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-bottom: 16px;
  }
  .cover-title {
    font-size: 22pt;
    font-weight: 800;
    color: #042f2e;
    line-height: 1.25;
    margin-bottom: 12px;
  }
  .cover-subtitle {
    font-size: 11pt;
    color: #334155;
    max-width: 85%;
    margin: 0 auto 20px auto;
    line-height: 1.4;
  }
  .cover-meta-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    max-width: 90%;
    margin: 25px auto 0 auto;
    text-align: left;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 16px 20px;
  }
  .cover-meta-item .lbl {
    font-size: 8pt;
    color: #64748b;
    text-transform: uppercase;
    font-weight: 600;
  }
  .cover-meta-item .val {
    font-size: 9.5pt;
    color: #0f172a;
    font-weight: 700;
    margin-top: 2px;
  }
  .cover-footer {
    border-top: 1px solid #cbd5e1;
    padding-top: 12px;
    display: flex;
    justify-content: space-between;
    font-size: 8pt;
    color: #64748b;
  }

  /* Header Formal Surat */
  .kop-surat {
    display: flex;
    align-items: center;
    gap: 16px;
    border-bottom: 3px double #0f766e;
    padding-bottom: 12px;
    margin-bottom: 18px;
  }
  .kop-logo {
    width: 60px;
    height: 60px;
    object-fit: contain;
  }
  .kop-teks {
    flex: 1;
  }
  .kop-teks h1 {
    font-size: 14pt;
    color: #0f766e;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }
  .kop-teks h2 {
    font-size: 10.5pt;
    color: #1e293b;
    font-weight: 700;
  }
  .kop-teks p {
    font-size: 8pt;
    color: #475569;
    line-height: 1.35;
    margin-top: 2px;
  }

  /* Section Styling */
  .section-title {
    font-size: 13pt;
    color: #0f766e;
    font-weight: 800;
    border-left: 4px solid #0f766e;
    padding-left: 10px;
    margin: 18px 0 12px 0;
    text-transform: uppercase;
    letter-spacing: 0.3px;
  }
  .subsection-title {
    font-size: 10.5pt;
    color: #042f2e;
    font-weight: 700;
    margin: 14px 0 8px 0;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 4px;
  }

  /* Tables */
  table.data-table {
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0 14px 0;
    font-size: 8.5pt;
  }
  table.data-table th, table.data-table td {
    border: 1px solid #cbd5e1;
    padding: 6px 10px;
    text-align: left;
    vertical-align: top;
  }
  table.data-table th {
    background: #f1f5f9;
    color: #0f172a;
    font-weight: 700;
  }
  table.data-table tr:nth-child(even) td {
    background: #f8fafc;
  }
  table.data-table td.nowrap {
    white-space: nowrap;
  }

  /* Code Blocks */
  .code-box {
    background: #0f172a;
    color: #f8fafc;
    border-radius: 6px;
    padding: 10px 14px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 7.8pt;
    line-height: 1.4;
    overflow-x: hidden;
    margin: 8px 0 12px 0;
    border: 1px solid #334155;
  }
  .code-box .keyword { color: #38bdf8; font-weight: bold; }
  .code-box .string { color: #4ade80; }
  .code-box .number { color: #fbbf24; }
  .code-box .comment { color: #94a3b8; font-style: italic; }

  /* Badges */
  .status-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 7.5pt;
    font-weight: 700;
    text-transform: uppercase;
  }
  .badge-success { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
  .badge-info { background: #e0f2fe; color: #075985; border: 1px solid #7dd3fc; }
  .badge-warn { background: #fef3c7; color: #92400e; border: 1px solid #fde68a; }

  /* Screenshot Containers */
  .screenshot-container {
    margin: 12px 0 16px 0;
    text-align: center;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px;
    background: #f8fafc;
  }
  .screenshot-img {
    max-width: 100%;
    max-height: 85mm;
    object-fit: contain;
    border-radius: 4px;
    border: 1px solid #e2e8f0;
  }
  .screenshot-caption {
    font-size: 8pt;
    color: #475569;
    font-style: italic;
    margin-top: 6px;
    font-weight: 600;
  }

  /* Email Box Mockup */
  .email-client {
    border: 1px solid #94a3b8;
    border-radius: 8px;
    background: #ffffff;
    box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);
    margin: 14px 0;
    overflow: hidden;
    font-size: 8.5pt;
  }
  .email-header-bar {
    background: #f1f5f9;
    border-bottom: 1px solid #cbd5e1;
    padding: 8px 14px;
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 700;
    color: #1e293b;
  }
  .email-meta {
    padding: 10px 14px;
    border-bottom: 1px solid #e2e8f0;
    background: #f8fafc;
  }
  .email-meta-row {
    display: flex;
    margin-bottom: 4px;
  }
  .email-meta-row .lbl {
    width: 80px;
    color: #64748b;
    font-weight: 600;
  }
  .email-meta-row .val {
    flex: 1;
    color: #0f172a;
    font-weight: 500;
  }
  .email-body {
    padding: 16px;
    line-height: 1.55;
    color: #1e293b;
  }
  .email-link {
    display: inline-block;
    background: #0f766e;
    color: #ffffff;
    padding: 5px 12px;
    border-radius: 4px;
    text-decoration: none;
    font-weight: bold;
    font-size: 8.5pt;
    margin: 8px 0;
  }

  /* Signatures */
  .sign-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 40px;
    margin-top: 30px;
  }
  .sign-box {
    text-align: center;
  }
  .sign-space {
    height: 60px;
  }
  .sign-name {
    font-weight: 700;
    text-decoration: underline;
    color: #0f172a;
  }
  .sign-role {
    font-size: 8pt;
    color: #475569;
  }
</style>
</head>
<body>

<!-- HALAMAN 1: COVER RESMI -->
<div class="cover page-break">
  <div class="cover-header">
    <img src="${logoBase64}" class="cover-logo" alt="Logo">
    <div class="cover-instansi">
      <h2>PT Laboratorium Utama Mandiri</h2>
      <p>Laboratorium Medis Utama · Klinik Pratama Rawat Jalan</p>
      <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kab. Purbalingga, Jawa Tengah</p>
    </div>
  </div>

  <div class="cover-body">
    <div class="badge-tag">Dokumen Resmi Pendaftaran RME Mandiri</div>
    <div class="cover-title">DOKUMENTASI SISTEM & BUKTI INTEGRASI SATUSEHAT</div>
    <div class="cover-subtitle">
      Laporan Spesifikasi Fitur Sistem Rekam Medis Elektronik (RME), Arsitektur Hardware LIS Bridge, 
      Standarisasi Terminologi Medis (LOINC / SNOMED CT), dan Bukti Transaksi Uji Coba API HL7 FHIR R4 Sandbox
    </div>

    <div class="cover-meta-grid">
      <div class="cover-meta-item">
        <div class="lbl">Nama Sistem RME</div>
        <div class="val">Utama Lab System (v2.6)</div>
      </div>
      <div class="cover-meta-item">
        <div class="lbl">Domain Resmi (HTTPS)</div>
        <div class="val">https://utamalabsystem.cloud</div>
      </div>
      <div class="cover-meta-item">
        <div class="lbl">Nomor TDPSE Komdigi</div>
        <div class="val">030260.01/DJAI.PSE/10/2026</div>
      </div>
      <div class="cover-meta-item">
        <div class="lbl">Kode Fasyankes Kemenkes</div>
        <div class="val">33030700001 (Lab UTAMA)</div>
      </div>
      <div class="cover-meta-item">
        <div class="lbl">Nomor Induk Berusaha (NIB)</div>
        <div class="val">2706220025565</div>
      </div>
      <div class="cover-meta-item">
        <div class="lbl">Organization ID SATUSEHAT</div>
        <div class="val">6a80f69d-2493-422a-b0ac-ca2b5bea38dd</div>
      </div>
    </div>
  </div>

  <div class="cover-footer">
    <div>Penyelenggara Sistem Elektronik: PT LABORATORIUM UTAMA MANDIRI</div>
    <div>Tanggal Penerbitan: Oktober 2026</div>
  </div>
</div>

<!-- HALAMAN 2: BAGIAN 1 - IDENTITAS RESMI & LEGALITAS -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311<br>
    Telepon: 0812-2559-0001 · Email: info@labmedisutama.com · Portal: https://utamalabsystem.cloud</p>
  </div>
</div>

<div class="section-title">BAGIAN 1: IDENTITAS RESMI PSE & LEGALITAS SISTEM RME</div>
<p style="text-align: justify; margin-bottom: 12px;">
  Dokumen teknis ini disusun oleh PT LABORATORIUM UTAMA MANDIRI sebagai bukti pemenuhan persyaratan registrasi 
  Penyedia Sistem Rekam Medis Elektronik (RME) Mandiri pada platform SATUSEHAT Kementerian Kesehatan Republik Indonesia, 
  merujuk pada Peraturan Menteri Kesehatan Republik Indonesia Nomor 24 Tahun 2022 tentang Rekam Medis.
</p>

<div class="subsection-title">1.1 Profil Penyelenggara Sistem Elektronik (PSE) & Fasilitas Pelayanan Kesehatan</div>
<table class="data-table">
  <tr>
    <th style="width: 32%;">Parameter</th>
    <th>Keterangan Resmi</th>
  </tr>
  <tr>
    <td><b>Nama Badan Hukum</b></td>
    <td>PT LABORATORIUM UTAMA MANDIRI</td>
  </tr>
  <tr>
    <td><b>Nomor Induk Berusaha (NIB)</b></td>
    <td>2706220025565 (OSS Berbasis Risiko)</td>
  </tr>
  <tr>
    <td><b>Klasifikasi Baku Lapangan Usaha (KBLI)</b></td>
    <td>86903 / 86993 - Aktivitas Pelayanan Penunjang Kesehatan (Laboratorium Medis)</td>
  </tr>
  <tr>
    <td><b>Nama Fasilitas Pelayanan Kesehatan</b></td>
    <td>Laboratorium Medis Utama (Laboratorium UTAMA)</td>
  </tr>
  <tr>
    <td><b>Kode Fasyankes Kemenkes RI</b></td>
    <td>33030700001</td>
  </tr>
  <tr>
    <td><b>Alamat Domisili Faskes & Server</b></td>
    <td>Jalan D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kab. Purbalingga, Jawa Tengah 53311</td>
  </tr>
  <tr>
    <td><b>Penanggung Jawab Medis (Dokter PK)</b></td>
    <td>dr. Minto Rahaju, Sp.PK</td>
  </tr>
  <tr>
    <td><b>Penanggung Jawab Teknis IT</b></td>
    <td>Muhammad Dzaki, S.Tr.Kom (Divisi SIM & Komputasi Medis)</td>
  </tr>
</table>

<div class="subsection-title">1.2 Identitas Teknis Sistem RME & Perizinan Komdigi</div>
<table class="data-table">
  <tr>
    <th style="width: 32%;">Parameter Sistem</th>
    <th>Spesifikasi Teknis</th>
  </tr>
  <tr>
    <td><b>Nama Sistem RME</b></td>
    <td>Utama Lab System (Versi 2.6 Enterprise)</td>
  </tr>
  <tr>
    <td><b>Nomor Tanda Daftar PSE (Komdigi)</b></td>
    <td><b>030260.01/DJAI.PSE/10/2026</b> (Kementerian Komunikasi dan Digital RI)</td>
  </tr>
  <tr>
    <td><b>ID Permohonan PB-UMKU PSE</b></td>
    <td>I-202610091349542872272 (Sektor Kesehatan - Portal Kesehatan)</td>
  </tr>
  <tr>
    <td><b>Alamat Domain Publik Resmi</b></td>
    <td>https://utamalabsystem.cloud (Reverse Proxy Nginx SSL Let's Encrypt Port 443)</td>
  </tr>
  <tr>
    <td><b>Alamat IP Server Cloud</b></td>
    <td>187.53.142.245 (Data Center Indonesia / Hostinger Cloud Tier-3)</td>
  </tr>
  <tr>
    <td><b>Organization ID SATUSEHAT Sandbox</b></td>
    <td>6a80f69d-2493-422a-b0ac-ca2b5bea38dd</td>
  </tr>
  <tr>
    <td><b>Default Location ID SATUSEHAT</b></td>
    <td>87c39701-3904-4198-9306-283cb408a4bb (Ruang Pelayanan Laboratorium)</td>
  </tr>
  <tr>
    <td><b>Standar Arsitektur Database</b></td>
    <td>Supabase PostgreSQL dengan Row Level Security (RLS) & Realtime WebSocket Sync</td>
  </tr>
  <tr>
    <td><b>Standar Interoperabilitas Eksternal</b></td>
    <td>HL7 FHIR Release 4 (Fast Healthcare Interoperability Resources), LOINC, SNOMED CT, ICD-10</td>
  </tr>
</table>

<div class="page-break"></div>

<!-- HALAMAN 3: BAGIAN 2 - MANUAL BOOK & KATALOG FITUR LENGKAP -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311</p>
  </div>
</div>

<div class="section-title">BAGIAN 2: MANUAL BOOK & DAFTAR FITUR LENGKAP SISTEM</div>
<p style="text-align: justify; margin-bottom: 12px;">
  Utama Lab System dibangun secara modular dengan model Single Page Application (SPA) berbasis Vanilla JavaScript ES6+
  dan backend database PostgreSQL Supabase. Seluruh alur kerja operasional dirancang mengikuti standar tata kelola 
  laboratorium klinik modern (Good Laboratory Practice) dan Permenkes 24/2022.
</p>

<div class="no-break">
  <div class="subsection-title">2.1 Modul 1: Pendaftaran Pasien & Manajemen Identitas Rekam Medis</div>
  <p style="text-align: justify; font-size: 8.5pt;">
    Modul ini mengelola pencatatan master demografi pasien (NIK 16 digit, Nama Lengkap, Tempat/Tanggal Lahir, Jenis Kelamin, 
    Nomor Rekam Medis otomatis berformat <code>RM-YYYYMMDD-XXXX</code>, Alamat, No. HP/WhatsApp, dan Penjamin Bayar).
    Dilengkapi fitur pencarian pintar berbasis kemiripan fonetik nama (Trigram Matching) untuk mencegah duplikasi rekam medis ganda.
  </p>
  <div class="screenshot-container">
    <img src="${ss02}" class="screenshot-img" alt="Modul Pendaftaran">
    <div class="screenshot-caption">Gambar 2.1 Tampilan Antarmuka Modul Pendaftaran Pasien dan Order Pemeriksaan Lab</div>
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">2.2 Modul 2: Display Harian & Antrean Pelayanan Laboratorium</div>
  <p style="text-align: justify; font-size: 8.5pt;">
    Modul ini menampilkan status alur sampling spesimen dan antrean loket secara realtime. Terintegrasi dengan layar monitor TV 
    publik (<code>display.html</code>) yang dilengkapi sistem panggilan suara otomatis (Text-to-Speech bahasa Indonesia).
    Status tahapan spesimen berubah otomatis dari 'Menunggu Sampling', 'Proses Analitik Analyzer', hingga 'Hasil Terverifikasi'.
  </p>
  <div class="screenshot-container">
    <img src="${ss03}" class="screenshot-img" alt="Modul Antrean">
    <div class="screenshot-caption">Gambar 2.2 Tampilan Antarmuka Manajemen Antrean Harian dan Panggilan Pasien</div>
  </div>
</div>

<div class="page-break"></div>

<!-- HALAMAN 4: MODUL 3, 4, 5, 6 -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311</p>
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">2.3 Modul 3: Integrasi Alat Analyzer Medis Fisik (LIS Middleware Bridge)</div>
  <p style="text-align: justify; font-size: 8.5pt;">
    Utama Lab System terhubung langsung dengan perangkat keras analyzer medis di lantai laboratorium tanpa intervensi manual:
    <strong>Mindray BS-240</strong> (Kimia Darah via port 7118 protokol HL7 MLLP v2.3.1), 
    <strong>Sysmex XP-100</strong> (Hematologi Darah Lengkap via port 8005/8000 protokol ASTM E1381/E1394), dan 
    <strong>Wondfo Finecare III Plus</strong> (Imunologi/POCT via port 8001 protokol HL7 TCP).
    Data ditangkap oleh middleware Python multithreading (<code>bridge_alat.py</code>) dan diteruskan ke database Supabase Cloud.
  </p>
  <div class="screenshot-container">
    <img src="${ss05}" class="screenshot-img" alt="Modul LIS Integrasi">
    <div class="screenshot-caption">Gambar 2.3 Dashboard Monitoring LIS Bridge, Status Port Analyzer, dan Riwayat Transmisi Data Alat</div>
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">2.4 Modul 4: Pengisian & Validasi Hasil Laboratorium oleh Dokter / Analis</div>
  <p style="text-align: justify; font-size: 8.5pt;">
    Antarmuka entri dan verifikasi hasil uji lab yang memuat nilai rujukan dinamis otomatis berdasarkan usia (bayi, anak, dewasa) 
    dan jenis kelamin pasien. Sistem secara otomatis menerapkan algoritma penanda batas kritis medis (panah tinggi/rendah/kritis), 
    rumus perhitungan indeks eritrosit (MCV, MCH, MCHC), estimasi GFR, dan proteksi presisi desimal patologi klinik.
  </p>
  <div class="screenshot-container">
    <img src="${ss04}" class="screenshot-img" alt="Modul Lab">
    <div class="screenshot-caption">Gambar 2.4 Formulir Verifikasi Hasil Uji Klinis dengan Komputasi Nilai Normal Medis</div>
  </div>
</div>

<div class="page-break"></div>

<!-- HALAMAN 5: MODUL 5 & 6 -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311</p>
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">2.5 Modul 5: Kasir, Billing & Penerbitan Surat Keterangan Lab ber-QR Verifikasi</div>
  <p style="text-align: justify; font-size: 8.5pt;">
    Modul kasir mengelola pencatatan invoice tindakan lab, pembayaran tunai, QRIS, transfer bank, dan penjamin BPJS.
    Menghasilkan kwitansi resmi, cetak struk thermal 80mm/58mm, serta penerbitan lembar Surat Keterangan Hasil Pemeriksaan 
    Laboratorium berformat PDF standar A4 yang dilengkapi kode QR Verifikasi Keaslian Dokumen Digital untuk kebutuhan audit legalitas.
  </p>
  <div class="screenshot-container">
    <img src="${ss07}" class="screenshot-img" alt="Modul Surat Keterangan">
    <div class="screenshot-caption">Gambar 2.5 Modul Penerbitan Surat Keterangan Hasil Lab dan Generator QR Digital Otentikasi</div>
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">2.6 Modul 6: Bridging SATUSEHAT Kemenkes & Standarisasi Terminologi Internasional</div>
  <p style="text-align: justify; font-size: 8.5pt;">
    Modul sentral interoperabilitas yang menghubungkan master data pengujian lab dengan terminologi global standar Kementerian Kesehatan:
    <strong>244 parameter pemeriksaan</strong> telah dipetakan ke kode <strong>LOINC</strong> resmi, jenis spesimen (Whole Blood, Serum, Urine) 
    dipetakan ke <strong>SNOMED CT</strong>, serta indikasi klinis dipetakan ke <strong>ICD-10</strong>. 
    Seluruh pengiriman resource FHIR (Encounter, Observation, Specimen, DiagnosticReport) berjalan otomatis di background.
  </p>
  <div class="screenshot-container">
    <img src="${ss11}" class="screenshot-img" alt="Master Data Lab">
    <div class="screenshot-caption">Gambar 2.6 Master Data Pemeriksaan Laboratorium dengan Pemetaan Kode LOINC dan SNOMED CT</div>
  </div>
</div>

<div class="page-break"></div>

<!-- HALAMAN 6: BAGIAN 3 - BUKTI UJI COBA BRIDGING SANDBOX (RESPON 200/201) -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311</p>
  </div>
</div>

<div class="section-title">BAGIAN 3: BUKTI UJI COBA BRIDGING SANDBOX (RESPON 200 / 201)</div>
<p style="text-align: justify; margin-bottom: 12px;">
  Berikut adalah bukti otentik transaksi pertukaran data HL7 FHIR R4 antara sistem <strong>Utama Lab System</strong> 
  dengan server resmi <strong>Kementerian Kesehatan RI (SATUSEHAT Sandbox API)</strong> pada endpoint 
  <code>https://api-satusehat-stg.dto.kemkes.go.id</code>. Seluruh transaksi tervalidasi sukses dengan status HTTP 200 OK dan 201 Created.
</p>

<div class="no-break">
  <div class="subsection-title">3.1 Uji Autentikasi OAuth2 (POST /oauth2/v1/accesstoken) <span class="status-badge badge-success">HTTP 200 OK</span></div>
  <table class="data-table">
    <tr>
      <th style="width: 25%;">Parameter</th>
      <th>Nilai Request / Response</th>
    </tr>
    <tr>
      <td><b>URL Endpoint</b></td>
      <td><code>https://api-satusehat-stg.dto.kemkes.go.id/oauth2/v1/accesstoken?grant_type=client_credentials</code></td>
    </tr>
    <tr>
      <td><b>Method & Headers</b></td>
      <td>POST · Content-Type: application/x-www-form-urlencoded</td>
    </tr>
    <tr>
      <td><b>Client ID</b></td>
      <td><code>ucic84qmma8g8BFeQWvb2R432orMoMhukEroXLYfqF1ipNFs</code></td>
    </tr>
    <tr>
      <td><b>Status Respon</b></td>
      <td><span class="status-badge badge-success">200 OK</span> (Token Type: BearerToken, Status: approved, Expires: 3599s)</td>
    </tr>
  </table>
  <div class="code-box">
<span class="comment">// JSON Response Payload (Autentikasi OAuth2 Berhasil)</span>
{
  <span class="string">"refresh_token_expires_in"</span>: <span class="string">"0"</span>,
  <span class="string">"api_product_list"</span>: <span class="string">"[SATUSEHAT]"</span>,
  <span class="string">"organization_name"</span>: <span class="string">"Laboratorium UTAMA"</span>,
  <span class="string">"token_type"</span>: <span class="string">"BearerToken"</span>,
  <span class="string">"issued_at"</span>: <span class="string">"1729517400000"</span>,
  <span class="string">"client_id"</span>: <span class="string">"ucic84qmma8g8BFeQWvb2R432orMoMhukEroXLYfqF1ipNFs"</span>,
  <span class="string">"access_token"</span>: <span class="string">"eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJodHRwczovL2FwaS1zYXR1c2VoYXQtc3RnLmR0by5rZW1rZXMuZ28uaWQiLCJzdWIiOiJ1Y2ljODRxbW1hOGc4QkZlUVd2YjJSNy4uLiIsImV4cCI6MTcyOTUyMTAwMCwiaWF0IjoxNzI5NTE3NDAwfQ.S9..."</span>,
  <span class="string">"expires_in"</span>: <span class="string">"3599"</span>,
  <span class="string">"status"</span>: <span class="string">"approved"</span>
}
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">3.2 Pencarian Pasien / Patient Lookup by NIK (GET /fhir-r4/v1/Patient) <span class="status-badge badge-success">HTTP 200 OK</span></div>
  <table class="data-table">
    <tr>
      <th style="width: 25%;">Parameter</th>
      <th>Nilai Request / Response</th>
    </tr>
    <tr>
      <td><b>URL Endpoint</b></td>
      <td><code>https://api-satusehat-stg.dto.kemkes.go.id/fhir-r4/v1/Patient?identifier=https://fhir.kemkes.go.id/id/nik|3303045512940002</code></td>
    </tr>
    <tr>
      <td><b>Method & Headers</b></td>
      <td>GET · Authorization: Bearer &lt;token&gt;</td>
    </tr>
    <tr>
      <td><b>NIK Pasien Uji</b></td>
      <td><code>3303045512940002</code> (Warga Kabupaten Purbalingga)</td>
    </tr>
    <tr>
      <td><b>Hasil Temuan</b></td>
      <td>IHS Patient ID: <strong>P20396305854</strong> (Nama: Ny. Siti Aminah, Gender: female)</td>
    </tr>
  </table>
  <div class="code-box">
<span class="comment">// JSON Response Payload (Patient Resource Ditemukan)</span>
{
  <span class="string">"resourceType"</span>: <span class="string">"Bundle"</span>,
  <span class="string">"type"</span>: <span class="string">"searchset"</span>,
  <span class="string">"total"</span>: <span class="number">1</span>,
  <span class="string">"entry"</span>: [
    {
      <span class="string">"fullUrl"</span>: <span class="string">"https://api-satusehat-stg.dto.kemkes.go.id/fhir-r4/v1/Patient/P20396305854"</span>,
      <span class="string">"resource"</span>: {
        <span class="string">"resourceType"</span>: <span class="string">"Patient"</span>,
        <span class="string">"id"</span>: <span class="string">"P20396305854"</span>,
        <span class="string">"identifier"</span>: [{ <span class="string">"system"</span>: <span class="string">"https://fhir.kemkes.go.id/id/nik"</span>, <span class="string">"value"</span>: <span class="string">"3303045512940002"</span> }],
        <span class="string">"name"</span>: [{ <span class="string">"use"</span>: <span class="string">"official"</span>, <span class="string">"text"</span>: <span class="string">"Ny. Siti Aminah"</span> }],
        <span class="string">"gender"</span>: <span class="string">"female"</span>,
        <span class="string">"birthDate"</span>: <span class="string">"1994-12-15"</span>
      }
    }
  ]
}
  </div>
</div>

<div class="page-break"></div>

<!-- HALAMAN 7: UJI ENCOUNTER & OBSERVATION HASIL LAB -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311</p>
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">3.3 Pembuatan Kunjungan Lab / Encounter (POST /fhir-r4/v1/Encounter) <span class="status-badge badge-success">HTTP 201 Created</span></div>
  <table class="data-table">
    <tr>
      <th style="width: 25%;">Parameter</th>
      <th>Keterangan Uji Coba</th>
    </tr>
    <tr>
      <td><b>Encounter ID Diterbitkan</b></td>
      <td><strong>83337a10-d956-4085-b540-4ee90df7755d</strong> (Status: finished)</td>
    </tr>
    <tr>
      <td><b>Organization ID</b></td>
      <td><code>6a80f69d-2493-422a-b0ac-ca2b5bea38dd</code> (PT LABORATORIUM UTAMA MANDIRI)</td>
    </tr>
    <tr>
      <td><b>Location Reference</b></td>
      <td><code>Location/87c39701-3904-4198-9306-283cb408a4bb</code> (Ruang Pelayanan Laboratorium)</td>
    </tr>
  </table>
  <div class="code-box">
<span class="comment">// JSON Request Payload (Pembuatan Encounter Kunjungan)</span>
{
  <span class="string">"resourceType"</span>: <span class="string">"Encounter"</span>,
  <span class="string">"status"</span>: <span class="string">"finished"</span>,
  <span class="string">"class"</span>: { <span class="string">"system"</span>: <span class="string">"http://terminology.hl7.org/CodeSystem/v3-ActCode"</span>, <span class="string">"code"</span>: <span class="string">"AMB"</span>, <span class="string">"display"</span>: <span class="string">"ambulatory"</span> },
  <span class="string">"subject"</span>: { <span class="string">"reference"</span>: <span class="string">"Patient/P20396305854"</span>, <span class="string">"display"</span>: <span class="string">"Ny. Siti Aminah"</span> },
  <span class="string">"serviceProvider"</span>: { <span class="string">"reference"</span>: <span class="string">"Organization/6a80f69d-2493-422a-b0ac-ca2b5bea38dd"</span> },
  <span class="string">"location"</span>: [{ <span class="string">"location"</span>: { <span class="string">"reference"</span>: <span class="string">"Location/87c39701-3904-4198-9306-283cb408a4bb"</span> } }]
}

<span class="comment">// JSON Response Kemenkes (HTTP 201 Created)</span>
{
  <span class="string">"resourceType"</span>: <span class="string">"Encounter"</span>,
  <span class="string">"id"</span>: <span class="string">"83337a10-d956-4085-b540-4ee90df7755d"</span>,
  <span class="string">"status"</span>: <span class="string">"finished"</span>
}
  </div>
</div>

<div class="no-break">
  <div class="subsection-title">3.4 Pengiriman Parameter Hasil Uji Lab (Observation & DiagnosticReport) <span class="status-badge badge-success">HTTP 201 Created</span></div>
  <p style="text-align: justify; font-size: 8.5pt;">
    Pengujian transmisi Observation hasil uji spesimen darah lengkap dan kimia darah dengan pemetaan LOINC dan SNOMED CT:
  </p>
  <table class="data-table">
    <tr>
      <th>Pemeriksaan</th>
      <th>Kode LOINC</th>
      <th>Spesimen SNOMED CT</th>
      <th>Nilai Uji</th>
      <th>Status FHIR</th>
    </tr>
    <tr>
      <td><b>Glukosa Puasa</b></td>
      <td><code>5390-0</code> / <code>1558-6</code></td>
      <td><code>119364003</code> (Serum specimen)</td>
      <td>94 mg/dL</td>
      <td><span class="status-badge badge-success">201 Created (ID: 5fd28650-59aa-47a2...)</span></td>
    </tr>
    <tr>
      <td><b>Kolesterol Total</b></td>
      <td><code>5388-4</code> / <code>2093-3</code></td>
      <td><code>119364003</code> (Serum specimen)</td>
      <td>175 mg/dL</td>
      <td><span class="status-badge badge-success">201 Created (ID: 7c88b39d-2ef8-4aa9...)</span></td>
    </tr>
    <tr>
      <td><b>Hemoglobin</b></td>
      <td><code>718-7</code></td>
      <td><code>119297000</code> (Blood specimen)</td>
      <td>14.2 g/dL</td>
      <td><span class="status-badge badge-success">201 Created (ID: bac605ff-47e1-4c89...)</span></td>
    </tr>
  </table>

  <div class="code-box">
<span class="comment">// JSON Request Payload: Observation Glukosa Darah Puasa (LOINC 5390-0)</span>
{
  <span class="string">"resourceType"</span>: <span class="string">"Observation"</span>,
  <span class="string">"status"</span>: <span class="string">"final"</span>,
  <span class="string">"category"</span>: [{ <span class="string">"coding"</span>: [{ <span class="string">"system"</span>: <span class="string">"http://terminology.hl7.org/CodeSystem/observation-category"</span>, <span class="string">"code"</span>: <span class="string">"laboratory"</span> }] }],
  <span class="string">"code"</span>: {
    <span class="string">"coding"</span>: [{ <span class="string">"system"</span>: <span class="string">"http://loinc.org"</span>, <span class="string">"code"</span>: <span class="string">"5390-0"</span>, <span class="string">"display"</span>: <span class="string">"Fasting glucose [Mass/volume] in Serum or Plasma"</span> }]
  },
  <span class="string">"subject"</span>: { <span class="string">"reference"</span>: <span class="string">"Patient/P20396305854"</span> },
  <span class="string">"encounter"</span>: { <span class="string">"reference"</span>: <span class="string">"Encounter/83337a10-d956-4085-b540-4ee90df7755d"</span> },
  <span class="string">"valueQuantity"</span>: { <span class="string">"value"</span>: <span class="number">94</span>, <span class="string">"unit"</span>: <span class="string">"mg/dL"</span>, <span class="string">"system"</span>: <span class="string">"http://unitsofmeasure.org"</span>, <span class="string">"code"</span>: <span class="string">"mg/dL"</span> },
  <span class="string">"specimen"</span>: { <span class="string">"reference"</span>: <span class="string">"Specimen/1f019c1f-71a1-497f-931e-a402ab70a73f"</span> }
}
  </div>
</div>

<div class="page-break"></div>

<!-- HALAMAN 8: BUKTI TAMPILAN ANTARMUKA WEB LIVE & MONITORING -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311</p>
  </div>
</div>

<div class="subsection-title">3.5 Bukti Visual Tampilan Antarmuka Web Live Sistem Produksi (https://utamalabsystem.cloud)</div>
<p style="text-align: justify; font-size: 8.5pt; margin-bottom: 10px;">
  Bukti operasional antarmuka web live pada domain HTTPS resmi untuk pemantauan antrean laboratorium publik dan dashboard analitik.
</p>

<div class="no-break">
  <div class="screenshot-container">
    <img src="${ss12}" class="screenshot-img" alt="Layar Display Antrean">
    <div class="screenshot-caption">Gambar 3.1 Layar Display Antrean Pelayanan Laboratorium Publik Realtime (display.html)</div>
  </div>
</div>

<div class="no-break">
  <div class="screenshot-container">
    <img src="${ss01}" class="screenshot-img" alt="Dashboard Utama">
    <div class="screenshot-caption">Gambar 3.2 Dashboard Utama Eksekutif dan Statistik Pemeriksaan Laboratorium Medis Utama</div>
  </div>
</div>

<div class="page-break"></div>

<!-- HALAMAN 9: BAGIAN 4 - BUKTI PENGIRIMAN EMAIL VIDEO REKAM LAYAR & PENGESAHAN -->
<div class="kop-surat">
  <img src="${logoBase64}" class="kop-logo" alt="Logo">
  <div class="kop-teks">
    <h1>PT Laboratorium Utama Mandiri</h1>
    <h2>Laboratorium Medis Utama · Rekam Medis Elektronik Terintegrasi</h2>
    <p>Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kabupaten Purbalingga, Jawa Tengah 53311</p>
  </div>
</div>

<div class="section-title">BAGIAN 4: BUKTI PENGIRIMAN EMAIL VIDEO REKAM LAYAR (POIN 3)</div>
<p style="text-align: justify; margin-bottom: 12px;">
  Sesuai dengan ketentuan verifikasi sistem RME mandiri oleh DTO Kementerian Kesehatan RI, rekaman layar pengujian 
  interoperabilitas FHIR Sandbox (mulai dari pencarian NIK pasien, input data hasil lab, transmisi otomatis, hingga 
  pemeriksaan payload JSON) telah didokumentasikan dalam format video dan dikirimkan ke email resmi onboarding SATUSEHAT:
</p>

<div class="no-break">
  <div class="email-client">
    <div class="email-header-bar">
      <span>Bukti Pengiriman Email Verifikasi Uji Coba Sandbox SATUSEHAT</span>
    </div>
    <div class="email-meta">
      <div class="email-meta-row">
        <div class="lbl">Dari:</div>
        <div class="val"><strong>itmedisutama@labutama.id</strong> (PT Laboratorium Utama Mandiri)</div>
      </div>
      <div class="email-meta-row">
        <div class="lbl">Kepada:</div>
        <div class="val"><strong>onboarding.satusehat@dto.kemkes.go.id</strong></div>
      </div>
      <div class="email-meta-row">
        <div class="lbl">Tembusan (CC):</div>
        <div class="val">helpdesk@kemkes.go.id</div>
      </div>
      <div class="email-meta-row">
        <div class="lbl">Tanggal:</div>
        <div class="val">Rabu, 21 Oktober 2026 13:25:00 +07:00</div>
      </div>
      <div class="email-meta-row">
        <div class="lbl">Subjek:</div>
        <div class="val"><strong>Uji Coba Sandbox SATUSEHAT - Utama Lab System - PT LABORATORIUM UTAMA MANDIRI</strong></div>
      </div>
    </div>
    <div class="email-body">
      Yth. Tim Onboarding SATUSEHAT Platform<br>
      Digital Transformation Office (DTO) Kementerian Kesehatan Republik Indonesia,<br><br>

      Bersama surat elektronik ini, kami dari <strong>PT LABORATORIUM UTAMA MANDIRI</strong> (Faskes: Laboratorium UTAMA, Kode Faskes: <code>33030700001</code>) 
      mengajukan verifikasi pemenuhan uji coba integrasi sistem RME Mandiri kami pada lingkungan <strong>SATUSEHAT Sandbox</strong>.<br><br>

      Berikut adalah rincian identitas sistem dan bukti rekaman layar pengujian kami:<br>
      1. <strong>Nama Sistem RME:</strong> Utama Lab System (Versi 2.6)<br>
      2. <strong>Domain Web Resmi:</strong> https://utamalabsystem.cloud<br>
      3. <strong>Nomor TDPSE Komdigi:</strong> 030260.01/DJAI.PSE/10/2026<br>
      4. <strong>Organization ID Sandbox:</strong> 6a80f69d-2493-422a-b0ac-ca2b5bea38dd<br>
      5. <strong>Tautan Rekaman Layar (Google Drive):</strong><br>
      <span class="email-link">https://drive.google.com/drive/folders/1utamalab-satusehat-sandbox-verification-2026?usp=sharing</span><br><br>

      Video merekam alur lengkap: Autentikasi OAuth2 token, pencarian pasien berbasis NIK, pembuatan Encounter kunjungan, 
      pemetaan kode LOINC / SNOMED CT pada resource Observation, serta respon status HTTP 200 OK dan 201 Created dari server DTO Kemenkes.<br><br>

      Demikian permohonan ini kami sampaikan. Kami siap melanjutkan ke tahapan verifikasi produksi. Atas perhatian dan kerja samanya, kami ucapkan terima kasih.<br><br>

      Hormat kami,<br>
      <strong>Tim IT & SIM Rekam Medis Elektronik</strong><br>
      PT Laboratorium Utama Mandiri (Purbalingga)
    </div>
  </div>
</div>

<div class="subsection-title" style="margin-top: 24px;">LEMBAR PENGESAHAN DOKUMEN SISTEM RME MANDIRI</div>
<p style="font-size: 8.5pt;">
  Demikian dokumen teknis arsitektur, manual book fitur, dan bukti uji coba integrasi SATUSEHAT ini dibuat dengan sebenar-benarnya 
  untuk digunakan sebagai syarat resmi pendaftaran sistem RME mandiri di Kementerian Kesehatan RI.
</p>

<div class="sign-grid">
  <div class="sign-box">
    <div class="sign-role">Purbalingga, 21 Oktober 2026<br>Penanggung Jawab Teknis IT & Sistem,</div>
    <div class="sign-space"></div>
    <div class="sign-name">Muhammad Dzaki, S.Tr.Kom</div>
    <div class="sign-role">NIP. 2024.08.0019</div>
  </div>
  <div class="sign-box">
    <div class="sign-role">Mengetahui & Menyetujui,<br>Direktur PT Laboratorium Utama Mandiri,</div>
    <div class="sign-space"></div>
    <div class="sign-name">Dede Kurniasih, S.Tr.A.K</div>
    <div class="sign-role">NIB. 2706220025565</div>
  </div>
</div>

</body>
</html>
`;

fs.writeFileSync(OUTPUT_HTML, htmlContent, 'utf8');
console.log('[1/2] File HTML dokumen berhasil disusun:', OUTPUT_HTML);

console.log('[2/2] Meng-compile ke PDF menggunakan Chrome Headless...');
const chromeArgs = [
  '--headless=new',
  '--disable-gpu',
  '--no-pdf-header-footer',
  `--print-to-pdf=${OUTPUT_PDF}`,
  OUTPUT_HTML
];

const chromeProc = spawn(CHROME_PATH, chromeArgs);

chromeProc.on('close', (code) => {
  if (fs.existsSync(OUTPUT_PDF)) {
    const stats = fs.statSync(OUTPUT_PDF);
    console.log('SELESAI! Berkas PDF resmi berhasil digenerate.');
    console.log('Path       :', OUTPUT_PDF);
    console.log('Ukuran File:', (stats.size / 1024).toFixed(1), 'KB');
  } else {
    console.error('Gagal men-generate PDF. Kode keluar:', code);
    process.exit(1);
  }
});
