-- ============================================================
-- 005 — Análise IA: tabela de pareceres + filtros na lista
-- ============================================================

-- Colunas de atalho na tabela empresas (para filtros rápidos)
IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('empresas') AND name = 'ia_score')
    ALTER TABLE empresas ADD ia_score INT NULL;
IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('empresas') AND name = 'ia_oportunidade')
    ALTER TABLE empresas ADD ia_oportunidade NVARCHAR(10) NULL;
GO

-- Tabela de pareceres completos
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name = 'empresas_analise_ia' AND xtype = 'U')
BEGIN
    CREATE TABLE empresas_analise_ia (
        id                    INT IDENTITY(1,1)   NOT NULL,
        empresa_id            INT                 NOT NULL,
        score                 INT                 NULL,
        oportunidade          NVARCHAR(10)        NULL,   -- Alta / Média / Baixa
        resumo                NVARCHAR(1000)      NULL,
        ramo                  NVARCHAR(200)       NULL,
        tipo_oportunidade     NVARCHAR(100)       NULL,
        porte_estimado        NVARCHAR(50)        NULL,
        justificativa         NVARCHAR(MAX)       NULL,
        servicos_recomendados NVARCHAR(MAX)       NULL,   -- JSON array
        pontos_positivos      NVARCHAR(MAX)       NULL,   -- JSON array
        pontos_atencao        NVARCHAR(MAX)       NULL,   -- JSON array
        proximos_passos       NVARCHAR(MAX)       NULL,   -- JSON array
        decisores_chave       NVARCHAR(MAX)       NULL,   -- JSON array
        model_ia              NVARCHAR(100)       NULL,
        tokens_usados         INT                 NULL,
        criado_em             DATETIME2           NOT NULL DEFAULT GETDATE(),
        atualizado_em         DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_empresas_analise_ia  PRIMARY KEY (id),
        CONSTRAINT UQ_analise_empresa      UNIQUE (empresa_id),
        CONSTRAINT FK_analise_empresa      FOREIGN KEY (empresa_id) REFERENCES empresas(id)
    );
    CREATE INDEX IX_analise_oportunidade ON empresas_analise_ia (oportunidade);
    PRINT 'Tabela empresas_analise_ia criada.';
END
GO

-- ============================================================
-- sp_SaveAnaliseIA
-- ============================================================
CREATE OR ALTER PROCEDURE sp_SaveAnaliseIA
    @empresa_id            INT,
    @score                 INT,
    @oportunidade          NVARCHAR(10),
    @resumo                NVARCHAR(1000) = NULL,
    @ramo                  NVARCHAR(200)  = NULL,
    @tipo_oportunidade     NVARCHAR(100)  = NULL,
    @porte_estimado        NVARCHAR(50)   = NULL,
    @justificativa         NVARCHAR(MAX)  = NULL,
    @servicos_recomendados NVARCHAR(MAX)  = NULL,
    @pontos_positivos      NVARCHAR(MAX)  = NULL,
    @pontos_atencao        NVARCHAR(MAX)  = NULL,
    @proximos_passos       NVARCHAR(MAX)  = NULL,
    @decisores_chave       NVARCHAR(MAX)  = NULL,
    @model_ia              NVARCHAR(100)  = NULL,
    @tokens_usados         INT            = 0
AS
BEGIN
    SET NOCOUNT ON;

    -- Atualiza colunas de atalho na tabela principal (filtros rápidos)
    UPDATE empresas SET
        ia_score       = @score,
        ia_oportunidade = @oportunidade,
        atualizado_em  = GETDATE()
    WHERE id = @empresa_id;

    -- Upsert na tabela de pareceres
    IF EXISTS (SELECT 1 FROM empresas_analise_ia WHERE empresa_id = @empresa_id)
        UPDATE empresas_analise_ia SET
            score                 = @score,
            oportunidade          = @oportunidade,
            resumo                = @resumo,
            ramo                  = @ramo,
            tipo_oportunidade     = @tipo_oportunidade,
            porte_estimado        = @porte_estimado,
            justificativa         = @justificativa,
            servicos_recomendados = @servicos_recomendados,
            pontos_positivos      = @pontos_positivos,
            pontos_atencao        = @pontos_atencao,
            proximos_passos       = @proximos_passos,
            decisores_chave       = @decisores_chave,
            model_ia              = @model_ia,
            tokens_usados         = @tokens_usados,
            atualizado_em         = GETDATE()
        WHERE empresa_id = @empresa_id;
    ELSE
        INSERT INTO empresas_analise_ia (
            empresa_id, score, oportunidade, resumo, ramo, tipo_oportunidade, porte_estimado,
            justificativa, servicos_recomendados, pontos_positivos, pontos_atencao,
            proximos_passos, decisores_chave, model_ia, tokens_usados
        ) VALUES (
            @empresa_id, @score, @oportunidade, @resumo, @ramo, @tipo_oportunidade, @porte_estimado,
            @justificativa, @servicos_recomendados, @pontos_positivos, @pontos_atencao,
            @proximos_passos, @decisores_chave, @model_ia, @tokens_usados
        );

    SELECT 1 AS saved;
END
GO

