"""
=============================================================================
LIS BRIDGE SERVER - LABORATORIUM MEDIS UTAMA
=============================================================================
Server penghubung otomatis alat laboratorium medis ke sistem web klinik:
1. Mindray BS-240 : Port 7118 (HL7 MLLP)
2. Sysmex XP-100  : Port 5100 (ASTM E1381/E1394)
3. Local HTTP API : Port 7119 (Untuk sinkronisasi instan ke browser web)

Dijalankan di PC laboratorium tempat alat terhubung melalui kabel LAN/Serial.
=============================================================================
"""

import sys
import os
import math
import socket
import threading
import time
import csv
import json
import logging
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Pastikan folder bridge ada di path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from config import (
    HOST_MINDRAY,
    PORT_MINDRAY,
    HOST_SYSMEX,
    PORT_SYSMEX,
    PORT_SYSMEX_FALLBACK,
    HOST_WONDFO,
    PORT_WONDFO,
    HOST_LOCAL_API,
    PORT_LOCAL_API,
    LOG_DIR,
    CSV_LOG_FILE,
    WONDFO_CSV_FILE,
    JSON_BUFFER_FILE,
    HEARTBEAT_INTERVAL_SEC,
    IP_PC_LAB,
)
from db_adapter import get_adapter

# Setup Logging
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(os.path.join(LOG_DIR, "bridge_system.log"), encoding="utf-8")
    ]
)
logger = logging.getLogger("LIS_BRIDGE")

# Buffer memori hasil terakhir untuk API browser
BUFFER_HASIL = {}  # { sample_id: { "timestamp": ..., "alat": ..., "hasil": [...] } }
BUFFER_RIWAYAT = []

# Status listener
STATUS_LISTENER = {
    "mindray": {"port": PORT_MINDRAY, "status": "BERHENTI", "pesan_terakhir": None},
    "sysmex": {"port": PORT_SYSMEX, "status": "BERHENTI", "pesan_terakhir": None},
    "wondfo": {"port": PORT_WONDFO, "status": "BERHENTI", "pesan_terakhir": None},
    "api": {"port": PORT_LOCAL_API, "status": "BERHENTI"}
}


