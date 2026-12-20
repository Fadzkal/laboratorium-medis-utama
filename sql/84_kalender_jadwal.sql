-- ==============================================================================
-- 84_kalender_jadwal.sql
-- Migrasi tabel public.kalender_jadwal untuk agenda laboratorium, shift, dan operasional
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.kalender_jadwal (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  judul TEXT NOT NULL,
  deskripsi TEXT,
  tanggal DATE NOT NULL,
  waktu_mulai TIME,
  waktu_selesai TIME,
  kategori TEXT DEFAULT 'Umum',
  warna TEXT DEFAULT '#0d9488',
  dibuat_oleh TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index performa pencarian berdasarkan tanggal
CREATE INDEX IF NOT EXISTS idx_kalender_jadwal_tanggal ON public.kalender_jadwal(tanggal);

-- Trigger untuk memperbarui updated_at secara otomatis
CREATE OR REPLACE FUNCTION public.set_kalender_jadwal_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_kalender_jadwal_updated_at ON public.kalender_jadwal;
CREATE TRIGGER trg_kalender_jadwal_updated_at
  BEFORE UPDATE ON public.kalender_jadwal
  FOR EACH ROW
  EXECUTE FUNCTION public.set_kalender_jadwal_updated_at();

-- ==============================================================================
-- ROW LEVEL SECURITY (RLS) & POLICIES
-- ==============================================================================
ALTER TABLE public.kalender_jadwal ENABLE ROW LEVEL SECURITY;

-- 1. Policy SELECT (Hanya pengguna authenticated yang dapat melihat jadwal)
DROP POLICY IF EXISTS "Semua role dapat melihat kalender_jadwal" ON public.kalender_jadwal;
DROP POLICY IF EXISTS "Authenticated dapat melihat kalender_jadwal" ON public.kalender_jadwal;
CREATE POLICY "Authenticated dapat melihat kalender_jadwal"
  ON public.kalender_jadwal
  FOR SELECT
  TO authenticated
  USING (auth.uid() IS NOT NULL);

-- 2. Policy INSERT (Hanya staf/pengguna authenticated yang dapat menambah jadwal)
DROP POLICY IF EXISTS "Semua role dapat menambah kalender_jadwal" ON public.kalender_jadwal;
DROP POLICY IF EXISTS "Authenticated dapat menambah kalender_jadwal" ON public.kalender_jadwal;
CREATE POLICY "Authenticated dapat menambah kalender_jadwal"
  ON public.kalender_jadwal
  FOR INSERT
  TO authenticated
  WITH CHECK (
    EXISTS (
      SELECT 1 FROM public.pegawai
      WHERE id = auth.uid() AND aktif = true
    )
  );

-- 3. Policy UPDATE (Hanya staf/pengguna authenticated yang dapat memperbarui jadwal)
DROP POLICY IF EXISTS "Semua role dapat mengubah kalender_jadwal" ON public.kalender_jadwal;
DROP POLICY IF EXISTS "Authenticated dapat mengubah kalender_jadwal" ON public.kalender_jadwal;
CREATE POLICY "Authenticated dapat mengubah kalender_jadwal"
  ON public.kalender_jadwal
  FOR UPDATE
  TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.pegawai
      WHERE id = auth.uid() AND aktif = true
    )
  )
  WITH CHECK (
    EXISTS (
      SELECT 1 FROM public.pegawai
      WHERE id = auth.uid() AND aktif = true
    )
  );

-- 4. Policy DELETE (Hanya staf master/admin/koordinator aktif yang dapat menghapus jadwal)
DROP POLICY IF EXISTS "Semua role dapat menghapus kalender_jadwal" ON public.kalender_jadwal;
DROP POLICY IF EXISTS "Authenticated dapat menghapus kalender_jadwal" ON public.kalender_jadwal;
CREATE POLICY "Authenticated dapat menghapus kalender_jadwal"
  ON public.kalender_jadwal
  FOR DELETE
  TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.pegawai
      WHERE id = auth.uid() AND aktif = true AND peran IN ('master', 'admin', 'koordinator', 'developer')
    )
  );

-- Cabut hak anon dan batasi hanya untuk authenticated serta service_role
REVOKE ALL ON TABLE public.kalender_jadwal FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.kalender_jadwal TO authenticated;
GRANT ALL ON TABLE public.kalender_jadwal TO service_role;
