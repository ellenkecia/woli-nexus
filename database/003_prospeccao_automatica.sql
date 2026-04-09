-- ============================================================
-- Woli Nexus — Prospecção Automática
-- Migration 003 — Executar no SQL Server Management Studio
-- ============================================================

USE WoliNexus;
GO

-- ============================================================
-- PROSPECCAO_CONFIG
-- Configurações globais da prospecção automática (1 linha)
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='prospeccao_config' AND xtype='U')
BEGIN
    CREATE TABLE prospeccao_config (
        id                      INT IDENTITY(1,1)   NOT NULL,
        ativo                   BIT                 NOT NULL DEFAULT 0,
        max_paginas_por_filtro  INT                 NOT NULL DEFAULT 5,
        enriquecer_lms          BIT                 NOT NULL DEFAULT 1,
        enriquecer_decisores    BIT                 NOT NULL DEFAULT 0,
        enriquecer_mencoes      BIT                 NOT NULL DEFAULT 0,
        analisar_ia             BIT                 NOT NULL DEFAULT 1,
        score_minimo_ia         INT                 NOT NULL DEFAULT 50,
        expandir_cnae_clientes  BIT                 NOT NULL DEFAULT 1,
        atualizado_em           DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_prospeccao_config PRIMARY KEY (id)
    );

    -- Insere linha padrão
    INSERT INTO prospeccao_config DEFAULT VALUES;

    PRINT 'Tabela prospeccao_config criada.';
END
GO

-- ============================================================
-- PROSPECCAO_FILTROS
-- Filtros salvos pelo usuário (CNAE + UF + Cidade + Porte)
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='prospeccao_filtros' AND xtype='U')
BEGIN
    CREATE TABLE prospeccao_filtros (
        id              INT IDENTITY(1,1)   NOT NULL,
        nome            NVARCHAR(100)       NOT NULL,
        cnae            NVARCHAR(10)        NULL,
        uf              NCHAR(2)            NULL,
        municipio       NVARCHAR(100)       NULL,
        portes          NVARCHAR(50)        NULL,   -- ex: "ME,EPP,MEDIO,DEMAIS"
        capital_minimo  DECIMAL(15,2)       NULL,
        ativo           BIT                 NOT NULL DEFAULT 1,
        ultima_execucao DATETIME2           NULL,
        total_importadas INT                NOT NULL DEFAULT 0,
        criado_em       DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_prospeccao_filtros PRIMARY KEY (id)
    );
    CREATE INDEX IX_prospeccao_filtros_ativo ON prospeccao_filtros (ativo);
    PRINT 'Tabela prospeccao_filtros criada.';
END
GO

-- ============================================================
-- PROSPECCAO_EXECUCOES
-- Histórico de cada execução automática
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='prospeccao_execucoes' AND xtype='U')
BEGIN
    CREATE TABLE prospeccao_execucoes (
        id               INT IDENTITY(1,1)   NOT NULL,
        status           NVARCHAR(20)        NOT NULL DEFAULT 'rodando',  -- rodando | concluido | cancelado | erro
        total_vistas     INT                 NOT NULL DEFAULT 0,
        total_importadas INT                 NOT NULL DEFAULT 0,
        total_puladas    INT                 NOT NULL DEFAULT 0,
        total_erros      INT                 NOT NULL DEFAULT 0,
        iniciado_em      DATETIME2           NOT NULL DEFAULT GETDATE(),
        finalizado_em    DATETIME2           NULL,
        CONSTRAINT PK_prospeccao_execucoes PRIMARY KEY (id)
    );
    PRINT 'Tabela prospeccao_execucoes criada.';
END
GO

-- ============================================================
-- PROSPECCAO_EXECUCAO_LOG
-- Log linha a linha de cada execução
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='prospeccao_execucao_log' AND xtype='U')
BEGIN
    CREATE TABLE prospeccao_execucao_log (
        id              INT IDENTITY(1,1)   NOT NULL,
        execucao_id     INT                 NOT NULL,
        nivel           NVARCHAR(10)        NOT NULL DEFAULT 'info',  -- info | warn | erro
        mensagem        NVARCHAR(500)       NOT NULL,
        registrado_em   DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_prospeccao_execucao_log PRIMARY KEY (id),
        CONSTRAINT FK_execucao_log_execucao FOREIGN KEY (execucao_id)
            REFERENCES prospeccao_execucoes (id)
    );
    CREATE INDEX IX_execucao_log_execucao ON prospeccao_execucao_log (execucao_id);
    PRINT 'Tabela prospeccao_execucao_log criada.';
END
GO

