USE WoliNexus;
GO

IF EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('prospeccao_config') AND name = 'max_paginas_por_filtro')
BEGIN
    -- Adiciona nova coluna
    ALTER TABLE prospeccao_config ADD max_empresas_por_filtro INT NOT NULL DEFAULT 20;
    EXEC('UPDATE prospeccao_config SET max_empresas_por_filtro = max_paginas_por_filtro * 20');

    -- Remove constraint DEFAULT da coluna antiga antes de dropá-la
    DECLARE @constraint NVARCHAR(200)
    SELECT @constraint = dc.name
    FROM sys.default_constraints dc
    JOIN sys.columns c ON dc.parent_object_id = c.object_id AND dc.parent_column_id = c.column_id
    WHERE c.object_id = OBJECT_ID('prospeccao_config') AND c.name = 'max_paginas_por_filtro'

    IF @constraint IS NOT NULL
        EXEC('ALTER TABLE prospeccao_config DROP CONSTRAINT ' + @constraint)

    ALTER TABLE prospeccao_config DROP COLUMN max_paginas_por_filtro;
    PRINT 'Coluna renomeada: max_paginas_por_filtro → max_empresas_por_filtro';
END
ELSE
    PRINT 'Coluna max_empresas_por_filtro já existe — nada a fazer.';
GO

CREATE OR ALTER PROCEDURE sp_GetProspeccaoConfig
AS
BEGIN
    SET NOCOUNT ON;
    SELECT TOP 1
        id, ativo, max_empresas_por_filtro,
        enriquecer_lms, enriquecer_decisores, enriquecer_mencoes,
        analisar_ia, score_minimo_ia, expandir_cnae_clientes, atualizado_em
    FROM prospeccao_config ORDER BY id;
END
GO

CREATE OR ALTER PROCEDURE sp_SaveProspeccaoConfig
    @ativo                   BIT,
    @max_empresas_por_filtro INT,
    @enriquecer_lms          BIT,
    @enriquecer_decisores    BIT,
    @enriquecer_mencoes      BIT,
    @analisar_ia             BIT,
    @score_minimo_ia         INT,
    @expandir_cnae_clientes  BIT
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE prospeccao_config SET
        ativo                    = @ativo,
        max_empresas_por_filtro  = @max_empresas_por_filtro,
        enriquecer_lms           = @enriquecer_lms,
        enriquecer_decisores     = @enriquecer_decisores,
        enriquecer_mencoes       = @enriquecer_mencoes,
        analisar_ia              = @analisar_ia,
        score_minimo_ia          = @score_minimo_ia,
        expandir_cnae_clientes   = @expandir_cnae_clientes,
        atualizado_em            = GETDATE()
    WHERE id = (SELECT MIN(id) FROM prospeccao_config);

    SELECT TOP 1
        id, ativo, max_empresas_por_filtro,
        enriquecer_lms, enriquecer_decisores, enriquecer_mencoes,
        analisar_ia, score_minimo_ia, expandir_cnae_clientes, atualizado_em
    FROM prospeccao_config ORDER BY id;
END
GO

PRINT '==> Migration 004 executada com sucesso.';
GO
