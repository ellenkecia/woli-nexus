-- ============================================================
-- 007 — Atualiza SPs de SELECT para incluir ia_score e ia_oportunidade
-- ============================================================

-- sp_GetEmpresaByCNPJ
CREATE OR ALTER PROCEDURE sp_GetEmpresaByCNPJ
    @cnpj NVARCHAR(18)
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        e.id, e.cnpj, e.razao_social, e.nome_fantasia,
        e.cnae_principal, e.cnae_descricao,
        e.logradouro, e.numero, e.complemento, e.bairro,
        e.cidade, e.estado, e.cep, e.telefone, e.website,
        e.score_fit, e.ia_score, e.ia_oportunidade,
        e.criado_em, e.atualizado_em,
        lms.lms_detectado, lms.confianca AS lms_confianca, lms.scan_em AS lms_scan_em
    FROM empresas e
    LEFT JOIN (
        SELECT empresa_id, lms_detectado, confianca, scan_em,
               ROW_NUMBER() OVER (PARTITION BY empresa_id ORDER BY scan_em DESC) AS rn
        FROM empresas_lms
    ) lms ON lms.empresa_id = e.id AND lms.rn = 1
    WHERE e.cnpj = @cnpj;
END
GO
