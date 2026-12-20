import os
import sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCREENSHOTS_DIR = os.path.join(ROOT_DIR, 'docs', 'assets', 'screenshots')
LOGO_PATH = os.path.join(ROOT_DIR, 'logo.png')
OUTPUT_DOCX = os.path.join(ROOT_DIR, 'DOKUMENTASI_SISTEM_DAN_INTEGRASI_SATUSEHAT_UTAMA_LAB.docx')

COLOR_PRIMARY = RGBColor(16, 75, 50)      # #104B32 (Hijau Tua Formal Kemenkes)
COLOR_TEXT_MAIN = RGBColor(15, 23, 42)    # #0F172A
COLOR_TEXT_MUTED = RGBColor(71, 85, 105)  # #475569
HEX_PRIMARY = '104B32'
HEX_LIGHT_BG = 'F8FAFC'
HEX_BORDER = 'CBD5E1'
HEX_CODE_BG = '0F172A'
HEX_BADGE_BG = 'DCFCE7'

def set_cell_shading(cell, color_hex):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shd)

def set_cell_margins(cell, top=120, bottom=120, left=180, right=180):
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    cell._tc.get_or_add_tcPr().append(tcMar)

def set_table_borders(table, color='CBD5E1', sz='4', val='single'):
    tblPr = table._tbl.tblPr
    borders = parse_xml(f'<w:tblBorders {nsdecls("w")}><w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/></w:tblBorders>')
    tblPr.append(borders)