-- ============================================================
-- sp_GetProspeccaoConfig
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetProspeccaoConfig
AS
BEGIN
    SET NOCOUNT ON;
    SELECT TOP 1
        id, ativo, max_paginas_por_filtro,
        enriquecer_lms, enriquecer_decisores, enriquecer_mencoes,
        analisar_ia, score_minimo_ia, expandir_cnae_clientes, atualizado_em
    FROM prospeccao_config
    ORDER BY id;
END
GO

-- ============================================================
-- sp_SaveProspeccaoConfig
-- ============================================================
CREATE OR ALTER PROCEDURE sp_SaveProspeccaoConfig
    @ativo                  BIT,
    @max_paginas_por_filtro INT,
    @enriquecer_lms         BIT,
    @enriquecer_decisores   BIT,
    @enriquecer_mencoes     BIT,
    @analisar_ia            BIT,
    @score_minimo_ia        INT,
    @expandir_cnae_clientes BIT
AS
BEGIN
    SET NOCOUNT ON;

    UPDATE prospeccao_config SET
        ativo                   = @ativo,
        max_paginas_por_filtro  = @max_paginas_por_filtro,
        enriquecer_lms          = @enriquecer_lms,
        enriquecer_decisores    = @enriquecer_decisores,
        enriquecer_mencoes      = @enriquecer_mencoes,
        analisar_ia             = @analisar_ia,
        score_minimo_ia         = @score_minimo_ia,
        expandir_cnae_clientes  = @expandir_cnae_clientes,
        atualizado_em           = GETDATE()
    WHERE id = (SELECT MIN(id) FROM prospeccao_config);

    SELECT TOP 1
        id, ativo, max_paginas_por_filtro,
        enriquecer_lms, enriquecer_decisores, enriquecer_mencoes,
        analisar_ia, score_minimo_ia, expandir_cnae_clientes, atualizado_em
    FROM prospeccao_config ORDER BY id;
END
GO

-- ============================================================
-- sp_ListProspeccaoFiltros
-- ============================================================
CREATE OR ALTER PROCEDURE sp_ListProspeccaoFiltros
    @apenas_ativos BIT = 0
AS
BEGIN
    SET NOCOUNT ON;
    SELECT
        id, nome, cnae, uf, municipio, portes, capital_minimo,
        ativo, ultima_execucao, total_importadas, criado_em
    FROM prospeccao_filtros
    WHERE @apenas_ativos = 0 OR ativo = 1
    ORDER BY criado_em DESC;
END
GO

-- ============================================================
-- sp_UpsertProspeccaoFiltro
-- ============================================================
CREATE OR ALTER PROCEDURE sp_UpsertProspeccaoFiltro
    @id             INT             = NULL,
    @nome           NVARCHAR(100),
    @cnae           NVARCHAR(10)    = NULL,
    @uf             NCHAR(2)        = NULL,
    @municipio      NVARCHAR(100)   = NULL,
    @portes         NVARCHAR(50)    = NULL,
    @capital_minimo DECIMAL(15,2)   = NULL,
    @ativo          BIT             = 1
AS
BEGIN
    SET NOCOUNT ON;

    IF @id IS NOT NULL AND EXISTS (SELECT 1 FROM prospeccao_filtros WHERE id = @id)
    BEGIN
        UPDATE prospeccao_filtros SET
            nome           = @nome,
            cnae           = @cnae,
            uf             = @uf,
            municipio      = @municipio,
            portes         = @portes,
            capital_minimo = @capital_minimo,
            ativo          = @ativo
        WHERE id = @id;

        SELECT id, 'updated' AS operacao FROM prospeccao_filtros WHERE id = @id;
    END
    ELSE
    BEGIN
        INSERT INTO prospeccao_filtros (nome, cnae, uf, municipio, portes, capital_minimo, ativo)
        VALUES (@nome, @cnae, @uf, @municipio, @portes, @capital_minimo, @ativo);

        SELECT SCOPE_IDENTITY() AS id, 'inserted' AS operacao;
    END
END
GO

-- ============================================================
-- sp_DeleteProspeccaoFiltro
-- ============================================================
CREATE OR ALTER PROCEDURE sp_DeleteProspeccaoFiltro
    @id INT
AS
BEGIN
    SET NOCOUNT ON;
    DELETE FROM prospeccao_filtros WHERE id = @id;
    SELECT @@ROWCOUNT AS deletado;
END
GO

-- ============================================================
-- sp_IniciarExecucao
-- Cria um novo registro de execução e retorna o ID
-- ============================================================
CREATE OR ALTER PROCEDURE sp_IniciarExecucao
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO prospeccao_execucoes (status) VALUES ('rodando');
    SELECT SCOPE_IDENTITY() AS execucao_id;