-- ============================================================
-- sp_ListEmpresas  (atualizada com filtro ia_oportunidade)
-- ============================================================
CREATE OR ALTER PROCEDURE sp_ListEmpresas
    @cidade          NVARCHAR(100)  = NULL,
    @estado          NCHAR(2)       = NULL,
    @cnae_principal  NVARCHAR(10)   = NULL,
    @com_lms         BIT            = NULL,
    @oportunidade_ia NVARCHAR(10)   = NULL,   -- Alta / Média / Baixa / NULL = todos
    @pagina          INT            = 1,
    @por_pagina      INT            = 20
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @offset INT = (@pagina - 1) * @por_pagina;

    SELECT
        e.id, e.cnpj, e.razao_social, e.nome_fantasia,
        e.cidade, e.estado, e.cnae_principal, e.cnae_descricao,
        e.website, e.score_fit, e.ia_score, e.ia_oportunidade,
        e.atualizado_em,
        lms.lms_detectado
    FROM empresas e
    LEFT JOIN (
        SELECT empresa_id, lms_detectado,
               ROW_NUMBER() OVER (PARTITION BY empresa_id ORDER BY scan_em DESC) AS rn
        FROM empresas_lms
    ) lms ON lms.empresa_id = e.id AND lms.rn = 1
    WHERE
        (@cidade          IS NULL OR e.cidade          = @cidade         ) AND
        (@estado          IS NULL OR e.estado          = @estado         ) AND
        (@cnae_principal  IS NULL OR e.cnae_principal  = @cnae_principal ) AND
        (@oportunidade_ia IS NULL OR e.ia_oportunidade = @oportunidade_ia) AND
        (@com_lms IS NULL
            OR (@com_lms = 1 AND lms.lms_detectado IS NOT NULL)
            OR (@com_lms = 0 AND lms.lms_detectado IS NULL))
    ORDER BY
        CASE e.ia_oportunidade WHEN 'Alta' THEN 1 WHEN 'Média' THEN 2 WHEN 'Baixa' THEN 3 ELSE 4 END,
        e.ia_score DESC,
        e.atualizado_em DESC
    OFFSET @offset ROWS FETCH NEXT @por_pagina ROWS ONLY;

    -- Total para paginação
    SELECT COUNT(1) AS total
    FROM empresas e
    LEFT JOIN (
        SELECT empresa_id, lms_detectado,
               ROW_NUMBER() OVER (PARTITION BY empresa_id ORDER BY scan_em DESC) AS rn
        FROM empresas_lms
    ) lms ON lms.empresa_id = e.id AND lms.rn = 1
    WHERE
        (@cidade          IS NULL OR e.cidade          = @cidade         ) AND
        (@estado          IS NULL OR e.estado          = @estado         ) AND
        (@cnae_principal  IS NULL OR e.cnae_principal  = @cnae_principal ) AND
        (@oportunidade_ia IS NULL OR e.ia_oportunidade = @oportunidade_ia) AND
        (@com_lms IS NULL
            OR (@com_lms = 1 AND lms.lms_detectado IS NOT NULL)
            OR (@com_lms = 0 AND lms.lms_detectado IS NULL));
END
GO

-- ============================================================
-- sp_GetDossie360  (atualizada — adiciona resultado da análise IA)
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetDossie360
    @empresa_id INT,
    @usuario_id INT = NULL
AS
BEGIN
    SET NOCOUNT ON;

    -- Log LGPD
    IF @usuario_id IS NOT NULL
    BEGIN
        INSERT INTO auditoria_acesso (usuario_id, tipo_dado, dado_id, acao)
        VALUES (@usuario_id, 'dossie360', @empresa_id, 'visualizou');
    END

    -- 1. Dados da empresa
    SELECT
        e.id, e.cnpj, e.razao_social, e.nome_fantasia,
        e.cnae_principal, e.cnae_descricao,
        e.logradouro, e.numero, e.complemento, e.bairro,
        e.cidade, e.estado, e.cep, e.telefone, e.website,
        e.score_fit, e.ia_score, e.ia_oportunidade,
        e.criado_em, e.atualizado_em
    FROM empresas e
    WHERE e.id = @empresa_id;

    -- 2. LMS detectados
    SELECT lms_detectado, url_detectada, confianca, scan_em
    FROM empresas_lms
    WHERE empresa_id = @empresa_id
    ORDER BY scan_em DESC;

    -- 3. Decisores
    SELECT id, nome, cargo, linkedin_url, email
    FROM decisores
    WHERE empresa_id = @empresa_id AND ativo = 1
    ORDER BY nome;

    -- 4. Último acesso à demo
    SELECT TOP 1
        da.acessado_em, da.ip_address,
        dl.token, u.nome AS comercial_responsavel
    FROM demo_acessos da
    INNER JOIN demo_links dl ON dl.id = da.demo_link_id
    INNER JOIN usuarios u ON u.id = dl.usuario_id
    WHERE dl.empresa_id = @empresa_id
    ORDER BY da.acessado_em DESC;

    -- 5. Análise IA
    SELECT
        score, oportunidade, resumo, ramo, tipo_oportunidade, porte_estimado,
        justificativa, servicos_recomendados, pontos_positivos, pontos_atencao,
        proximos_passos, decisores_chave, model_ia, tokens_usados, atualizado_em
    FROM empresas_analise_ia
    WHERE empresa_id = @empresa_id;
END
GO