# ===========================================================================
# 1. PENCATATAN LOG KE CSV & FILE BUFFER
# ===========================================================================
def catat_ke_csv(sample_id: str, nama_pasien: str, alat: str, hasil_list: list):
    """Menyimpan setiap hasil yang diterima ke berkas CSV lokal untuk audit & cadangan"""
    file_ada = os.path.exists(CSV_LOG_FILE)
    waktu_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with open(CSV_LOG_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_ada:
                writer.writerow(["Waktu", "Alat", "Sample_ID", "Nama_Pasien", "Parameter", "Nilai", "Satuan", "Flag"])
            for h in hasil_list:
                writer.writerow([
                    waktu_str,
                    alat,
                    sample_id,
                    nama_pasien,
                    h.get("test_name", ""),
                    h.get("value", ""),
                    h.get("unit", ""),
                    h.get("flag", "")
                ])
    except Exception as e:
        logger.error(f"Gagal mencatat ke CSV log: {e}")


def catat_ke_wondfo_csv(sample_id: str, nama_pasien: str, hasil_list: list, sample_type: str = ""):
    """Menyimpan backup hasil pemeriksaan Wondfo III Plus ke CSV khusus wondfo_results.csv"""
    file_ada = os.path.exists(WONDFO_CSV_FILE)
    waktu_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with open(WONDFO_CSV_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_ada:
                writer.writerow(["Waktu", "Sample_ID", "Nama_Pasien", "Tipe_Sampel", "Parameter", "Nilai", "Satuan", "Rujukan", "Flag"])
            for h in hasil_list:
                writer.writerow([
                    waktu_str,
                    sample_id,
                    nama_pasien,
                    sample_type,
                    h.get("test_name", ""),
                    h.get("value", ""),
                    h.get("unit", ""),
                    h.get("ref_range", ""),
                    h.get("flag", "")
                ])
    except Exception as e:
        logger.error(f"Gagal mencatat ke wondfo_results.csv: {e}")


def perbarui_buffer(sample_id: str, nama_pasien: str, alat: str, hasil_list: list, raw_msg: str = "", metadata: dict = None):
    """Menyimpan ke buffer memori dan file JSON untuk respon instan browser"""
    waktu_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {
        "sample_id": sample_id,
        "nama_pasien": nama_pasien,
        "alat": alat,
        "waktu": waktu_str,
        "hasil": hasil_list,
        "raw_hl7": raw_msg or "",
        "metadata": metadata or {}
    }
    # Simpan di memori
    BUFFER_HASIL[str(sample_id)] = entry
    # Simpan juga pada potongan 4 digit terakhir
    if len(str(sample_id)) >= 4:
        BUFFER_HASIL[str(sample_id)[-4:]] = entry

    BUFFER_RIWAYAT.insert(0, entry)
    if len(BUFFER_RIWAYAT) > 50:
        BUFFER_RIWAYAT.pop()

    try:
        with open(JSON_BUFFER_FILE, "w", encoding="utf-8") as f:
            json.dump(BUFFER_RIWAYAT[:30], f, indent=2)
    except Exception as e:
        logger.error(f"Gagal memperbarui file buffer JSON: {e}")


def simpan_riwayat_ke_supabase(sample_id: str, nama_pasien: str, alat: str,
                                hasil_list: list, raw_msg: str = "",
                                status_mapping: str = "BELUM", no_rm: str = None):
    """Menyimpan riwayat sampel ke tabel lis_riwayat_sampel di Supabase"""
    try:
        adapter = get_adapter()
        if hasattr(adapter, 'insert_riwayat_sampel'):
            adapter.insert_riwayat_sampel({
                "sample_id": sample_id,
                "alat": alat,
                "nama_pasien": nama_pasien,
                "no_rm": no_rm,
                "status_mapping": status_mapping,
                "raw_data": raw_msg[:5000] if raw_msg else None,
                "hasil_json": hasil_list
            })
    except Exception as e:
        logger.warning(f"Gagal simpan riwayat sampel ke Supabase: {e}")


# ===========================================================================
# 2. LISTENER MINDRAY BS-240 (HL7 MLLP - PORT 7118)
# ===========================================================================
START_BLOCK = b"\x0b"
END_BLOCK   = b"\x1c\x0d"

def buat_hl7_ack(msh_segment: str) -> bytes:
    """Membuat respon HL7 ACK standar agar Mindray BS-240 mengetahui data sukses diterima"""
    try:
        fields = msh_segment.split("|")
        msh_control_id = fields[9] if len(fields) > 9 else "1"
        sending_app = fields[2] if len(fields) > 2 else "MINDRAY"
        now_str = datetime.now().strftime("%Y%m%d%H%M%S")
        ack_msg = (
            f"MSH|^~\\&|LMU_LIS|KLINIK|{sending_app}|BS240|{now_str}||ACK^R01|{msh_control_id}|P|2.3.1\r"
            f"MSA|AA|{msh_control_id}|Message accepted successfully\r"
        )
        return START_BLOCK + ack_msg.encode("latin-1") + END_BLOCK
    except Exception as e:
        logger.error(f"Gagal membuat HL7 ACK: {e}")

def bulatkan_spesial_mindray(val_float: float) -> str:
    """
    Logika pembulatan khusus Mindray BS-240:
    - Sisa desimal > 0.5 -> bulatkan ke atas (ceil)
    - Sisa desimal <= 0.5 -> bulatkan ke bawah (floor)
    """
    desimal = val_float - math.floor(val_float)
    return str(math.ceil(val_float)) if desimal > 0.500001 else str(math.floor(val_float))


def format_nilai_mindray(kode_atau_nama: str, raw_val) -> str:
    """
    Pemformatan nilai hasil pemeriksaan khusus Mindray BS-240:
    A. Bilangan Bulat (Pembulatan Khusus): GLU/Glue-G, TG, TC (Total Cholesterol)
       * HDL diproteksi agar TIDAK terpengaruh oleh kata kunci 'cholesterol'.
    B. Tepat 1 Angka Desimal: Urea / BUN
    C. Sesuai Aslinya / Maks 2 Desimal: HDL (HDL-C), Crea / Kreatinin
    """
    if raw_val is None:
        return ""
    val_str = str(raw_val).strip()
    if not val_str:
        return ""

    try:
        val_float = float(val_str.replace(",", "."))
    except (ValueError, TypeError):
        return val_str

    name_upper = str(kode_atau_nama or "").upper().strip()

    # 1. Parameter HDL: Wajib diproses terlebih dahulu agar TIDAK terpengaruh kata kunci 'CHOL'/'KOLESTEROL'
    if "HDL" in name_upper:
        parts = val_str.replace(",", ".").split(".")
        if len(parts) == 2 and len(parts[1]) > 2:
            return f"{val_float:.2f}"
        return val_str

    # 2. Parameter CREA / Kreatinin (Kategori C)
    if any(k in name_upper for k in ("CREA", "KREATININ")):
        parts = val_str.replace(",", ".").split(".")
        if len(parts) == 2 and len(parts[1]) > 2:
            return f"{val_float:.2f}"
        return val_str

    # 3. Parameter Urea / BUN (Kategori B: tepat 1 angka desimal)
    if any(k in name_upper for k in ("UREA", "UREUM", "BUN")):
        return f"{val_float:.1f}"

    # 4. Parameter Bilangan Bulat dengan Pembulatan Khusus (Kategori A)
    # Glukosa / GDS / GDP / GD2PP / Glue-G
    is_glu = any(k in name_upper for k in ("GLU", "GULA", "GDS", "GDP", "GD2PP"))
    # Trigliserida / TG
    is_tg = any(k in name_upper for k in ("TG", "TRIG"))
    # Total Cholesterol / TC (tanpa HDL & LDL)
    is_tc = ("TC" in name_upper) or (
        ("CHOL" in name_upper or "KOLESTEROL" in name_upper) and "HDL" not in name_upper and "LDL" not in name_upper
    )

    if is_glu or is_tg or is_tc:
        return bulatkan_spesial_mindray(val_float)

    # Default untuk parameter Mindray lainnya jika alat mengirim desimal panjang > 2
    parts = val_str.replace(",", ".").split(".")
    if len(parts) == 2 and len(parts[1]) > 2:
        return f"{val_float:.2f}"

    return val_str


def parse_hl7_message(raw_text: str):
    """Mengekstrak Sample ID dan parameter pemeriksaan dari pesan HL7 Mindray"""
    results = []
    sample_id = ""
    patient_name = ""
    patient_id = ""
    gender = ""
    age = ""
    order_date = ""
    msh_raw = ""

    for segment in raw_text.strip().split("\r"):
        if not segment:
            continue
        fields = segment.split("|")
        seg_type = fields[0]

        if seg_type == "MSH":
            msh_raw = segment
            if len(fields) > 7 and fields[7]:
                order_date = fields[7]

        elif seg_type == "PID":
            # PID-2 atau PID-3: sample ID / patient ID (No RM)
            if len(fields) > 3 and fields[3]:
                patient_id = fields[3].strip()
            if len(fields) > 2 and fields[2] and not sample_id:
                sample_id = fields[2].strip()
            if len(fields) > 5 and fields[5]:
                patient_name = fields[5].replace("^", " ").strip()
            if len(fields) > 7 and fields[7]:
                age = fields[7].strip()
            if len(fields) > 8 and fields[8]:
                gender = fields[8].strip()

        elif seg_type == "OBR":
            # Jika PID tidak berisi sample ID, cek OBR-2 atau OBR-3 (Placer/Filler Order Number)
            obr_sid = fields[3] if len(fields) > 3 and fields[3] else (fields[2] if len(fields) > 2 else "")
            if obr_sid:
                sample_id = obr_sid.strip()
            if len(fields) > 7 and fields[7]:
                order_date = fields[7].strip()

        elif seg_type == "OBX" and len(fields) > 5:
            # Pada Mindray BS-240, nama tes bisa berada di fields[4] jika fields[3] kosong,
            # atau berbentuk kode^nama di fields[3]
            f3 = fields[3].strip() if len(fields) > 3 else ""
            f4 = fields[4].strip() if len(fields) > 4 else ""
            test_info = f3 if f3 else f4

            test_code = test_info.split("^")[0].strip() if "^" in test_info else test_info.strip()
            test_desc = test_info.split("^")[1].strip() if ("^" in test_info and len(test_info.split("^")) > 1) else test_info.strip()

            # Normalisasi nama tes panjang ke kode standar jika test_code adalah deskripsi
            test_code_upper = test_code.upper()
            if "GLUCOSE" in test_code_upper or "GLUKOSA" in test_code_upper:
                derived_code = "GLU"
            elif "TRIGLYCERIDE" in test_code_upper or "TRIGLISERIDA" in test_code_upper:
                derived_code = "TG"
            elif "HDL" in test_code_upper:
                derived_code = "HDL-C"
            elif "LDL" in test_code_upper:
                derived_code = "LDL-C"
            elif "TOTAL CHOLESTEROL" in test_code_upper or "CHOLESTEROL" in test_code_upper or "KOLESTEROL" in test_code_upper:
                derived_code = "TC"
            elif "CREATININE" in test_code_upper or "KREATININ" in test_code_upper:
                derived_code = "CREA-S"
            elif "UREA" in test_code_upper or "UREUM" in test_code_upper:
                derived_code = "UREA"
            elif "URIC ACID" in test_code_upper or "ASAM URAT" in test_code_upper:
                derived_code = "UA"
            elif "ALANINE" in test_code_upper or "SGPT" in test_code_upper or "ALT" in test_code_upper:
                derived_code = "ALT"
            elif "ASPARTATE" in test_code_upper or "SGOT" in test_code_upper or "AST" in test_code_upper:
                derived_code = "AST"
            elif "ALBUMIN" in test_code_upper:
                derived_code = "ALB"
            elif "TOTAL PROTEIN" in test_code_upper:
                derived_code = "TP"
            elif "BILIRUBIN" in test_code_upper:
                derived_code = "TBIL"
            elif "ALKALINE PHOSPHATASE" in test_code_upper or "ALP" in test_code_upper:
                derived_code = "ALP"
            elif "GAMMA" in test_code_upper or "GGT" in test_code_upper:
                derived_code = "GGT"
            else:
                derived_code = test_code

            value = fields[5] if len(fields) > 5 else ""
            unit = fields[6] if len(fields) > 6 else ""
            ref_range = fields[7] if len(fields) > 7 else ""
            flag = fields[8] if len(fields) > 8 else ""
            if not flag or flag in ("", "-"):
                flag = "N"

            # Pemformatan dan pembulatan nilai khusus Mindray BS-240
            t_name = derived_code or test_code
            formatted_val = format_nilai_mindray(f"{t_name} {test_desc or test_info}", value.strip())

            if (derived_code or test_info) and value:
                results.append({
                    "test_name": t_name,
                    "test_desc": test_desc or test_info,
                    "value": formatted_val,
                    "unit": unit.strip(),
                    "ref_range": ref_range.strip(),
                    "flag": flag.strip()
                })

    meta = {
        "patient_id": patient_id,
        "gender": gender,
        "age": age,
        "order_date": order_date
    }
    return sample_id, patient_name, results, msh_raw, meta


def mindray_worker():
    """Thread server socket untuk Mindray BS-240"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server.bind((HOST_MINDRAY, PORT_MINDRAY))
        server.listen(5)
        STATUS_LISTENER["mindray"]["status"] = "AKTIF"
        logger.info(f"Listener Mindray BS-240 AKTIF mendengarkan pada port {PORT_MINDRAY}")
    except Exception as e:
        STATUS_LISTENER["mindray"]["status"] = f"ERROR: {e}"
        logger.error(f"Gagal mengikat port Mindray {PORT_MINDRAY}: {e}")
        return

    while True:
        try:
            client, addr = server.accept()
            logger.info(f"Koneksi masuk Mindray dari {addr}")
            buffer = b""

            while True:
                data = client.recv(4096)
                if not data:
                    break
                buffer += data

                # Cek batas blok HL7 MLLP
                if START_BLOCK in buffer and END_BLOCK in buffer:
                    start_idx = buffer.index(START_BLOCK) + 1
                    end_idx = buffer.index(END_BLOCK)
                    raw_msg = buffer[start_idx:end_idx].decode("latin-1", errors="replace")
                    buffer = buffer[end_idx + len(END_BLOCK):]

                    logger.info("Menerima paket HL7 dari Mindray BS-240.")
                    sample_id, patient_name, results, msh_raw, meta = parse_hl7_message(raw_msg)
                    logger.info(f"Sample ID: {sample_id}, Pasien: {patient_name}, Parameter: {len(results)}")

                    # Kirim respon ACK ke Mindray
                    ack = buat_hl7_ack(msh_raw)
                    client.sendall(ack)
                    logger.info("Respon HL7 ACK terkirim ke Mindray.")

                    if sample_id and results:
                        # 1. Catat ke log lokal
                        catat_ke_csv(sample_id, patient_name, "Mindray BS-240", results)
                        perbarui_buffer(sample_id, patient_name, "Mindray BS-240", results, raw_msg=raw_msg, metadata=meta)
                        STATUS_LISTENER["mindray"]["pesan_terakhir"] = f"Sample {sample_id} ({len(results)} item) - {datetime.now().strftime('%H:%M:%S')}"

                        # 2. Kirim ke Database (Supabase / MySQL)
                        status_map = "BELUM"
                        try:
                            adapter = get_adapter()
                            res = adapter.sync_hasil_alat(sample_id, results, "Mindray BS-240")
                            logger.info(f"Hasil sinkronisasi DB: {res.get('total_tersimpan', 0)} dari {len(results)} parameter tersimpan.")
                            if res.get('sukses'):
                                status_map = "TERPETAKAN" if res.get('total_tersimpan') == len(results) else "SEBAGIAN"
                        except Exception as eSync:
                            logger.error(f"Gagal sync ke database: {eSync}")

                        # 3. Simpan riwayat sampel ke Supabase
                        simpan_riwayat_ke_supabase(sample_id, patient_name, "MINDRAY_BS240", results, raw_msg=raw_msg, status_mapping=status_map)

            client.close()
        except Exception as e:
            logger.error(f"Error pada loop Mindray: {e}")
            time.sleep(1)


# ===========================================================================
# 3. LISTENER SYSMEX XP-100 (ASTM E1381/E1394 - PORT 5100 / 8000)
# ===========================================================================
ENQ = b"\x05"
ACK = b"\x06"
NAK = b"\x15"
EOT = b"\x04"
STX = b"\x02"
ETX = b"\x03"
ETB = b"\x17"

def parse_astm_records(raw_frames: list):
    """Mengekstrak hasil dari frame ASTM Sysmex XP-100"""
    results = []
    sample_id = ""
    patient_name = ""

    for line in raw_frames:
        if not line:
            continue
        line_clean = line.strip("\r\n\x02\x03\x17")
        parts = line_clean.split("|")
        rtype = parts[0].strip()
        # Jika rtype diawali digit frame (misal 1H, 2P, 3O, 4R)
        if len(rtype) > 1 and rtype[0].isdigit():
            rtype = rtype[1:]

        if rtype == "P" and len(parts) > 2:
            # Patient record: P|1||PatientID||LastName^FirstName
            pid = parts[3].strip() if len(parts) > 3 and parts[3].strip() else (parts[2].strip() if len(parts) > 2 else "")
            if not sample_id and pid:
                sample_id = pid
            if len(parts) > 5 and parts[5]:
                patient_name = parts[5].replace("^", " ").strip()

        elif rtype == "O" and len(parts) > 2:
            # Order record: O|1|SampleID||^^^TestList...
            sid = parts[2].strip() if parts[2].strip() else (parts[3].strip() if len(parts) > 3 else "")
            if sid:
                sample_id = sid

        elif rtype == "R" and len(parts) > 3:
            # Result record: R|1|^^^WBC|7.50|10*3/uL|...|N
            test_raw = parts[2].strip()
            raw_comps = [c.strip() for c in test_raw.split("^") if c.strip()]
            test_code = ""
            for comp in raw_comps:
                if any(c.isalpha() for c in comp):
                    test_code = comp
                    break
            if not test_code:
                test_code = test_raw.replace("^", "").strip()

            value = parts[3].strip() if len(parts) > 3 else ""
            unit = parts[4].strip() if len(parts) > 4 else ""
            ref_range = parts[5].strip() if len(parts) > 5 else ""
            flag = parts[6].strip() if len(parts) > 6 else ""
            if not flag or flag in ("", "-"):
                flag = "N"

            if test_code and value:
                results.append({
                    "test_name": test_code,
                    "value": value,
                    "unit": unit,
                    "ref_range": ref_range,
                    "flag": flag
                })

    return sample_id, patient_name, results


def sysmex_worker():
    """Thread server socket untuk Sysmex XP-100 dengan fallback otomatis jika port bentrok (WinError 10013)"""
    candidate_ports = [PORT_SYSMEX]
    for p in PORT_SYSMEX_FALLBACK:
        if p not in candidate_ports:
            candidate_ports.append(p)

    server = None
    active_port = None

    for port_try in candidate_ports:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((HOST_SYSMEX, port_try))
            s.listen(5)
            server = s
            active_port = port_try
            STATUS_LISTENER["sysmex"]["port"] = active_port
            STATUS_LISTENER["sysmex"]["status"] = "AKTIF"
            logger.info(f"Listener Sysmex XP-100 AKTIF mendengarkan pada port {active_port}")
            break
        except (OSError, socket.error) as err:
            logger.warning(f"Gagal mengikat port Sysmex {port_try} ({err}). Mencoba port cadangan...")
            try:
                s.close()
            except Exception:
                pass

    if not server:
        STATUS_LISTENER["sysmex"]["status"] = f"ERROR: Port Sysmex {candidate_ports} gagal diikat (WinError 10013 / bentrok)"
        logger.error(f"Listener Sysmex dinonaktifkan sementara karena semua port {candidate_ports} terblokir.")
        return

    while True:
        try:
            client, addr = server.accept()
            logger.info(f"Koneksi masuk Sysmex dari {addr}")
            frames = []

            while True:
                data = client.recv(2048)
                if not data:
                    break

                # Handshake ASTM ENQ
                if ENQ in data:
                    try:
                        client.sendall(ACK)
                    except Exception:
                        pass
                    frames = []
                    continue

                if EOT in data:
                    logger.info("Sesi ASTM Sysmex selesai (EOT). Mulai parsing data...")
                    try:
                        client.close()
                    except Exception:
                        pass
                    break

                # Data frame: STX ... ETX/ETB Checksum CR LF
                if STX in data:
                    try:
                        client.sendall(ACK)
                    except Exception:
                        pass

                    # Pecah jika ada beberapa frame STX dalam satu chunk TCP
                    raw_chunks = data.split(STX)
                    for chunk in raw_chunks:
                        if not chunk:
                            continue
                        content_bytes = chunk
                        for stop_byte in (ETX, ETB):
                            if stop_byte in content_bytes:
                                content_bytes = content_bytes.split(stop_byte)[0]
                        try:
                            line_str = content_bytes.decode("ascii", errors="replace").strip("\r\n")
                            if line_str and line_str[0].isdigit():
                                line_str = line_str[1:]
                            if line_str:
                                frames.append(line_str)
                                logger.info(f"Frame ASTM Sysmex: {line_str}")
                        except Exception as eFrame:
                            logger.error(f"Error parse frame ASTM Sysmex: {eFrame}")

            # Setelah EOT diterima atau socket selesai
            if frames:
                raw_astm = "\r\n".join(frames)
                sample_id, patient_name, results = parse_astm_records(frames)
                logger.info(f"Sysmex Sample ID: {sample_id}, Pasien: {patient_name}, Parameter: {len(results)}")

                if sample_id and results:
                    catat_ke_csv(sample_id, patient_name, "Sysmex XP-100", results)
                    perbarui_buffer(sample_id, patient_name, "Sysmex XP-100", results, raw_msg=raw_astm)
                    STATUS_LISTENER["sysmex"]["pesan_terakhir"] = f"Sample {sample_id} ({len(results)} item) - {datetime.now().strftime('%H:%M:%S')}"

                    status_map = "BELUM"
                    try:
                        adapter = get_adapter()
                        res = adapter.sync_hasil_alat(sample_id, results, "Sysmex XP-100")
                        logger.info(f"Hasil sinkronisasi DB Sysmex: {res.get('total_tersimpan', 0)} dari {len(results)} parameter tersimpan.")
                        if res.get('sukses'):
                            status_map = "TERPETAKAN" if res.get('total_tersimpan') == len(results) else "SEBAGIAN"
                    except Exception as eSync:
                        logger.error(f"Gagal sync ke database: {eSync}")

                    # Simpan riwayat sampel ke Supabase
                    simpan_riwayat_ke_supabase(sample_id, patient_name, "SYSMEX_XP100", results, raw_msg=raw_astm, status_mapping=status_map)

        except Exception as e:
            logger.error(f"Error pada loop Sysmex: {e}")
            time.sleep(1)


# ===========================================================================
# 4. LISTENER WONDFO III PLUS (HL7 MLLP - PORT 8001)
# ===========================================================================
def buat_wondfo_ack(msh_segment: str) -> bytes:
    """Membuat respon HL7 ACK standar untuk Wondfo III Plus"""
    try:
        fields = msh_segment.split("|")
        msh_control_id = fields[9] if len(fields) > 9 and fields[9] else "1"
        sending_app = fields[2] if len(fields) > 2 and fields[2] else "WONDFO"
        now_str = datetime.now().strftime("%Y%m%d%H%M%S")
        ack_msg = (
            f"MSH|^~\\&|LMU_LIS|KLINIK|{sending_app}|WONDFO|{now_str}||ACK^R01|{msh_control_id}|P|2.3.1\r"
            f"MSA|AA|{msh_control_id}|Message accepted successfully\r"
        )
        return START_BLOCK + ack_msg.encode("latin-1") + END_BLOCK
    except Exception as e:
        logger.error(f"Gagal membuat Wondfo HL7 ACK: {e}")
        return START_BLOCK + b"MSH|^~\\&|||||||ACK|1|P|2.3.1\rMSA|AA|1\r" + END_BLOCK


def parse_wondfo_hl7_message(raw_text: str):
    """
    Mengekstrak Sample ID dan parameter pemeriksaan dari paket HL7 Wondfo III Plus.
    OBR: fields[3] = sample_number / sample_id, fields[15] = sample_type
    OBX: fields[4] = test_name, fields[5] = result, fields[6] = unit, fields[7] = ref_range, fields[14] = test_time
    """
    results = []
    sample_id = ""
    patient_name = ""
    patient_id = ""
    gender = ""
    age = ""
    sample_type = ""
    test_time = ""
    msh_raw = ""

    segments = [s.strip() for s in raw_text.replace("\r\n", "\r").replace("\n", "\r").split("\r") if s.strip()]

    for segment in segments:
        fields = segment.split("|")
        seg_type = fields[0]

        if seg_type == "MSH":
            msh_raw = segment
            if len(fields) > 7 and fields[7]:
                test_time = fields[7].strip()

        elif seg_type == "PID":
            if len(fields) > 3 and fields[3]:
                patient_id = fields[3].strip()
            if len(fields) > 2 and fields[2] and not sample_id:
                sample_id = fields[2].strip()
            if len(fields) > 5 and fields[5]:
                patient_name = fields[5].replace("^", " ").strip()
            if len(fields) > 7 and fields[7]:
                age = fields[7].strip()
            if len(fields) > 8 and fields[8]:
                gender = fields[8].strip()

        elif seg_type == "OBR":
            # fields[3] = sample_number / sample_id
            if len(fields) > 3 and fields[3].strip():
                sample_id = fields[3].strip()
            elif len(fields) > 2 and fields[2].strip() and not sample_id:
                sample_id = fields[2].strip()

            # fields[15] = sample_type
            if len(fields) > 15 and fields[15].strip():
                sample_type = fields[15].strip()

            if len(fields) > 7 and fields[7].strip() and not test_time:
                test_time = fields[7].strip()

        elif seg_type == "OBX" and len(fields) > 5:
            # fields[4] = test_name (misal: 'MAU')
            raw_test_name = fields[4].strip() if len(fields) > 4 and fields[4].strip() else ""
            if not raw_test_name and len(fields) > 3:
                raw_test_name = fields[3].strip()

            test_code = raw_test_name.split("^")[0].strip() if "^" in raw_test_name else raw_test_name
            test_desc = raw_test_name.split("^")[1].strip() if ("^" in raw_test_name and len(raw_test_name.split("^")) > 1) else test_code

            # fields[5] = result (bersihkan tanda panah, catat flag H/L)
            raw_val = fields[5].strip() if len(fields) > 5 else ""
            flag = ""

            # Deteksi flag dari panah atau penanda H/L di raw_val
            if "↑" in raw_val or "▲" in raw_val or raw_val.endswith(" H") or raw_val.startswith("H "):
                flag = "H"
            elif "↓" in raw_val or "▼" in raw_val or raw_val.endswith(" L") or raw_val.startswith("L "):
                flag = "L"

            # Bersihkan nilai dari panah dan indikator
            clean_val = raw_val.replace("↑", "").replace("↓", "").replace("▲", "").replace("▼", "").strip()
            if clean_val.endswith(" H") or clean_val.endswith(" L"):
                clean_val = clean_val[:-2].strip()

            # fields[6] = unit
            unit = fields[6].strip() if len(fields) > 6 else ""

            # fields[7] = reference
            ref_range = fields[7].strip() if len(fields) > 7 else ""

            # fields[8] = abnormal flag jika belum terdeteksi dari raw_val
            if not flag and len(fields) > 8 and fields[8].strip():
                f8 = fields[8].strip()
                if f8 not in ("", "-"):
                    flag = f8

            # fields[14] = test_time
            if len(fields) > 14 and fields[14].strip():
                test_time = fields[14].strip()

            if not flag or flag in ("", "-"):
                flag = "N"

            # Normalisasi deskripsi untuk MAU
            if test_code.upper() in ("MAU", "MICROALBUMIN", "M-ALB"):
                test_desc = "Mikroalbumin Urin (MAU)"

            if (test_code or raw_test_name) and clean_val:
                results.append({
                    "test_name": test_code,
                    "test_desc": test_desc or test_code,
                    "value": clean_val,
                    "unit": unit,
                    "ref_range": ref_range,
                    "flag": flag
                })

    meta = {
        "patient_id": patient_id or sample_id,
        "gender": gender,
        "age": age,
        "sample_type": sample_type or "URINE",
        "test_time": test_time,
        "protokol": "HL7"
    }
    return sample_id, patient_name, results, msh_raw, meta


def wondfo_worker():
    """Thread server socket untuk Wondfo III Plus (Port 8001 - HL7 MLLP)"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server.bind((HOST_WONDFO, PORT_WONDFO))
        server.listen(5)
        STATUS_LISTENER["wondfo"]["status"] = "AKTIF"
        logger.info(f"Listener Wondfo III Plus AKTIF mendengarkan pada port {PORT_WONDFO}")
    except Exception as e:
        STATUS_LISTENER["wondfo"]["status"] = f"ERROR: {e}"
        logger.error(f"Gagal mengikat port Wondfo {PORT_WONDFO}: {e}")
        return

    while True:
        try:
            client, addr = server.accept()
            logger.info(f"Koneksi masuk Wondfo III Plus dari {addr}")
            buffer = b""

            while True:
                data = client.recv(4096)
                if not data:
                    break
                buffer += data

                # Cek batas blok HL7 MLLP (START = 0x0B, END = 0x1C + CR / LF / FS)
                while START_BLOCK in buffer:
                    start_idx = buffer.index(START_BLOCK) + 1
                    end_idx = -1
                    end_len = 0
                    if b"\x1c\r" in buffer:
                        end_idx = buffer.index(b"\x1c\r")
                        end_len = 2
                    elif b"\x1c\x0d" in buffer:
                        end_idx = buffer.index(b"\x1c\x0d")
                        end_len = 2
                    elif b"\x1c\n" in buffer:
                        end_idx = buffer.index(b"\x1c\n")
                        end_len = 2
                    elif b"\x1c" in buffer:
                        end_idx = buffer.index(b"\x1c")
                        end_len = 1

                    if end_idx == -1 or end_idx < start_idx:
                        break

                    raw_msg = buffer[start_idx:end_idx].decode("latin-1", errors="replace")
                    buffer = buffer[end_idx + end_len:]

                    logger.info("Menerima paket HL7 dari Wondfo III Plus.")
                    sample_id, patient_name, results, msh_raw, meta = parse_wondfo_hl7_message(raw_msg)
                    logger.info(f"Wondfo Sample ID: {sample_id}, Pasien: {patient_name}, Parameter: {len(results)}")

                    # Kirim respon ACK ke Wondfo jika ada MSH
                    if msh_raw:
                        ack = buat_wondfo_ack(msh_raw)
                        try:
                            client.sendall(ack)
                            logger.info("Respon HL7 ACK terkirim ke Wondfo.")
                        except Exception as eAck:
                            logger.error(f"Gagal kirim ACK ke Wondfo: {eAck}")

                    if sample_id and results:
                        # 1. Catat ke CSV log umum dan CSV khusus Wondfo
                        catat_ke_csv(sample_id, patient_name, "WONDFO_III_PLUS", results)
                        catat_ke_wondfo_csv(sample_id, patient_name, results, sample_type=meta.get("sample_type", ""))
                        perbarui_buffer(sample_id, patient_name, "WONDFO_III_PLUS", results, raw_msg=raw_msg, metadata=meta)
                        STATUS_LISTENER["wondfo"]["pesan_terakhir"] = f"Sample {sample_id} ({len(results)} item) - {datetime.now().strftime('%H:%M:%S')}"

                        # 2. Kirim ke Database (Supabase / MySQL)
                        status_map = "BELUM"
                        try:
                            adapter = get_adapter()
                            res = adapter.sync_hasil_alat(sample_id, results, "WONDFO_III_PLUS")
                            logger.info(f"Hasil sinkronisasi DB Wondfo: {res.get('total_tersimpan', 0)} dari {len(results)} parameter tersimpan.")
                            if res.get('sukses'):
                                status_map = "TERPETAKAN" if res.get('total_tersimpan') == len(results) else "SEBAGIAN"
                        except Exception as eSync:
                            logger.error(f"Gagal sync ke database Wondfo: {eSync}")

                        # 3. Simpan riwayat sampel ke Supabase
                        simpan_riwayat_ke_supabase(sample_id, patient_name, "WONDFO_III_PLUS", results, raw_msg=raw_msg, status_mapping=status_map)

            client.close()
        except Exception as e:
            logger.error(f"Error pada loop Wondfo: {e}")
            time.sleep(1)


# ===========================================================================
# 4B. HELPER DIRECT SILENT PRINTING BARCODE KE BLUEPRINT ECO 80 / 80LABEL
# ===========================================================================
try:
    import win32print
    import win32ui
    import win32con
    from PIL import Image, ImageDraw, ImageFont, ImageWin
    PYWIN32_PRINT_AVAILABLE = True
except ImportError:
    PYWIN32_PRINT_AVAILABLE = False

CODE128_PATTERNS = [
    '212222','222122','222221','121223','121322','131222','122213','122312','132212','221213',
    '221312','231212','112232','122132','122231','113222','123122','123221','223211','221132',
    '221231','213212','223112','312131','311222','321122','321221','312212','322112','322211',
    '212123','212321','232121','111323','131123','131321','112313','132113','132311','211313',
    '231113','231311','112133','112331','132131','113123','113321','133121','313121','211331',
    '231131','213113','213311','213131','311123','311321','331121','312113','312311','332111',
    '314111','221411','431111','111224','111422','121124','121421','141122','141221','112214',
    '112412','122114','122411','142112','142211','241211','221114','413111','241112','134111',
    '111242','121142','121241','114212','124112','124211','411212','421112','421211','212141',
    '214121','412121','111143','111341','131141','114113','114311','411113','411311','113141',
    '114131','311141','411131','211412','211214','211232','2331112'
]

def format_no_lab_standar(raw_no_lab):
    """Format nomor barcode standar: YYMM + 4 digit nomor urut lab (contoh: 26090028)"""
    if not raw_no_lab:
        return "00000000"
    import re
    s = str(raw_no_lab).strip()
    if re.match(r"^\d{8}$", s):
        return s
    m = re.match(r"LAB-(\d{2,4})-(\d+)", s, re.IGNORECASE)
    if m:
        yy = m.group(1)[-2:]
        mm = datetime.now().strftime("%m")
        seq = m.group(2).zfill(4)
        return f"{yy}{mm}{seq}"
    return s

def encode_code128(text):
    """Enkoder pola biner Code 128 (Subset C untuk angka genap, Subset B untuk alfanumerik)"""
    text = str(text).strip()
    if not text:
        text = "00000000"
    is_num = text.isdigit() and len(text) % 2 == 0
    codes = []
    if is_num:
        codes.append(105)
        for i in range(0, len(text), 2):
            codes.append(int(text[i:i+2]))
    else:
        codes.append(104)
        for ch in text:
            codes.append(ord(ch) - 32)
    check = codes[0]
    for i, c in enumerate(codes[1:], 1):
        check = (check + c * i) % 103
    codes.append(check)
    codes.append(106)
    return "".join(CODE128_PATTERNS[c] for c in codes)

def get_printer_font(size, bold=True):
    """Mengambil font TrueType Windows (Arial Bold) atau fallback ke default"""
    windir = os.environ.get("WINDIR", "C:\\Windows")
    font_file = "arialbd.ttf" if bold else "arial.ttf"
    path = os.path.join(windir, "Fonts", font_file)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def buat_image_label_barcode(no_lab, nama_pasien, info_sub, spesimen, sub_info=""):
    """
    Merender bitmap 1-bit crisp monochrome label stiker tabung 50mm x 30mm (384x224 px @ 203 DPI)
    Tata letak:
    - Kiri: no_lab tegak (rotasi 90 derajat)
    - Kanan: spesimen tegak (rotasi 90 derajat, e.g. HEMATOLOGI / KIMIA)
    - Tengah: Barcode 1D Code 128 + Nama Pasien + Gender/Umur + Tes Satuan
    """
    w_canvas = 384
    h_canvas = 224
    img = Image.new("RGB", (w_canvas, h_canvas), "white")
    draw = ImageDraw.Draw(img)

    id_standar = format_no_lab_standar(no_lab)

    # 1. Kiri Vertikal: ID Barcode / No Lab
    font_id = get_printer_font(18, bold=True)
    bbox_id = draw.textbbox((0, 0), str(id_standar), font=font_id)
    tw_id, th_id = bbox_id[2] - bbox_id[0] + 4, bbox_id[3] - bbox_id[1] + 4
    img_id = Image.new("RGB", (tw_id, th_id), "white")
    d_id = ImageDraw.Draw(img_id)
    d_id.text((2, 2), str(id_standar), font=font_id, fill="black")
    rot_id = img_id.rotate(90, expand=True)
    y_id = max(0, (h_canvas - rot_id.height) // 2)
    img.paste(rot_id, (16, y_id))

    # 2. Kanan Vertikal: Departemen / Spesimen Medis
    spesimen_str = str(spesimen or "KIMIA").upper().strip()
    font_sp = get_printer_font(18, bold=True)
    bbox_sp = draw.textbbox((0, 0), spesimen_str, font=font_sp)
    tw_sp, th_sp = bbox_sp[2] - bbox_sp[0] + 4, bbox_sp[3] - bbox_sp[1] + 4
    img_sp = Image.new("RGB", (tw_sp, th_sp), "white")
    d_sp = ImageDraw.Draw(img_sp)
    d_sp.text((2, 2), spesimen_str, font=font_sp, fill="black")
    rot_sp = img_sp.rotate(90, expand=True)
    y_sp = max(0, (h_canvas - rot_sp.height) // 2)
    x_sp = max(0, w_canvas - rot_sp.width - 4)
    img.paste(rot_sp, (x_sp, y_sp))

    # 3. Tengah Atas: Barcode 1D Code 128
    pattern = encode_code128(id_standar)
    total_modules = sum(int(ch) for ch in pattern)
    mod_w = 2 if total_modules * 3 > 280 else 3
    bc_w = total_modules * mod_w
    bc_h = 88 if not sub_info else 75
    bc_x = 48 + max(0, (w_canvas - 48 - (w_canvas - x_sp) - bc_w) // 2)
    bc_y = 8

    cur_x = bc_x
    is_bar = True
    for ch in pattern:
        w_bar = int(ch) * mod_w
        if is_bar:
            draw.rectangle([cur_x, bc_y, cur_x + w_bar - 1, bc_y + bc_h], fill="black")
        cur_x += w_bar
        is_bar = not is_bar

    # Batas horizontal area tengah
    cx_min = 48
    cx_max = x_sp
    avail_w = max(10, cx_max - cx_min)

    # 4. Tengah Tengah: Nama Pasien (Auto-fit & Truncate jika panjang)
    font_nama = get_printer_font(20, bold=True)
    nama_str = str(nama_pasien or "").strip()
    bbox_n = draw.textbbox((0, 0), nama_str, font=font_nama)
    if (bbox_n[2] - bbox_n[0]) > avail_w:
        font_nama = get_printer_font(17, bold=True)
        bbox_n = draw.textbbox((0, 0), nama_str, font=font_nama)
        if (bbox_n[2] - bbox_n[0]) > avail_w:
            while len(nama_str) > 4 and (draw.textbbox((0, 0), nama_str + "..", font=font_nama)[2] - draw.textbbox((0, 0), nama_str + "..", font=font_nama)[0]) > avail_w:
                nama_str = nama_str[:-1]
            nama_str = nama_str + ".."
            bbox_n = draw.textbbox((0, 0), nama_str, font=font_nama)

    nama_w = bbox_n[2] - bbox_n[0]
    nama_x = cx_min + (avail_w - nama_w) // 2
    nama_y = bc_y + bc_h + 8
    draw.text((nama_x, nama_y), nama_str, font=font_nama, fill="black")

    # 5. Tengah Bawah: Info Gender & Umur
    sub_y = nama_y + 24
    if info_sub:
        font_sub = get_printer_font(17, bold=True)
        sub_str = str(info_sub).strip()
        bbox_sub = draw.textbbox((0, 0), sub_str, font=font_sub)
        sub_w = bbox_sub[2] - bbox_sub[0]
        sub_x = cx_min + (avail_w - sub_w) // 2
        draw.text((sub_x, sub_y), sub_str, font=font_sub, fill="black")

    # 6. Baris Tambahan Opsional: Nama Pemeriksaan Satuan
    if sub_info:
        font_test = get_printer_font(15, bold=True)
        test_str = str(sub_info).strip()
        bbox_t = draw.textbbox((0, 0), test_str, font=font_test)
        test_w = bbox_t[2] - bbox_t[0]
        test_x = cx_min + (avail_w - test_w) // 2
        test_y = (sub_y + 22) if info_sub else sub_y
        draw.text((test_x, test_y), test_str, font=font_test, fill="black")

    return img

def cari_printer_label(nama_preferensi=None):
    """Mencari printer thermal Blueprint ECO 80 / 80Label di daftar printer Windows"""
    try:
        import win32print
        semua_printer = [p[2] for p in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS)]
        if nama_preferensi:
            for p in semua_printer:
                if nama_preferensi.lower() in p.lower():
                    return p
        for p in semua_printer:
            if "80label" in p.lower():
                return p
        for p in semua_printer:
            if "blueprint" in p.lower():
                return p
        return win32print.GetDefaultPrinter()
    except Exception as e:
        logger.error(f"Error mencari printer label Windows: {e}")
        return None

def cetak_ke_printer_windows(images, printer_name=None):
    """Mencetak langsung dokumen GDI ke driver Windows tanpa memunculkan dialog print"""
    if not PYWIN32_PRINT_AVAILABLE:
        raise RuntimeError("Modul pywin32 atau Pillow belum terpasang di Python LIS Bridge")
    target_printer = cari_printer_label(printer_name)
    if not target_printer:
        raise RuntimeError("Printer label thermal tidak terdeteksi di Windows")

    hDC = win32ui.CreateDC()
    hDC.CreatePrinterDC(target_printer)
    hDC.StartDoc("Stiker_Barcode_Lab")
    try:
        for img in images:
            hDC.StartPage()
            dib = ImageWin.Dib(img)
            # Rata kiri pada lebar kertas fisik 50mm
            dib.draw(hDC.GetHandleOutput(), (0, 0, img.width, img.height))
            hDC.EndPage()
    finally:
        hDC.EndDoc()
        hDC.DeleteDC()
    return target_printer

def cetak_ke_printer_socket(items, ip, port=9100):
    """Mencetak langsung ke printer network thermal via RAW socket port 9100 (TSPL)"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(4.0)
    s.connect((ip, int(port)))
    try:
        for it in items:
            no_lab = format_no_lab_standar(it.get("no_lab", ""))
            nama = str(it.get("nama_pasien", "")).replace('"', '')
            sub = str(it.get("info_sub", "")).replace('"', '')
            sp = str(it.get("spesimen", "KIMIA")).replace('"', '').upper()
            sub_info = str(it.get("sub_info", "")).replace('"', '')

            tspl_lines = [
                "SIZE 50 mm, 30 mm",
                "GAP 2 mm, 0 mm",
                "DIRECTION 1",
                "CLS",
                f'TEXT 24,20,"2",90,1,1,"{no_lab}"',
                f'BARCODE 60,15,"128",75,0,0,2,2,"{no_lab}"',
                f'TEXT 60,95,"3",0,1,1,"{nama}"',
                f'TEXT 60,125,"2",0,1,1,"{sub}"'
            ]
            if sub_info:
                tspl_lines.append(f'TEXT 60,150,"2",0,1,1,"{sub_info}"')
            tspl_lines.append(f'TEXT 365,20,"2",90,1,1,"{sp}"')
            tspl_lines.append("PRINT 1,1\r\n")
            cmd = "\r\n".join(tspl_lines)
            s.sendall(cmd.encode("latin-1", errors="replace"))
    finally:
        s.close()
    return f"{ip}:{port}"

def cetak_barcode_thermal(payload):
    """Orkestrator pencetakan label barcode thermal dari payload API"""
    labels_req = payload.get("labels")
    if not labels_req:
        no_lab = payload.get("no_lab", "")
        nama = payload.get("nama_pasien") or payload.get("nama", "")
        sub = payload.get("info_sub") or payload.get("infoPasien") or payload.get("infoBaris2", "")
        sp_raw = payload.get("spesimen", ["KIMIA"])
        if isinstance(sp_raw, str):
            sp_raw = [sp_raw]
        elif not isinstance(sp_raw, list):
            sp_raw = ["KIMIA"]
        if not sp_raw:
            sp_raw = ["KIMIA"]
        labels_req = []
        for sp in sp_raw:
            labels_req.append({
                "no_lab": no_lab,
                "nama_pasien": nama,
                "info_sub": sub,
                "spesimen": sp,
                "sub_info": payload.get("sub_info", "")
            })

    printer_ip = payload.get("printer_ip")
    if printer_ip:
        target = cetak_ke_printer_socket(labels_req, printer_ip, payload.get("printer_port", 9100))
        return {
            "sukses": True,
            "pesan": "Label berhasil dicetak langsung",
            "printer": target,
            "total_label": len(labels_req)
        }
    else:
        images = []
        for it in labels_req:
            img = buat_image_label_barcode(
                no_lab=it.get("no_lab") or it.get("idBarcode") or "",
                nama_pasien=it.get("nama_pasien") or it.get("namaPasien") or it.get("nama") or "",
                info_sub=it.get("info_sub") or it.get("infoPasien") or it.get("infoBaris2") or "",
                spesimen=it.get("spesimen") or it.get("labelKanan") or "KIMIA",
                sub_info=it.get("sub_info") or it.get("subInfo") or ""
            )
            images.append(img)

        target = cetak_ke_printer_windows(images, payload.get("printer_name"))
        return {
            "sukses": True,
            "pesan": "Label berhasil dicetak langsung",
            "printer": target,
            "total_label": len(images)
        }


# ===========================================================================
# 5. LOCAL REST API SERVER (PORT 7119)
# ===========================================================================
# Whitelist origin resmi untuk Local REST API (mencegah CSRF / penyalahgunaan CORS)
ALLOWED_ORIGINS = {
    "https://utamalabsystem.cloud",
    "https://www.utamalabsystem.cloud",
    "http://localhost:5100",
    "http://127.0.0.1:5100",
}


class LocalApiHandler(BaseHTTPRequestHandler):
    def _apply_cors_headers(self):
        origin = (self.headers.get("Origin") or "").rstrip("/")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _send_json(self, data: dict, status_code: int = 200):
        try:
            payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._apply_cors_headers()
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        except Exception as eSend:
            logger.error(f"Error kirim JSON response: {eSend}")

    def do_OPTIONS(self):
        # Tangani preflight OPTIONS request sesuai whitelist origin & PNA
        origin = (self.headers.get("Origin") or "").rstrip("/")
        if origin and origin not in ALLOWED_ORIGINS:
            self.send_response(403)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self._apply_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        # 1. Health check status di semua variasi endpoint
        if path in ("/", "/status", "/api/status", "/ping", "/api/ping"):
            total_tests = sum(len(x.get("hasil", [])) for x in BUFFER_RIWAYAT)
            last_time = BUFFER_RIWAYAT[0].get("waktu", "-") if BUFFER_RIWAYAT else "-"
            wondfo_aktif = STATUS_LISTENER.get("wondfo", {}).get("status") == "AKTIF"
            self._send_json({
                "sukses": True,
                "status": "online",
                "bridge": "standby",
                "pesan": "LIS Bridge siap menerima data",
                "alat": ["Mindray BS-240", "Sysmex XP-100", "Wondfo III Plus"],
                "waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "listener": STATUS_LISTENER,
                "port_8001": wondfo_aktif,
                "wondfo_siap": wondfo_aktif,
                "total_buffer": len(BUFFER_RIWAYAT),
                "total_samples": len(BUFFER_RIWAYAT),
                "total_tests": total_tests,
                "last_sample_time": last_time
            }, 200)
            return

        # 2. Ambil hasil berdasarkan nomor barcode / no_lab
        if path == "/api/hasil":
            no_lab = params.get("no_lab", [None])[0]
            if not no_lab:
                self._send_json({"sukses": False, "pesan": "Parameter 'no_lab' wajib diisi"}, 400)
                return

            sid = str(no_lab).strip()
            found = BUFFER_HASIL.get(sid)
            if not found:
                import re
                m = re.search(r"(\d{1,8})$", sid)
                if m:
                    digits = m.group(1)
                    stripped = digits.lstrip('0') or '0'
                    padded4 = digits[-4:].zfill(4)
                    found = (BUFFER_HASIL.get(digits) or 
                             BUFFER_HASIL.get(stripped) or 
                             BUFFER_HASIL.get(padded4))
            if not found:
                for k, v in BUFFER_HASIL.items():
                    k_str = str(k).strip()
                    if k_str and (k_str == sid or k_str.lstrip('0') == sid.lstrip('0')):
                        found = v
                        break
                    if k_str and (sid.endswith(k_str) or (len(k_str) >= 2 and k_str in sid)):
                        found = v
                        break

            if found:
                self._send_json({"sukses": True, "data": found})
            else:
                self._send_json({
                    "sukses": False,
                    "pesan": f"Belum ada data masuk dari alat untuk nomor {sid}"
                }, 404)
            return

        # 3. Ambil hasil sampel paling baru (untuk auto-refresh instan web)
        if path == "/api/terbaru":
            terbaru = BUFFER_RIWAYAT[0] if BUFFER_RIWAYAT else None
            self._send_json({
                "sukses": True,
                "data": terbaru
            })
            return

        # 4. Ambil daftar hasil terakhir
        if path == "/api/terakhir":
            self._send_json({
                "sukses": True,
                "data": BUFFER_RIWAYAT[:30]
            })
            return

        # 5. Ambil riwayat sampel dari database Supabase
        if path == "/api/riwayat":
            try:
                limit = int(params.get("limit", ["100"])[0])
                if limit < 1 or limit > 500:
                    raise ValueError("limit out of range")
            except (ValueError, TypeError):
                self._send_json({"sukses": False, "pesan": "Parameter 'limit' harus berupa angka 1-500"}, 400)
                return
            try:
                adapter = get_adapter()
                if hasattr(adapter, 'ambil_riwayat_sampel'):
                    data = adapter.ambil_riwayat_sampel(limit=limit)
                    self._send_json({"sukses": True, "data": data})
                else:
                    self._send_json({"sukses": True, "data": BUFFER_RIWAYAT[:limit]})
            except Exception as e:
                logger.error(f"Error ambil riwayat dari Supabase: {e}")
                self._send_json({"sukses": True, "data": BUFFER_RIWAYAT[:limit]})
            return

        # 6. Endpoint SATUSEHAT: Cek Status / Config
        if path in ("/api/satusehat/config", "/api/satusehat/status"):
            try:
                from bridge import satusehat_bridge
                cfg = satusehat_bridge.muat_config()
                has_secret = bool(cfg.get("client_secret"))
                c_id = cfg.get("client_id", "")
                masked_id = (c_id[:8] + "..." + c_id[-4:]) if len(c_id) > 12 else (c_id or "")
                self._send_json({
                    "sukses": True,
                    "environment": cfg.get("environment", "SANDBOX"),
                    "organization_id": cfg.get("organization_id", ""),
                    "client_id": masked_id,
                    "has_secret": has_secret,
                    "configured": bool(c_id and has_secret)
                })
            except Exception as e:
                logger.error(f"Error pada /api/satusehat/config (GET): {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat memuat konfigurasi SATUSEHAT"}, 500)
            return

        # 7. Endpoint SATUSEHAT: Cari Pasien by NIK
        if path == "/api/satusehat/pasien":
            nik = params.get("nik", [None])[0]
            if not nik:
                self._send_json({"sukses": False, "pesan": "Parameter 'nik' wajib diisi"}, 400)
                return
            try:
                from bridge import satusehat_bridge
                res = satusehat_bridge.cari_pasien_nik(nik)
                self._send_json({"sukses": True, "data": res})
            except Exception as e:
                logger.error(f"Error pada /api/satusehat/pasien: {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat mencari data pasien SATUSEHAT"}, 500)
            return

        # 8. Endpoint SATUSEHAT: Cari Nakes by NIK
        if path == "/api/satusehat/nakes":
            nik = params.get("nik", [None])[0]
            if not nik:
                self._send_json({"sukses": False, "pesan": "Parameter 'nik' wajib diisi"}, 400)
                return
            try:
                from bridge import satusehat_bridge
                res = satusehat_bridge.cari_nakes_nik(nik)
                self._send_json({"sukses": True, "data": res})
            except Exception as e:
                logger.error(f"Error pada /api/satusehat/nakes: {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat mencari data nakes SATUSEHAT"}, 500)
            return

        self._send_json({"sukses": False, "pesan": "Endpoint tidak ditemukan"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # Endpoint bersihkan riwayat buffer
        if path == "/api/clear" or path == "/api/reset":
            BUFFER_HASIL.clear()
            BUFFER_RIWAYAT.clear()
            try:
                if os.path.exists(JSON_BUFFER_FILE):
                    with open(JSON_BUFFER_FILE, "w", encoding="utf-8") as f:
                        f.write("[]")
            except Exception:
                pass
            self._send_json({"sukses": True, "pesan": "Buffer riwayat berhasil dibersihkan"})
            return

        # Endpoint simulasi untuk pengujian tanpa mesin fisik
        if path == "/api/simulasi":
            try:
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len).decode("utf-8")
                payload = json.loads(body)

                sample_id = payload.get("sample_id") or payload.get("id_sampel") or "0028"
                nama_pasien = payload.get("nama_pasien", "Pasien Uji Coba")
                alat = payload.get("alat", "Mindray BS-240")
                hasil = payload.get("hasil", [])
                metadata = payload.get("metadata", {})
                raw_hl7 = payload.get("raw_hl7", "")

                # Dukung format payload fleksibel langsung per parameter (misal pengujian Wondfo)
                if not hasil and (payload.get("parameter") or payload.get("test_name")):
                    p_name = payload.get("parameter") or payload.get("test_name")
                    p_val = payload.get("nilai") if payload.get("nilai") is not None else (payload.get("hasil") or "25.3")
                    p_unit = payload.get("satuan") or payload.get("unit") or "mg/L"
                    p_ref = payload.get("rujukan") or payload.get("ref_range") or "0-20.0"
                    p_flag = payload.get("flag") or "H"
                    hasil = [{
                        "test_name": p_name,
                        "test_desc": "Mikroalbumin Urin (MAU)" if p_name == "MAU" else p_name,
                        "value": str(p_val),
                        "unit": p_unit,
                        "ref_range": p_ref,
                        "flag": p_flag
                    }]

                if not hasil:
                    self._send_json({"sukses": False, "pesan": "Daftar hasil tidak boleh kosong"}, 400)
                    return

                # Normalisasi dan pembulatan nilai jika simulasi alat Mindray
                if "mindray" in str(alat).lower():
                    for h in hasil:
                        t_key = f"{h.get('test_name', '')} {h.get('test_desc', '')}"
                        h['value'] = format_nilai_mindray(t_key, h.get('value', ''))

                if not raw_hl7:
                    now_hl7 = datetime.now().strftime("%Y%m%d%H%M%S")
                    if alat == "Sysmex XP-100":
                        lines = [
                            f"H|\\^&|||Sysmex XP-100|||||||P|1394-97|{now_hl7}",
                            f"P|1||{sample_id}||{nama_pasien.replace(' ', '^')}|||U",
                            f"O|1|{sample_id}||^^^||||||||||||||||||||F"
                        ]
                        for idx_h, h in enumerate(hasil, start=1):
                            lines.append(f"R|{idx_h}|^^^{h.get('test_name','')}|{h.get('value','')}|{h.get('unit','')}|{h.get('ref_range','')}|{h.get('flag','')}")
                        lines.append("L|1|N")
                        raw_hl7 = "\r\n".join(lines)
                    elif "Wondfo" in alat:
                        sample_type = metadata.get("sample_type", "URINE")
                        lines = [
                            f"MSH|^~\\&|Wondfo III Plus|WONDFO|||{now_hl7}||ORU^R01|{int(time.time())}|P|2.3.1",
                            f"PID|1||{metadata.get('patient_id', sample_id)}||{nama_pasien.replace(' ', '^')}||{metadata.get('age', '19900101')}|{metadata.get('gender', 'M')}",
                            f"OBR|1||{sample_id}||||||||||||{sample_type}||{now_hl7}"
                        ]
                        for idx_h, h in enumerate(hasil, start=1):
                            t_name = h.get('test_name', 'MAU')
                            t_desc = h.get('test_desc', 'Mikroalbumin Urin (MAU)')
                            val_str = str(h.get('value', ''))
                            flag_str = str(h.get('flag', 'N'))
                            unit_str = str(h.get('unit', 'mg/L'))
                            ref_str = str(h.get('ref_range', '0-20.0'))
                            lines.append(f"OBX|{idx_h}|NM|{t_name}^{t_desc}||{val_str}|{unit_str}|{ref_str}|{flag_str}||||||{now_hl7}")
                        raw_hl7 = "\r\n".join(lines)
                    else:
                        lines = [
                            f"MSH|^~\\&|BS-240|MINDRAY|||{now_hl7}||ORU^R01|{int(time.time())}|P|2.3.1",
                            f"PID|1||{metadata.get('patient_id', sample_id)}||{nama_pasien.replace(' ', '^')}||{metadata.get('age', '19850101')}|{metadata.get('gender', 'M')}",
                            f"OBR|1||{sample_id}|CHEMISTRY||{now_hl7}"
                        ]
                        for idx_h, h in enumerate(hasil, start=1):
                            t_desc = h.get('test_desc', h.get('test_name', ''))
                            lines.append(f"OBX|{idx_h}|NM|{h.get('test_name','')}^{t_desc}^LN||{h.get('value','')}|{h.get('unit','')}|{h.get('ref_range','')}|{h.get('flag','N')}|||F")
                        raw_hl7 = "\r\n".join(lines)

                catat_ke_csv(sample_id, nama_pasien, alat, hasil)
                perbarui_buffer(sample_id, nama_pasien, alat, hasil, raw_msg=raw_hl7, metadata=metadata)

                # Sync ke database
                adapter = get_adapter()
                db_res = adapter.sync_hasil_alat(sample_id, hasil, alat)
                status_map = "BELUM"
                if db_res.get('sukses'):
                    status_map = "TERPETAKAN" if db_res.get('total_tersimpan') == len(hasil) else "SEBAGIAN"
                simpan_riwayat_ke_supabase(sample_id, nama_pasien, alat, hasil, raw_msg=raw_hl7, status_mapping=status_map)

                self._send_json({
                    "sukses": True,
                    "pesan": "Simulasi berhasil diproses",
                    "buffer": BUFFER_HASIL.get(sample_id),
                    "database": db_res
                })
            except Exception as e:
                logger.error(f"Error pada /api/simulasi: {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat memproses simulasi"}, 500)
            return

        # Endpoint cetak langsung stiker barcode thermal (Blueprint ECO 80 / 80Label)
        if path == "/api/cetak-barcode":
            try:
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
                payload = json.loads(body) if body else {}

                hasil_cetak = cetak_barcode_thermal(payload)
                if hasil_cetak.get("sukses"):
                    self._send_json({
                        "status": "sukses",
                        "pesan": hasil_cetak.get("pesan", "Label berhasil dicetak langsung"),
                        "printer": hasil_cetak.get("printer"),
                        "total_label": hasil_cetak.get("total_label", 1)
                    })
                else:
                    self._send_json({
                        "status": "error",
                        "pesan": hasil_cetak.get("pesan", "Gagal mencetak label"),
                        "detail": hasil_cetak.get("detail", "")
                    }, 500)
            except Exception as e:
                logger.error(f"Error pada /api/cetak-barcode: {e}")
                self._send_json({"status": "error", "pesan": "Terjadi kesalahan internal saat mencetak label"}, 500)
            return

        # Endpoint hapus riwayat sampel (soft-delete)
        if path == "/api/hapus-riwayat":
            try:
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
                payload = json.loads(body) if body else {}
                record_id = payload.get("id") or payload.get("record_id")
                sample_id = payload.get("sample_id")
                hard = payload.get("hard", False)
                if not record_id and not sample_id:
                    self._send_json({"sukses": False, "pesan": "Parameter 'id' atau 'sample_id' wajib diisi"}, 400)
                    return

                # Bersihkan juga dari buffer memori lokal jika ada
                if record_id:
                    BUFFER_RIWAYAT[:] = [x for x in BUFFER_RIWAYAT if str(x.get("id")) != str(record_id)]
                if sample_id:
                    BUFFER_RIWAYAT[:] = [x for x in BUFFER_RIWAYAT if str(x.get("sample_id")) != str(sample_id)]
                    BUFFER_HASIL.pop(str(sample_id), None)

                adapter = get_adapter()
                if hasattr(adapter, 'hapus_riwayat_sampel') and record_id:
                    ok = adapter.hapus_riwayat_sampel(record_id, hard=hard)
                    self._send_json({"sukses": ok, "pesan": "Riwayat berhasil dihapus" if ok else "Gagal menghapus riwayat dari database"})
                else:
                    self._send_json({"sukses": True, "pesan": "Riwayat berhasil dihapus dari buffer"})
            except Exception as e:
                logger.error(f"Error pada /api/hapus-riwayat: {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat menghapus riwayat"}, 500)
            return

        # Endpoint SATUSEHAT: Simpan Konfigurasi Kredensial
        if path == "/api/satusehat/config":
            try:
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
                payload = json.loads(body) if body else {}

                from bridge import satusehat_bridge
                ok = satusehat_bridge.simpan_config(payload)
                self._send_json({
                    "sukses": ok,
                    "pesan": "Konfigurasi SATUSEHAT berhasil disimpan" if ok else "Gagal menyimpan konfigurasi"
                })
            except Exception as e:
                logger.error(f"Error pada /api/satusehat/config (POST): {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat menyimpan konfigurasi SATUSEHAT"}, 500)
            return

        # Endpoint SATUSEHAT: Tes Koneksi Sandbox (OAuth Token & Org ID)
        if path == "/api/satusehat/tes-koneksi":
            try:
                from bridge import satusehat_bridge
                res = satusehat_bridge.uji_koneksi()
                self._send_json(res)
            except Exception as e:
                logger.error(f"Error pada /api/satusehat/tes-koneksi: {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat menguji koneksi SATUSEHAT"}, 500)
            return

        # Endpoint SATUSEHAT: Buat / Kirim Encounter
        if path == "/api/satusehat/encounter":
            try:
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
                payload = json.loads(body) if body else {}

                no_lab = payload.get("no_lab")
                patient_ihs = payload.get("patient_ihs")
                patient_name = payload.get("patient_name", "-")
                practitioner_ihs = payload.get("practitioner_ihs", "")
                practitioner_name = payload.get("practitioner_name", "")

                if not no_lab or not patient_ihs:
                    self._send_json({"sukses": False, "pesan": "no_lab dan patient_ihs wajib diisi"}, 400)
                    return

                from bridge import satusehat_bridge
                res = satusehat_bridge.kirim_encounter_lab(
                    no_lab=no_lab,
                    patient_ihs=patient_ihs,
                    patient_name=patient_name,
                    practitioner_ihs=practitioner_ihs,
                    practitioner_name=practitioner_name
                )
                self._send_json(res)
            except Exception as e:
                logger.error(f"Error pada /api/satusehat/encounter: {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat mengirim Encounter SATUSEHAT"}, 500)
            return

        # Endpoint SATUSEHAT: Kirim Diagnosis / Condition (ICD-10)
        if path == "/api/satusehat/condition":
            try:
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
                payload = json.loads(body) if body else {}

                encounter_id = payload.get("encounter_id")
                patient_ihs = payload.get("patient_ihs")
                patient_name = payload.get("patient_name", "-")
                kode_icd10 = payload.get("kode_icd10", "Z01.7")
                nama_diagnosis = payload.get("nama_diagnosis", "Laboratory examination")

                if not encounter_id or not patient_ihs:
                    self._send_json({"sukses": False, "pesan": "encounter_id dan patient_ihs wajib diisi"}, 400)
                    return

                from bridge import satusehat_bridge
                res = satusehat_bridge.kirim_condition(
                    encounter_id=encounter_id,
                    patient_ihs=patient_ihs,
                    patient_name=patient_name,
                    kode_icd10=kode_icd10,
                    nama_diagnosis=nama_diagnosis
                )
                self._send_json(res)
            except Exception as e:
                self._send_json({"sukses": False, "pesan": str(e)}, 500)
            return

        # Endpoint SATUSEHAT: Kirim Seluruh Paket Hasil Lab (ServiceRequest, Specimen, Observation, DiagnosticReport)
        if path == "/api/satusehat/kirim-lab":
            try:
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
                payload = json.loads(body) if body else {}

                no_lab = payload.get("no_lab")
                patient_ihs = payload.get("patient_ihs", "")
                patient_nik = payload.get("patient_nik", "")
                patient_name = payload.get("patient_name", "-")
                encounter_id = payload.get("encounter_id", "")
                items = payload.get("items", [])
                practitioner_ihs = payload.get("practitioner_ihs", "")
                practitioner_name = payload.get("practitioner_name", "")

                if not no_lab:
                    self._send_json({"sukses": False, "pesan": "Parameter 'no_lab' wajib diisi"}, 400)
                    return

                from bridge import satusehat_bridge
                res = satusehat_bridge.kirim_hasil_lab_lengkap(
                    no_lab=no_lab,
                    patient_ihs=patient_ihs,
                    patient_nik=patient_nik,
                    patient_name=patient_name,
                    encounter_id=encounter_id,
                    items=items,
                    practitioner_ihs=practitioner_ihs,
                    practitioner_name=practitioner_name
                )
                self._send_json(res, 200 if res.get("sukses") else 400)
            except Exception as e:
                logger.error(f"Error pada /api/satusehat/kirim-lab: {e}")
                self._send_json({"sukses": False, "pesan": "Terjadi kesalahan internal saat mengirim hasil lab ke SATUSEHAT"}, 500)
            return

        self._send_json({"sukses": False, "pesan": "Endpoint tidak ditemukan"}, 404)

    def log_message(self, format, *args):
        # Hindari spamming stdout untuk setiap request polling
        return


def api_worker():
    """Thread server HTTP API lokal"""
    try:
        httpd = ThreadingHTTPServer((HOST_LOCAL_API, PORT_LOCAL_API), LocalApiHandler)
        STATUS_LISTENER["api"]["status"] = "AKTIF"
        logger.info(f"Local REST API AKTIF mendengarkan pada http://{HOST_LOCAL_API}:{PORT_LOCAL_API}")
        httpd.serve_forever()
    except Exception as e:
        STATUS_LISTENER["api"]["status"] = f"ERROR: {e}"
        logger.error(f"Gagal menjalankan Local API pada port {PORT_LOCAL_API}: {e}")


# ===========================================================================
# 4D. HEARTBEAT WORKER - Sinkronisasi status bridge ke Supabase
# ===========================================================================
def heartbeat_worker():
    """Thread yang mengirimkan heartbeat status bridge ke Supabase setiap N detik"""
    logger.info(f"Heartbeat worker dimulai (interval: {HEARTBEAT_INTERVAL_SEC} detik)")
    while True:
        try:
            adapter = get_adapter()
            if hasattr(adapter, 'update_heartbeat'):
                status_data = {
                    "status": "ONLINE",
                    "ip_pc_lab": IP_PC_LAB,
                    "port_mindray": STATUS_LISTENER.get("mindray", {}).get("port", PORT_MINDRAY),
                    "port_sysmex": STATUS_LISTENER.get("sysmex", {}).get("port", PORT_SYSMEX),
                    "port_wondfo": STATUS_LISTENER.get("wondfo", {}).get("port", PORT_WONDFO),
                    "port_api": STATUS_LISTENER.get("api", {}).get("port", PORT_LOCAL_API),
                    "listener_json": STATUS_LISTENER,
                    "total_buffer": len(BUFFER_RIWAYAT),
                    "last_heartbeat": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+07:00"),
                }
                adapter.update_heartbeat(status_data)
        except Exception as e:
            logger.warning(f"Heartbeat gagal: {e}")
        time.sleep(HEARTBEAT_INTERVAL_SEC)


def start_bridge_threads():
    """Menjalankan seluruh listener alat dan local API dalam background thread"""
    t_mindray = threading.Thread(target=mindray_worker, daemon=True, name="MindrayListener")
    t_mindray.start()

    t_sysmex = threading.Thread(target=sysmex_worker, daemon=True, name="SysmexListener")
    t_sysmex.start()

    t_wondfo = threading.Thread(target=wondfo_worker, daemon=True, name="WondfoListener")
    t_wondfo.start()

    t_api = threading.Thread(target=api_worker, daemon=True, name="LocalApiServer")
    t_api.start()

    t_heartbeat = threading.Thread(target=heartbeat_worker, daemon=True, name="HeartbeatWorker")
    t_heartbeat.start()

    return {
        "mindray": t_mindray,
        "sysmex": t_sysmex,
        "wondfo": t_wondfo,
        "api": t_api,
        "heartbeat": t_heartbeat
    }


# ===========================================================================
# 5. ENTRY POINT UTAMA
# ===========================================================================
def main():
    print("=" * 70)
    print("  LIS BRIDGE ALAT MEDIS - LABORATORIUM MEDIS UTAMA")
    print("=" * 70)
    print(f"  Mindray BS-240 (HL7 MLLP) : Port {PORT_MINDRAY}")
    print(f"  Sysmex XP-100  (ASTM)     : Port {PORT_SYSMEX}")
    print(f"  Wondfo III Plus (HL7 MLLP): Port {PORT_WONDFO}")
    print(f"  Local REST API (Browser)  : Port {PORT_LOCAL_API}")
    print(f"  Heartbeat DB (Supabase)   : Setiap {HEARTBEAT_INTERVAL_SEC} detik")
    print("=" * 70)

    start_bridge_threads()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nMenutup LIS Bridge...")
        sys.exit(0)


if __name__ == "__main__":
    main()