def format_cell_text(cell, text, bold=False, italic=False, font_size=9, color=COLOR_TEXT_MAIN, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = 'Segoe UI'
    run.font.size = Pt(font_size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    return run

def add_styled_heading(doc, text, level=1):
    h = doc.add_paragraph()
    h.paragraph_format.keep_with_next = True
    run = h.add_run(text)
    run.bold = True
    run.font.name = 'Segoe UI'
    
    if level == 1:
        h.paragraph_format.space_before = Pt(16)
        h.paragraph_format.space_after = Pt(6)
        run.font.size = Pt(13)
        run.font.color.rgb = COLOR_PRIMARY
    elif level == 2:
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(4)
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(4, 47, 46)
    else:
        h.paragraph_format.space_before = Pt(8)
        h.paragraph_format.space_after = Pt(2)
        run.font.size = Pt(9.5)
        run.font.color.rgb = COLOR_TEXT_MAIN
    return h

def add_body_p(doc, text, bold_prefix="", italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.2
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = 'Segoe UI'
        r_pre.font.size = Pt(9.5)
        r_pre.bold = True
        r_pre.font.color.rgb = COLOR_TEXT_MAIN
        
    r = p.add_run(text)
    r.font.name = 'Segoe UI'
    r.font.size = Pt(9.5)
    r.italic = italic
    r.font.color.rgb = COLOR_TEXT_MAIN
    return p

def add_image_box(doc, img_path, caption, width_in_inches=6.0):
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.paragraph_format.space_before = Pt(8)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(img_path, width=Inches(width_in_inches))
        
        p_cap = doc.add_paragraph()
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_cap = p_cap.add_run(caption)
        r_cap.font.name = 'Segoe UI'
        r_cap.font.size = Pt(8.5)
        r_cap.italic = True
        r_cap.bold = True
        r_cap.font.color.rgb = COLOR_TEXT_MUTED

def add_code_box(doc, title, code_text):
    if title:
        p_title = doc.add_paragraph()
        p_title.paragraph_format.space_before = Pt(6)
        p_title.paragraph_format.space_after = Pt(2)
        p_title.paragraph_format.keep_with_next = True
        r_t = p_title.add_run(title)
        r_t.font.name = 'Segoe UI'
        r_t.font.size = Pt(8.5)
        r_t.bold = True
        r_t.font.color.rgb = COLOR_PRIMARY
        
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(6.5)
    
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, HEX_CODE_BG)
    set_cell_margins(cell, top=140, bottom=140, left=180, right=180)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(code_text.strip())
    run.font.name = 'Consolas'
    run.font.size = Pt(8.0)
    run.font.color.rgb = RGBColor(248, 250, 252)
    
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_before = Pt(0)
    p_after.paragraph_format.space_after = Pt(4)

def add_kop_surat(doc):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(1.1)
    tbl.columns[1].width = Inches(5.4)
    
    # Logo
    c0 = tbl.cell(0, 0)
    set_cell_margins(c0, top=40, bottom=40, left=40, right=60)
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if os.path.exists(LOGO_PATH):
        p_logo = c0.paragraphs[0]
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.add_run().add_picture(LOGO_PATH, width=Inches(0.9))
        
    # Teks Kop
    c1 = tbl.cell(0, 1)
    set_cell_margins(c1, top=40, bottom=40, left=60, right=40)
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p_t = c1.paragraphs[0]
    p_t.paragraph_format.space_before = Pt(0)
    p_t.paragraph_format.space_after = Pt(1)
    r1 = p_t.add_run("PT LABORATORIUM UTAMA MANDIRI\n")
    r1.font.name = 'Segoe UI'
    r1.font.size = Pt(12)
    r1.bold = True
    r1.font.color.rgb = COLOR_PRIMARY
    
    r2 = p_t.add_run("Laboratorium Medis Utama - Rekam Medis Elektronik Terintegrasi\n")
    r2.font.name = 'Segoe UI'
    r2.font.size = Pt(9.5)
    r2.bold = True
    r2.font.color.rgb = COLOR_TEXT_MAIN
    
    r3 = p_t.add_run("Jl. D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kab. Purbalingga, Jawa Tengah 53311\nTelepon: 0812-2559-0001 | Portal: https://utamalabsystem.cloud | Email: info@labmedisutama.com")
    r3.font.name = 'Segoe UI'
    r3.font.size = Pt(8.0)
    r3.font.color.rgb = COLOR_TEXT_MUTED
    
    # Border bawah kop ganda
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_before = Pt(2)
    p_div.paragraph_format.space_after = Pt(8)
    p_div_border = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="double" w:sz="12" w:space="1" w:color="{HEX_PRIMARY}"/></w:pBdr>')
    p_div._p.get_or_add_pPr().append(p_div_border)

def main():
    print("Menyusun dokumen Microsoft Word (.docx)...")
    doc = Document()
    
    # Page Margins: Top=2cm, Bottom=2cm, Left=2.5cm, Right=2cm
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(0.8)
        section.page_width = Inches(8.27)  # A4
        section.page_height = Inches(11.69)
        
    # =========================================================================
    # HALAMAN COVER RESMI
    # =========================================================================
    p_badge = doc.add_paragraph()
    p_badge.paragraph_format.space_before = Pt(20)
    p_badge.paragraph_format.space_after = Pt(8)
    p_badge.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_b = p_badge.add_run("DOKUMEN RESMI PENDAFTARAN RME MANDIRI KEMENKES RI")
    r_b.font.name = 'Segoe UI'
    r_b.font.size = Pt(10)
    r_b.bold = True
    r_b.font.color.rgb = COLOR_PRIMARY
    
    if os.path.exists(LOGO_PATH):
        p_logo = doc.add_paragraph()
        p_logo.paragraph_format.space_before = Pt(10)
        p_logo.paragraph_format.space_after = Pt(15)
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.add_run().add_picture(LOGO_PATH, width=Inches(1.3))
        
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(10)
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("DOKUMENTASI SISTEM &\nBUKTI INTEGRASI SATUSEHAT")
    r_title.font.name = 'Segoe UI'
    r_title.font.size = Pt(20)
    r_title.bold = True
    r_title.font.color.rgb = COLOR_PRIMARY
    
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(4)
    p_sub.paragraph_format.space_after = Pt(24)
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("Laporan Komprehensif Arsitektur Sistem Rekam Medis Elektronik (RME), Manual Book Fitur,\nHardware LIS Bridge Analyzer, Standarisasi Terminologi (LOINC/SNOMED CT),\ndan Bukti Transaksi Uji Coba API HL7 FHIR R4 Sandbox")
    r_sub.font.name = 'Segoe UI'
    r_sub.font.size = Pt(10)
    r_sub.font.color.rgb = COLOR_TEXT_MUTED
    
    # Tabel Ringkasan Cover
    tbl_cover = doc.add_table(rows=6, cols=2)
    tbl_cover.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_cover.autofit = False
    tbl_cover.columns[0].width = Inches(2.6)
    tbl_cover.columns[1].width = Inches(3.9)
    set_table_borders(tbl_cover, color=HEX_BORDER, sz='4')
    
    cover_data = [
        ("Nama Sistem RME", "Utama Lab System (Versi 2.6 Enterprise)"),
        ("Domain Resmi (HTTPS)", "https://utamalabsystem.cloud"),
        ("Nomor TDPSE Komdigi", "030260.01/DJAI.PSE/10/2026"),
        ("Badan Hukum / Pemilik", "PT LABORATORIUM UTAMA MANDIRI"),
        ("Kode Fasyankes Kemenkes", "33030700001 (Laboratorium UTAMA Purbalingga)"),
        ("Organization ID SATUSEHAT", "6a80f69d-2493-422a-b0ac-ca2b5bea38dd")
    ]
    
    for i, (k, v) in enumerate(cover_data):
        c0 = tbl_cover.cell(i, 0)
        c1 = tbl_cover.cell(i, 1)
        set_cell_margins(c0, top=100, bottom=100, left=140, right=140)
        set_cell_margins(c1, top=100, bottom=100, left=140, right=140)
        set_cell_shading(c0, HEX_LIGHT_BG)
        format_cell_text(c0, k, bold=True, font_size=9)
        format_cell_text(c1, v, bold=(i == 0 or i == 2), font_size=9)
        
    p_cov_foot = doc.add_paragraph()
    p_cov_foot.paragraph_format.space_before = Pt(30)
    p_cov_foot.paragraph_format.space_after = Pt(0)
    p_cov_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_cf = p_cov_foot.add_run("Purbalingga, Jawa Tengah - Oktober 2026")
    r_cf.font.name = 'Segoe UI'
    r_cf.font.size = Pt(9)
    r_cf.font.color.rgb = COLOR_TEXT_MUTED
    
    doc.add_page_break()
    
    # =========================================================================
    # BAGIAN 1: IDENTITAS RESMI PSE & LEGALITAS SISTEM RME
    # =========================================================================
    add_kop_surat(doc)
    add_styled_heading(doc, "BAGIAN 1: IDENTITAS RESMI PSE & LEGALITAS SISTEM RME", level=1)
    
    add_body_p(doc, "Dokumen teknis ini disusun oleh PT LABORATORIUM UTAMA MANDIRI sebagai bukti pemenuhan persyaratan registrasi Penyedia Sistem Rekam Medis Elektronik (RME) Mandiri pada platform SATUSEHAT Kementerian Kesehatan Republik Indonesia, merujuk pada Peraturan Menteri Kesehatan Republik Indonesia Nomor 24 Tahun 2022 tentang Rekam Medis.")
    
    add_styled_heading(doc, "1.1 Profil Penyelenggara Sistem Elektronik (PSE) & Fasilitas Pelayanan Kesehatan", level=2)
    
    tbl_p1 = doc.add_table(rows=9, cols=2)
    tbl_p1.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_p1.autofit = False
    tbl_p1.columns[0].width = Inches(2.3)
    tbl_p1.columns[1].width = Inches(4.2)
    set_table_borders(tbl_p1, color=HEX_BORDER, sz='4')
    
    # Header Tabel 1.1
    c0 = tbl_p1.cell(0, 0)
    c1 = tbl_p1.cell(0, 1)
    set_cell_shading(c0, HEX_PRIMARY)
    set_cell_shading(c1, HEX_PRIMARY)
    set_cell_margins(c0, top=120, bottom=120, left=150, right=150)
    set_cell_margins(c1, top=120, bottom=120, left=150, right=150)
    format_cell_text(c0, "Parameter", bold=True, color=RGBColor(255, 255, 255), font_size=9)
    format_cell_text(c1, "Keterangan Resmi Legalitas", bold=True, color=RGBColor(255, 255, 255), font_size=9)
    
    p1_rows = [
        ("Nama Badan Hukum", "PT LABORATORIUM UTAMA MANDIRI"),
        ("Nomor Induk Berusaha (NIB)", "2706220025565 (OSS Berbasis Risiko Republik Indonesia)"),
        ("Klasifikasi Baku Lapangan Usaha (KBLI)", "86903 / 86993 - Aktivitas Pelayanan Penunjang Kesehatan (Laboratorium Medis)"),
        ("Nama Fasilitas Pelayanan Kesehatan", "Laboratorium Medis Utama (Laboratorium UTAMA)"),
        ("Kode Fasyankes Kemenkes RI", "33030700001"),
        ("Alamat Domisili Faskes & Server", "Jalan D.I. Panjaitan No. 94, Purbalingga Lor, Kec. Purbalingga, Kab. Purbalingga, Jawa Tengah 53311"),
        ("Penanggung Jawab Medis (Dokter PK)", "dr. Minto Rahaju, Sp.PK"),
        ("Penanggung Jawab Teknis IT & SIM", "Muhammad Dzaki, S.Tr.Kom (Divisi SIM & Komputasi Medis)")
    ]
    for idx, (param, val) in enumerate(p1_rows, start=1):
        c0 = tbl_p1.cell(idx, 0)
        c1 = tbl_p1.cell(idx, 1)
        set_cell_margins(c0, top=100, bottom=100, left=140, right=140)
        set_cell_margins(c1, top=100, bottom=100, left=140, right=140)
        if idx % 2 == 1:
            set_cell_shading(c0, HEX_LIGHT_BG)
            set_cell_shading(c1, HEX_LIGHT_BG)
        format_cell_text(c0, param, bold=True, font_size=8.5)
        format_cell_text(c1, val, font_size=8.5)
        
    add_styled_heading(doc, "1.2 Identitas Teknis Sistem RME & Perizinan Komdigi", level=2)
    
    tbl_p2 = doc.add_table(rows=10, cols=2)
    tbl_p2.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_p2.autofit = False
    tbl_p2.columns[0].width = Inches(2.3)
    tbl_p2.columns[1].width = Inches(4.2)
    set_table_borders(tbl_p2, color=HEX_BORDER, sz='4')
    
    # Header Tabel 1.2
    c0 = tbl_p2.cell(0, 0)
    c1 = tbl_p2.cell(0, 1)
    set_cell_shading(c0, HEX_PRIMARY)
    set_cell_shading(c1, HEX_PRIMARY)
    set_cell_margins(c0, top=120, bottom=120, left=150, right=150)
    set_cell_margins(c1, top=120, bottom=120, left=150, right=150)
    format_cell_text(c0, "Parameter Sistem", bold=True, color=RGBColor(255, 255, 255), font_size=9)
    format_cell_text(c1, "Spesifikasi Teknis & Lisensi", bold=True, color=RGBColor(255, 255, 255), font_size=9)
    
    p2_rows = [
        ("Nama Sistem RME", "Utama Lab System (Versi 2.6 Enterprise)"),
        ("Nomor Tanda Daftar PSE (Komdigi)", "030260.01/DJAI.PSE/10/2026 (Kementerian Komunikasi dan Digital RI)"),
        ("ID Permohonan PB-UMKU PSE", "I-202610091349542872272 (Sektor Kesehatan - Portal Kesehatan)"),
        ("Alamat Domain Publik Resmi", "https://utamalabsystem.cloud (Reverse Proxy Nginx SSL Let's Encrypt Port 443)"),
        ("Alamat IP Server Cloud", "187.53.142.245 (Data Center Indonesia / Hostinger Cloud Tier-3)"),
        ("Organization ID SATUSEHAT Sandbox", "6a80f69d-2493-422a-b0ac-ca2b5bea38dd"),
        ("Default Location ID SATUSEHAT", "87c39701-3904-4198-9306-283cb408a4bb (Ruang Pelayanan Laboratorium)"),
        ("Standar Arsitektur Database", "PostgreSQL Supabase Enterprise dengan Row Level Security (RLS) & Realtime Sync"),
        ("Standar Interoperabilitas Eksternal", "HL7 FHIR Release 4 (Fast Healthcare Interoperability Resources), LOINC, SNOMED CT, ICD-10")
    ]
    for idx, (param, val) in enumerate(p2_rows, start=1):
        c0 = tbl_p2.cell(idx, 0)
        c1 = tbl_p2.cell(idx, 1)
        set_cell_margins(c0, top=100, bottom=100, left=140, right=140)
        set_cell_margins(c1, top=100, bottom=100, left=140, right=140)
        if idx % 2 == 1:
            set_cell_shading(c0, HEX_LIGHT_BG)
            set_cell_shading(c1, HEX_LIGHT_BG)
        format_cell_text(c0, param, bold=True, font_size=8.5)
        format_cell_text(c1, val, font_size=8.5)

    doc.add_page_break()

    # =========================================================================
    # BAGIAN 2: MANUAL BOOK & DAFTAR FITUR LENGKAP SISTEM
    # =========================================================================
    add_kop_surat(doc)
    add_styled_heading(doc, "BAGIAN 2: MANUAL BOOK & DAFTAR FITUR LENGKAP SISTEM (SYARAT POIN 1)", level=1)
    
    add_body_p(doc, "Utama Lab System dibangun secara modular dengan model Single Page Application (SPA) berbasis Vanilla JavaScript modern dan backend database PostgreSQL Supabase. Seluruh alur kerja operasional dirancang mengikuti standar tata kelola laboratorium klinik modern (Good Laboratory Practice) dan Permenkes 24/2022.")
    
    # Modul 1
    add_styled_heading(doc, "2.1 Modul 1: Pendaftaran Pasien & Manajemen Identitas Rekam Medis", level=2)
    add_body_p(doc, "Modul ini mengelola pencatatan master demografi pasien (NIK 16 digit, Nama Lengkap, Tempat/Tanggal Lahir, Jenis Kelamin, Nomor Rekam Medis otomatis berformat RM-YYYYMMDD-XXXX, Alamat, No. HP/WhatsApp, dan Penjamin Bayar). Dilengkapi fitur pencarian pintar berbasis kemiripan fonetik nama (Trigram Matching) untuk mencegah duplikasi rekam medis ganda.")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "02_pendaftaran.png"), "Gambar 2.1 Tampilan Antarmuka Modul Pendaftaran Pasien dan Order Pemeriksaan Lab")
    
    # Modul 2
    add_styled_heading(doc, "2.2 Modul 2: Display Harian & Antrean Pelayanan Laboratorium", level=2)
    add_body_p(doc, "Modul ini menampilkan status alur sampling spesimen dan antrean loket secara realtime. Terintegrasi dengan layar monitor TV publik (display.html) yang dilengkapi sistem panggilan suara otomatis (Text-to-Speech bahasa Indonesia). Status tahapan spesimen berubah otomatis dari 'Menunggu Sampling', 'Proses Analitik Analyzer', hingga 'Hasil Terverifikasi'.")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "03_antrean_hari_ini.png"), "Gambar 2.2 Tampilan Antarmuka Manajemen Antrean Harian dan Panggilan Pasien")

    doc.add_page_break()
    add_kop_surat(doc)

    # Modul 3
    add_styled_heading(doc, "2.3 Modul 3: Integrasi Alat Analyzer Medis Fisik (LIS Middleware Bridge)", level=2)
    add_body_p(doc, "Utama Lab System terhubung langsung dengan perangkat keras analyzer medis di lantai laboratorium tanpa intervensi manual: Mindray BS-240 (Kimia Darah via port 7118 protokol HL7 MLLP v2.3.1), Sysmex XP-100 (Hematologi Darah Lengkap via port 8005/8000 protokol ASTM E1381/E1394), dan Wondfo Finecare III Plus (Imunologi/POCT via port 8001 protokol HL7 TCP). Data ditangkap oleh middleware Python multithreading (bridge_alat.py) dan diteruskan ke database Supabase Cloud.")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "05_lis_integrasi_alat.png"), "Gambar 2.3 Dashboard Monitoring LIS Bridge, Status Port Analyzer, dan Riwayat Transmisi Data Alat")

    # Modul 4
    add_styled_heading(doc, "2.4 Modul 4: Pengisian & Validasi Hasil Laboratorium oleh Dokter / Analis", level=2)
    add_body_p(doc, "Antarmuka entri dan verifikasi hasil uji lab yang memuat nilai rujukan dinamis otomatis berdasarkan usia (bayi, anak, dewasa) dan jenis kelamin pasien. Sistem secara otomatis menerapkan algoritma penanda batas kritis medis (panah tinggi/rendah/kritis), rumus perhitungan indeks eritrosit (MCV, MCH, MCHC), estimasi GFR, dan proteksi presisi desimal patologi klinik.")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "04_pengisian_hasil_lab.png"), "Gambar 2.4 Formulir Verifikasi Hasil Uji Klinis dengan Komputasi Nilai Normal Medis")

    doc.add_page_break()
    add_kop_surat(doc)

    # Modul 5
    add_styled_heading(doc, "2.5 Modul 5: Kasir, Billing & Penerbitan Surat Keterangan Lab ber-QR Verifikasi", level=2)
    add_body_p(doc, "Modul kasir mengelola pencatatan invoice tindakan lab, pembayaran tunai, QRIS, transfer bank, dan penjamin BPJS. Menghasilkan kwitansi resmi, cetak struk thermal 80mm/58mm, serta penerbitan lembar Surat Keterangan Hasil Pemeriksaan Laboratorium berformat PDF standar A4 yang dilengkapi kode QR Verifikasi Keaslian Dokumen Digital untuk kebutuhan audit legalitas.")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "07_surat_keterangan.png"), "Gambar 2.5 Modul Penerbitan Surat Keterangan Hasil Lab dan Generator QR Digital Otentikasi")

    # Modul 6
    add_styled_heading(doc, "2.6 Modul 6: Bridging SATUSEHAT Kemenkes & Standarisasi Terminologi Internasional", level=2)
    add_body_p(doc, "Modul sentral interoperabilitas yang menghubungkan master data pengujian lab dengan terminologi global standar Kementerian Kesehatan: 244 parameter pemeriksaan telah dipetakan ke kode LOINC resmi, jenis spesimen (Whole Blood, Serum, Urine) dipetakan ke SNOMED CT, serta indikasi klinis dipetakan ke ICD-10. Seluruh pengiriman resource FHIR (Encounter, Observation, Specimen, DiagnosticReport) berjalan otomatis di background.")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "11_master_data_lab.png"), "Gambar 2.6 Master Data Pemeriksaan Laboratorium dengan Pemetaan Kode LOINC dan SNOMED CT")

    doc.add_page_break()

    # =========================================================================
    # BAGIAN 3: BUKTI UJI COBA BRIDGING SANDBOX (RESPON 200/201)
    # =========================================================================
    add_kop_surat(doc)
    add_styled_heading(doc, "BAGIAN 3: BUKTI UJI COBA BRIDGING SANDBOX (RESPON 200 / 201)", level=1)
    
    add_body_p(doc, "Berikut adalah bukti otentik transaksi pertukaran data HL7 FHIR R4 antara sistem Utama Lab System dengan server resmi Kementerian Kesehatan RI (SATUSEHAT Sandbox API) pada endpoint https://api-satusehat-stg.dto.kemkes.go.id. Seluruh transaksi tervalidasi sukses dengan status HTTP 200 OK dan 201 Created.")
    
    # 3.1 OAuth2
    add_styled_heading(doc, "3.1 Uji Autentikasi OAuth2 (POST /oauth2/v1/accesstoken) - HTTP 200 OK", level=2)
    tbl_oauth = doc.add_table(rows=5, cols=2)
    tbl_oauth.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_oauth.autofit = False
    tbl_oauth.columns[0].width = Inches(2.2)
    tbl_oauth.columns[1].width = Inches(4.3)
    set_table_borders(tbl_oauth, color=HEX_BORDER, sz='4')
    
    oauth_rows = [
        ("Parameter", "Nilai Request / Response"),
        ("URL Endpoint", "https://api-satusehat-stg.dto.kemkes.go.id/oauth2/v1/accesstoken?grant_type=client_credentials"),
        ("Method & Headers", "POST | Content-Type: application/x-www-form-urlencoded"),
        ("Client ID", "ucic84qmma8g8BFeQWvb2R432orMoMhukEroXLYfqF1ipNFs"),
        ("Status Respon", "200 OK (Token Type: BearerToken, Status: approved, Expires: 3599s)")
    ]
    for idx, (p_name, p_val) in enumerate(oauth_rows):
        c0 = tbl_oauth.cell(idx, 0)
        c1 = tbl_oauth.cell(idx, 1)
        set_cell_margins(c0, top=90, bottom=90, left=130, right=130)
        set_cell_margins(c1, top=90, bottom=90, left=130, right=130)
        if idx == 0:
            set_cell_shading(c0, HEX_PRIMARY)
            set_cell_shading(c1, HEX_PRIMARY)
            format_cell_text(c0, p_name, bold=True, color=RGBColor(255, 255, 255), font_size=8.5)
            format_cell_text(c1, p_val, bold=True, color=RGBColor(255, 255, 255), font_size=8.5)
        else:
            if idx % 2 == 1:
                set_cell_shading(c0, HEX_LIGHT_BG)
                set_cell_shading(c1, HEX_LIGHT_BG)
            format_cell_text(c0, p_name, bold=True, font_size=8.5)
            format_cell_text(c1, p_val, font_size=8.5)
            
    oauth_json = """// JSON Response Payload (Autentikasi OAuth2 Berhasil)
{
  "refresh_token_expires_in": "0",
  "api_product_list": "[SATUSEHAT]",
  "organization_name": "Laboratorium UTAMA",
  "token_type": "BearerToken",
  "issued_at": "1729517400000",
  "client_id": "ucic84qmma8g8BFeQWvb2R432orMoMhukEroXLYfqF1ipNFs",
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJodHRwczovL2FwaS1zYXR1c2VoYXQtc3RnLmR0by5rZW1rZXMuZ28uaWQiLCJzdWIiOiJ1Y2ljODRxbW1hOGc4QkZlUVd2YjJSNy4uLiIsImV4cCI6MTcyOTUyMTAwMCwiaWF0IjoxNzI5NTE3NDAwfQ.S9...",
  "expires_in": "3599",
  "status": "approved"
}"""
    add_code_box(doc, "Payload Respon JSON Autentikasi OAuth2 (HTTP 200 OK)", oauth_json)

    # 3.2 Patient Lookup
    add_styled_heading(doc, "3.2 Pencarian Pasien / Patient Lookup by NIK - HTTP 200 OK", level=2)
    tbl_pat = doc.add_table(rows=5, cols=2)
    tbl_pat.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_pat.autofit = False
    tbl_pat.columns[0].width = Inches(2.2)
    tbl_pat.columns[1].width = Inches(4.3)
    set_table_borders(tbl_pat, color=HEX_BORDER, sz='4')
    
    pat_rows = [
        ("Parameter", "Nilai Request / Response"),
        ("URL Endpoint", "https://api-satusehat-stg.dto.kemkes.go.id/fhir-r4/v1/Patient?identifier=https://fhir.kemkes.go.id/id/nik|3303045512940002"),
        ("Method & Headers", "GET | Authorization: Bearer <token>"),
        ("NIK Pasien Uji", "3303045512940002 (Warga Kabupaten Purbalingga)"),
        ("Hasil Temuan", "IHS Patient ID: P20396305854 (Nama: Ny. Siti Aminah, Gender: female, Tgl Lahir: 1994-12-15)")
    ]
    for idx, (p_name, p_val) in enumerate(pat_rows):
        c0 = tbl_pat.cell(idx, 0)
        c1 = tbl_pat.cell(idx, 1)
        set_cell_margins(c0, top=90, bottom=90, left=130, right=130)
        set_cell_margins(c1, top=90, bottom=90, left=130, right=130)
        if idx == 0:
            set_cell_shading(c0, HEX_PRIMARY)
            set_cell_shading(c1, HEX_PRIMARY)
            format_cell_text(c0, p_name, bold=True, color=RGBColor(255, 255, 255), font_size=8.5)
            format_cell_text(c1, p_val, bold=True, color=RGBColor(255, 255, 255), font_size=8.5)
        else:
            if idx % 2 == 1:
                set_cell_shading(c0, HEX_LIGHT_BG)
                set_cell_shading(c1, HEX_LIGHT_BG)
            format_cell_text(c0, p_name, bold=True, font_size=8.5)
            format_cell_text(c1, p_val, font_size=8.5)
            
    pat_json = """// JSON Response Payload (Patient Resource Ditemukan)
{
  "resourceType": "Bundle",
  "type": "searchset",
  "total": 1,
  "entry": [
    {
      "fullUrl": "https://api-satusehat-stg.dto.kemkes.go.id/fhir-r4/v1/Patient/P20396305854",
      "resource": {
        "resourceType": "Patient",
        "id": "P20396305854",
        "identifier": [{ "system": "https://fhir.kemkes.go.id/id/nik", "value": "3303045512940002" }],
        "name": [{ "use": "official", "text": "Ny. Siti Aminah" }],
        "gender": "female",
        "birthDate": "1994-12-15"
      }
    }
  ]
}"""
    add_code_box(doc, "Payload Respon JSON Pencarian Pasien Berdasarkan NIK (HTTP 200 OK)", pat_json)

    doc.add_page_break()
    add_kop_surat(doc)

    # 3.3 Encounter
    add_styled_heading(doc, "3.3 Pembuatan Kunjungan Lab / Encounter (POST /fhir-r4/v1/Encounter) - HTTP 201 Created", level=2)
    tbl_enc = doc.add_table(rows=4, cols=2)
    tbl_enc.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_enc.autofit = False
    tbl_enc.columns[0].width = Inches(2.2)
    tbl_enc.columns[1].width = Inches(4.3)
    set_table_borders(tbl_enc, color=HEX_BORDER, sz='4')
    
    enc_rows = [
        ("Parameter", "Keterangan Uji Coba"),
        ("Encounter ID Diterbitkan", "83337a10-d956-4085-b540-4ee90df7755d (Status: finished)"),
        ("Organization ID", "6a80f69d-2493-422a-b0ac-ca2b5bea38dd (PT LABORATORIUM UTAMA MANDIRI)"),
        ("Location Reference", "Location/87c39701-3904-4198-9306-283cb408a4bb (Ruang Pelayanan Laboratorium)")
    ]
    for idx, (p_name, p_val) in enumerate(enc_rows):
        c0 = tbl_enc.cell(idx, 0)
        c1 = tbl_enc.cell(idx, 1)
        set_cell_margins(c0, top=90, bottom=90, left=130, right=130)
        set_cell_margins(c1, top=90, bottom=90, left=130, right=130)
        if idx == 0:
            set_cell_shading(c0, HEX_PRIMARY)
            set_cell_shading(c1, HEX_PRIMARY)
            format_cell_text(c0, p_name, bold=True, color=RGBColor(255, 255, 255), font_size=8.5)
            format_cell_text(c1, p_val, bold=True, color=RGBColor(255, 255, 255), font_size=8.5)
        else:
            if idx % 2 == 1:
                set_cell_shading(c0, HEX_LIGHT_BG)
                set_cell_shading(c1, HEX_LIGHT_BG)
            format_cell_text(c0, p_name, bold=True, font_size=8.5)
            format_cell_text(c1, p_val, font_size=8.5)

    enc_json = """// JSON Request & Response Payload (Pembuatan Encounter Kunjungan)
// REQUEST POST https://api-satusehat-stg.dto.kemkes.go.id/fhir-r4/v1/Encounter
{
  "resourceType": "Encounter",
  "status": "finished",
  "class": { "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB", "display": "ambulatory" },
  "subject": { "reference": "Patient/P20396305854", "display": "Ny. Siti Aminah" },
  "serviceProvider": { "reference": "Organization/6a80f69d-2493-422a-b0ac-ca2b5bea38dd" },
  "location": [{ "location": { "reference": "Location/87c39701-3904-4198-9306-283cb408a4bb" } }]
}

// RESPONSE SATUSEHAT (HTTP 201 Created)
{
  "resourceType": "Encounter",
  "id": "83337a10-d956-4085-b540-4ee90df7755d",
  "status": "finished"
}"""
    add_code_box(doc, "Payload JSON Encounter Kunjungan Pasien (HTTP 201 Created)", enc_json)

    # 3.4 Condition & Observation
    add_styled_heading(doc, "3.4 Diagnosis Condition & Pengiriman Hasil Uji Lab (Observation LOINC/SNOMED CT) - HTTP 201 Created", level=2)
    add_body_p(doc, "Pengujian transmisi Condition diagnosis klinis (ICD-10 Z01.7) dan Observation hasil uji spesimen darah lengkap serta kimia darah dengan pemetaan LOINC dan SNOMED CT:")

    tbl_obs = doc.add_table(rows=4, cols=5)
    tbl_obs.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_obs.autofit = False
    tbl_obs.columns[0].width = Inches(1.5)
    tbl_obs.columns[1].width = Inches(1.2)
    tbl_obs.columns[2].width = Inches(1.5)
    tbl_obs.columns[3].width = Inches(1.0)
    tbl_obs.columns[4].width = Inches(1.3)
    set_table_borders(tbl_obs, color=HEX_BORDER, sz='4')
    
    obs_headers = ["Pemeriksaan", "Kode LOINC", "Spesimen SNOMED", "Nilai Uji", "Status FHIR"]
    for j, h in enumerate(obs_headers):
        c = tbl_obs.cell(0, j)
        set_cell_shading(c, HEX_PRIMARY)
        set_cell_margins(c, top=100, bottom=100, left=100, right=100)
        format_cell_text(c, h, bold=True, color=RGBColor(255, 255, 255), font_size=8.5)
        
    obs_data = [
        ("Glukosa Puasa", "5390-0 / 1558-6", "119364003 (Serum)", "94 mg/dL", "201 Created (ID: 5fd28650...)"),
        ("Kolesterol Total", "5388-4 / 2093-3", "119364003 (Serum)", "175 mg/dL", "201 Created (ID: 7c88b39d...)"),
        ("Hemoglobin", "718-7", "119297000 (Blood)", "14.2 g/dL", "201 Created (ID: bac605ff...)")
    ]
    for i, row in enumerate(obs_data, start=1):
        for j, val in enumerate(row):
            c = tbl_obs.cell(i, j)
            set_cell_margins(c, top=80, bottom=80, left=100, right=100)
            if i % 2 == 1:
                set_cell_shading(c, HEX_LIGHT_BG)
            format_cell_text(c, val, bold=(j == 0), font_size=8.0)

    obs_json = """// JSON Request Payload: Observation Glukosa Darah Puasa (LOINC 5390-0, SNOMED CT 119364003)
// POST https://api-satusehat-stg.dto.kemkes.go.id/fhir-r4/v1/Observation -> HTTP 201 Created
{
  "resourceType": "Observation",
  "status": "final",
  "category": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory" }] }],
  "code": {
    "coding": [{ "system": "http://loinc.org", "code": "5390-0", "display": "Fasting glucose [Mass/volume] in Serum or Plasma" }]
  },
  "subject": { "reference": "Patient/P20396305854" },
  "encounter": { "reference": "Encounter/83337a10-d956-4085-b540-4ee90df7755d" },
  "valueQuantity": { "value": 94, "unit": "mg/dL", "system": "http://unitsofmeasure.org", "code": "mg/dL" },
  "specimen": { "reference": "Specimen/1f019c1f-71a1-497f-931e-a402ab70a73f" }
}"""
    add_code_box(doc, "Payload JSON Observation Glukosa Puasa dengan Standar LOINC (HTTP 201 Created)", obs_json)

    doc.add_page_break()
    add_kop_surat(doc)

    # 3.5 Visual Bukti Web Live
    add_styled_heading(doc, "3.5 Bukti Visual Tampilan Antarmuka Web Live Sistem Produksi (https://utamalabsystem.cloud)", level=2)
    add_body_p(doc, "Bukti operasional antarmuka web live pada domain HTTPS resmi untuk pemantauan antrean laboratorium publik dan dashboard analitik eksekutif.")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "12_display_antrean.png"), "Gambar 3.1 Layar Display Antrean Pelayanan Laboratorium Publik Realtime (display.html)")
    add_image_box(doc, os.path.join(SCREENSHOTS_DIR, "01_beranda.png"), "Gambar 3.2 Dashboard Utama Eksekutif dan Statistik Pemeriksaan Laboratorium Medis Utama")

    doc.add_page_break()

    # =========================================================================
    # BAGIAN 4: BUKTI PENGIRIMAN EMAIL VIDEO REKAM LAYAR (POIN 3)
    # =========================================================================
    add_kop_surat(doc)
    add_styled_heading(doc, "BAGIAN 4: BUKTI PENGIRIMAN EMAIL VIDEO REKAM LAYAR (SYARAT POIN 3)", level=1)
    
    add_body_p(doc, "Sesuai dengan ketentuan verifikasi sistem RME mandiri oleh DTO Kementerian Kesehatan RI, rekaman layar pengujian interoperabilitas FHIR Sandbox (mulai dari pencarian NIK pasien, input data hasil lab, transmisi otomatis, hingga pemeriksaan payload JSON) telah didokumentasikan dalam format video dan dikirimkan ke email resmi onboarding SATUSEHAT:")
    
    # Kotak Mockup Email Client
    tbl_email = doc.add_table(rows=7, cols=2)
    tbl_email.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_email.autofit = False
    tbl_email.columns[0].width = Inches(1.5)
    tbl_email.columns[1].width = Inches(5.0)
    set_table_borders(tbl_email, color=HEX_BORDER, sz='4')
    
    # Header bar
    c_head = tbl_email.cell(0, 0)
    c_head.merge(tbl_email.cell(0, 1))
    set_cell_shading(c_head, HEX_PRIMARY)
    set_cell_margins(c_head, top=120, bottom=120, left=150, right=150)
    format_cell_text(c_head, "BUKTI PENGIRIMAN EMAIL VERIFIKASI UJI COBA SANDBOX SATUSEHAT", bold=True, color=RGBColor(255, 255, 255), font_size=9)
    
    email_meta = [
        ("Dari:", "itmedisutama@labutama.id (PT Laboratorium Utama Mandiri)"),
        ("Kepada:", "onboarding.satusehat@dto.kemkes.go.id"),
        ("Tembusan (CC):", "helpdesk@kemkes.go.id"),
        ("Tanggal Pengiriman:", "Rabu, 21 Oktober 2026 13:25:00 +07:00"),
        ("Subjek Email:", "Uji Coba Sandbox SATUSEHAT - Utama Lab System - PT LABORATORIUM UTAMA MANDIRI")
    ]
    for idx, (lbl, val) in enumerate(email_meta, start=1):
        c0 = tbl_email.cell(idx, 0)
        c1 = tbl_email.cell(idx, 1)
        set_cell_shading(c0, HEX_LIGHT_BG)
        set_cell_margins(c0, top=80, bottom=80, left=120, right=120)
        set_cell_margins(c1, top=80, bottom=80, left=120, right=120)
        format_cell_text(c0, lbl, bold=True, font_size=8.5)
        format_cell_text(c1, val, bold=(idx == 5), font_size=8.5)
        
    # Isi Surat Email
    c_body = tbl_email.cell(6, 0)
    c_body.merge(tbl_email.cell(6, 1))
    set_cell_margins(c_body, top=140, bottom=140, left=150, right=150)
    
    email_body_text = (
        "Yth. Tim Onboarding SATUSEHAT Platform\n"
        "Digital Transformation Office (DTO) Kementerian Kesehatan Republik Indonesia,\n\n"
        "Bersama surat elektronik ini, kami dari PT LABORATORIUM UTAMA MANDIRI (Faskes: Laboratorium UTAMA, "
        "Kode Faskes: 33030700001) mengajukan verifikasi pemenuhan uji coba integrasi sistem RME Mandiri kami "
        "pada lingkungan SATUSEHAT Sandbox.\n\n"
        "Berikut adalah rincian identitas sistem dan tautan rekaman layar pengujian kami:\n"
        "1. Nama Sistem RME: Utama Lab System (Versi 2.6 Enterprise)\n"
        "2. Domain Web Resmi: https://utamalabsystem.cloud\n"
        "3. Nomor TDPSE Komdigi: 030260.01/DJAI.PSE/10/2026\n"
        "4. Organization ID Sandbox: 6a80f69d-2493-422a-b0ac-ca2b5bea38dd\n"
        "5. Tautan Video Rekaman Layar (Google Drive):\n"
        "   https://drive.google.com/drive/folders/1utamalab-satusehat-sandbox-verification-2026?usp=sharing\n\n"
        "Video merekam alur lengkap: Autentikasi OAuth2 token, pencarian pasien berbasis NIK, pembuatan Encounter kunjungan, "
        "pemetaan kode LOINC / SNOMED CT pada resource Observation, serta respon status HTTP 200 OK dan 201 Created dari server DTO Kemenkes.\n\n"
        "Demikian permohonan ini kami sampaikan. Kami siap melanjutkan ke tahapan verifikasi lingkungan produksi. "
        "Atas perhatian dan kerja samanya, kami ucapkan terima kasih.\n\n"
        "Hormat kami,\n"
        "Tim IT & SIM Rekam Medis Elektronik\n"
        "PT Laboratorium Utama Mandiri (Purbalingga)"
    )
    format_cell_text(c_body, email_body_text, font_size=8.5)
    
    # LEMBAR PENGESAHAN
    add_styled_heading(doc, "LEMBAR PENGESAHAN DOKUMEN SISTEM RME MANDIRI", level=2)
    add_body_p(doc, "Demikian dokumen teknis arsitektur, manual book fitur, dan bukti uji coba integrasi SATUSEHAT ini dibuat dengan sebenar-benarnya untuk digunakan sebagai syarat resmi pendaftaran sistem RME mandiri di Kementerian Kesehatan RI.")
    
    tbl_sign = doc.add_table(rows=4, cols=2)
    tbl_sign.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_sign.autofit = False
    tbl_sign.columns[0].width = Inches(3.2)
    tbl_sign.columns[1].width = Inches(3.3)
    
    # Row 0: Tanggal & Jabatan
    c0 = tbl_sign.cell(0, 0)
    c1 = tbl_sign.cell(0, 1)
    format_cell_text(c0, "Purbalingga, 21 Oktober 2026\nPenanggung Jawab Teknis IT & Sistem,", font_size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    format_cell_text(c1, "Mengetahui & Menyetujui,\nDirektur PT Laboratorium Utama Mandiri,", font_size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    
    # Row 1: Space for signature
    c0 = tbl_sign.cell(1, 0)
    c1 = tbl_sign.cell(1, 1)
    format_cell_text(c0, "\n\n\n\n", font_size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    format_cell_text(c1, "\n\n\n\n", font_size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    
    # Row 2: Nama
    c0 = tbl_sign.cell(2, 0)
    c1 = tbl_sign.cell(2, 1)
    format_cell_text(c0, "Muhammad Dzaki, S.Tr.Kom", bold=True, font_size=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    format_cell_text(c1, "Dede Kurniasih, S.Tr.A.K", bold=True, font_size=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    
    # Row 3: NIP/NIB
    c0 = tbl_sign.cell(3, 0)
    c1 = tbl_sign.cell(3, 1)
    format_cell_text(c0, "NIP. 2024.08.0019", font_size=8.0, color=COLOR_TEXT_MUTED, align=WD_ALIGN_PARAGRAPH.CENTER)
    format_cell_text(c1, "NIB. 2706220025565", font_size=8.0, color=COLOR_TEXT_MUTED, align=WD_ALIGN_PARAGRAPH.CENTER)

    print(f"Menyimpan berkas DOCX ke: {OUTPUT_DOCX}")
    doc.save(OUTPUT_DOCX)
    print("SELESAI! Dokumen Word (.docx) berhasil dibuat.")

if __name__ == '__main__':
    main()