END
GO

-- ============================================================
-- sp_AtualizarExecucao
-- Atualiza contadores e status durante/após a execução
-- ============================================================
CREATE OR ALTER PROCEDURE sp_AtualizarExecucao
    @execucao_id     INT,
    @status          NVARCHAR(20)    = NULL,
    @total_vistas    INT             = NULL,
    @total_importadas INT            = NULL,
    @total_puladas   INT             = NULL,
    @total_erros     INT             = NULL
AS
BEGIN
    SET NOCOUNT ON;

    UPDATE prospeccao_execucoes SET
        status           = ISNULL(@status, status),
        total_vistas     = ISNULL(@total_vistas, total_vistas),
        total_importadas = ISNULL(@total_importadas, total_importadas),
        total_puladas    = ISNULL(@total_puladas, total_puladas),
        total_erros      = ISNULL(@total_erros, total_erros),
        finalizado_em    = CASE WHEN @status IN ('concluido','cancelado','erro') THEN GETDATE() ELSE finalizado_em END
    WHERE id = @execucao_id;

    SELECT id, status, total_vistas, total_importadas, total_puladas, total_erros,
           iniciado_em, finalizado_em
    FROM prospeccao_execucoes WHERE id = @execucao_id;
END
GO

-- ============================================================
-- sp_LogExecucao
-- Insere uma linha de log na execução
-- ============================================================
CREATE OR ALTER PROCEDURE sp_LogExecucao
    @execucao_id INT,
    @nivel       NVARCHAR(10) = 'info',
    @mensagem    NVARCHAR(500)
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO prospeccao_execucao_log (execucao_id, nivel, mensagem)
    VALUES (@execucao_id, @nivel, @mensagem);
    SELECT SCOPE_IDENTITY() AS id;
END
GO

-- ============================================================
-- sp_GetExecucaoStatus
-- Retorna status + últimas 50 linhas de log de uma execução
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetExecucaoStatus
    @execucao_id INT
AS
BEGIN
    SET NOCOUNT ON;

    -- Cabeçalho da execução
    SELECT id, status, total_vistas, total_importadas, total_puladas, total_erros,
           iniciado_em, finalizado_em
    FROM prospeccao_execucoes WHERE id = @execucao_id;

    -- Últimas 50 linhas de log
    SELECT TOP 50 id, nivel, mensagem, registrado_em
    FROM prospeccao_execucao_log
    WHERE execucao_id = @execucao_id
    ORDER BY id DESC;
END
GO

-- ============================================================
-- sp_GetUltimaExecucao
-- Retorna a execução mais recente (para polling no frontend)
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetUltimaExecucao
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @id INT = (SELECT MAX(id) FROM prospeccao_execucoes);

    IF @id IS NULL
    BEGIN
        SELECT NULL AS id, 'nenhuma' AS status,
               0 AS total_vistas, 0 AS total_importadas,
               0 AS total_puladas, 0 AS total_erros,
               NULL AS iniciado_em, NULL AS finalizado_em;

        SELECT TOP 0 id, nivel, mensagem, registrado_em
        FROM prospeccao_execucao_log;

        RETURN;
    END

    EXEC sp_GetExecucaoStatus @execucao_id = @id;
END
GO

-- ============================================================
-- sp_AtualizarFiltroExecucao
-- Marca última execução e incrementa total importadas do filtro
-- ============================================================
CREATE OR ALTER PROCEDURE sp_AtualizarFiltroExecucao
    @filtro_id        INT,
    @novas_importadas INT = 0
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE prospeccao_filtros SET
        ultima_execucao  = GETDATE(),
        total_importadas = total_importadas + @novas_importadas
    WHERE id = @filtro_id;
END
GO

-- ============================================================
-- sp_GetCNAEsClientesWoli
-- Retorna CNAEs únicos de empresas onde LMS detectado = Woli
-- Usado pela expansão inteligente de filtros
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetCNAEsClientesWoli
AS
BEGIN
    SET NOCOUNT ON;

    SELECT DISTINCT
        e.cnae_principal AS cnae,
        e.cnae_descricao,
        COUNT(e.id) AS total_clientes
    FROM empresas e
    INNER JOIN (
        SELECT empresa_id
        FROM empresas_lms
        WHERE lms_detectado = 'Woli'
    ) lms ON lms.empresa_id = e.id
    WHERE e.cnae_principal IS NOT NULL
    GROUP BY e.cnae_principal, e.cnae_descricao
    ORDER BY total_clientes DESC;
END
GO

PRINT '==> Migration 003 executada com sucesso.';
GO
