-- ============================================================
-- 006 — Dashboard: agregados da tela de empresas
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetDashboard
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        COUNT(*)                                                             AS total,
        SUM(CASE WHEN ia_oportunidade = 'Alta'  THEN 1 ELSE 0 END)          AS oportunidade_alta,
        SUM(CASE WHEN ia_oportunidade = 'Média' THEN 1 ELSE 0 END)          AS oportunidade_media,
        SUM(CASE WHEN ia_oportunidade = 'Baixa' THEN 1 ELSE 0 END)          AS oportunidade_baixa,
        SUM(CASE WHEN ia_oportunidade IS NULL    THEN 1 ELSE 0 END)          AS sem_analise,
        (SELECT COUNT(DISTINCT empresa_id) FROM empresas_lms)                AS com_lms,
        AVG(CAST(ia_score AS FLOAT))                                         AS score_medio
    FROM empresas;
END
GO
