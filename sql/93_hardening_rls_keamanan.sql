-- =====================================================================
-- 93_hardening_rls_keamanan.sql
-- Migrasi Pengamanan RLS (Hasil Audit OWASP WSTG v4.2 - SATUSEHAT)
-- Bersifat idempoten: aman dijalankan pada database produksi aktif.
-- Catatan operasional: pastikan bridge PC menggunakan SUPABASE_SERVICE_KEY
-- agar penulisan ke lis_riwayat_sampel dan lis_status_bridge tetap berjalan.
-- =====================================================================

-- 1. Hardening RLS: lis_riwayat_sampel & lis_status_bridge
ALTER TABLE IF EXISTS public.lis_riwayat_sampel ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.lis_status_bridge ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS lis_riwayat_anon_all ON public.lis_riwayat_sampel;
DROP POLICY IF EXISTS lis_riwayat_authenticated_all ON public.lis_riwayat_sampel;
CREATE POLICY lis_riwayat_authenticated_all
  ON public.lis_riwayat_sampel
  FOR ALL
  TO authenticated
  USING (auth.uid() IS NOT NULL)
  WITH CHECK (auth.uid() IS NOT NULL);

DROP POLICY IF EXISTS lis_bridge_anon_all ON public.lis_status_bridge;
DROP POLICY IF EXISTS lis_bridge_authenticated_all ON public.lis_status_bridge;
CREATE POLICY lis_bridge_authenticated_all
  ON public.lis_status_bridge
  FOR ALL
  TO authenticated
  USING (auth.uid() IS NOT NULL)
  WITH CHECK (auth.uid() IS NOT NULL);

REVOKE ALL ON TABLE public.lis_riwayat_sampel FROM anon;
REVOKE ALL ON TABLE public.lis_status_bridge FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.lis_riwayat_sampel TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.lis_status_bridge TO authenticated;

-- 2. Hardening RLS: kalender_jadwal
ALTER TABLE IF EXISTS public.kalender_jadwal ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Semua role dapat melihat kalender_jadwal" ON public.kalender_jadwal;
DROP POLICY IF EXISTS "Authenticated dapat melihat kalender_jadwal" ON public.kalender_jadwal;
CREATE POLICY "Authenticated dapat melihat kalender_jadwal"
  ON public.kalender_jadwal
  FOR SELECT
  TO authenticated
  USING (auth.uid() IS NOT NULL);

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

REVOKE ALL ON TABLE public.kalender_jadwal FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.kalender_jadwal TO authenticated;
GRANT ALL ON TABLE public.kalender_jadwal TO service_role;

-- 3. Hardening RLS: inventori_mutasi
DROP POLICY IF EXISTS "Semua bisa insert mutasi" ON public.inventori_mutasi;
DROP POLICY IF EXISTS "Semua bisa baca mutasi" ON public.inventori_mutasi;
CREATE POLICY "Semua bisa insert mutasi"
  ON public.inventori_mutasi
  FOR INSERT
  TO authenticated
  WITH CHECK (
    auth.uid() IS NOT NULL AND EXISTS (
      SELECT 1 FROM public.pegawai
      WHERE id = auth.uid() AND aktif = true
    )
  );
CREATE POLICY "Semua bisa baca mutasi"
  ON public.inventori_mutasi
  FOR SELECT
  TO authenticated
  USING (auth.uid() IS NOT NULL);
