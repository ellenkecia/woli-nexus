-- ============================================================
-- Woli Nexus — Stored Procedures
-- ============================================================

USE WoliNexus;
GO

-- ============================================================
-- sp_UpsertEmpresa
-- Insert ou Update sem duplicar CNPJ (AC 08)
-- ============================================================
CREATE OR ALTER PROCEDURE sp_UpsertEmpresa
    @cnpj           NVARCHAR(18),
    @razao_social   NVARCHAR(200),
    @nome_fantasia  NVARCHAR(200)   = NULL,
    @cnae_principal NVARCHAR(10)    = NULL,
    @cnae_descricao NVARCHAR(300)   = NULL,
    @logradouro     NVARCHAR(200)   = NULL,
    @numero         NVARCHAR(20)    = NULL,
    @complemento    NVARCHAR(100)   = NULL,
    @bairro         NVARCHAR(100)   = NULL,
    @cidade         NVARCHAR(100)   = NULL,
    @estado         NCHAR(2)        = NULL,
    @cep            NVARCHAR(9)     = NULL,
    @telefone       NVARCHAR(20)    = NULL,
    @website        NVARCHAR(300)   = NULL,
    @score_fit      DECIMAL(5,2)    = NULL
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (SELECT 1 FROM empresas WHERE cnpj = @cnpj)
    BEGIN
        UPDATE empresas SET
            razao_social    = @razao_social,
            nome_fantasia   = ISNULL(@nome_fantasia, nome_fantasia),
            cnae_principal  = ISNULL(@cnae_principal, cnae_principal),
            cnae_descricao  = ISNULL(@cnae_descricao, cnae_descricao),
            logradouro      = ISNULL(@logradouro, logradouro),
            numero          = ISNULL(@numero, numero),
            complemento     = ISNULL(@complemento, complemento),
            bairro          = ISNULL(@bairro, bairro),
            cidade          = ISNULL(@cidade, cidade),
            estado          = ISNULL(@estado, estado),
            cep             = ISNULL(@cep, cep),
            telefone        = ISNULL(@telefone, telefone),
            website         = ISNULL(@website, website),
            score_fit       = ISNULL(@score_fit, score_fit),
            atualizado_em   = GETDATE()
        WHERE cnpj = @cnpj;

        SELECT id, 'updated' AS operacao FROM empresas WHERE cnpj = @cnpj;
    END
    ELSE
    BEGIN
        INSERT INTO empresas (
            cnpj, razao_social, nome_fantasia, cnae_principal, cnae_descricao,
            logradouro, numero, complemento, bairro, cidade, estado, cep,
            telefone, website, score_fit
        ) VALUES (
            @cnpj, @razao_social, @nome_fantasia, @cnae_principal, @cnae_descricao,
            @logradouro, @numero, @complemento, @bairro, @cidade, @estado, @cep,
            @telefone, @website, ISNULL(@score_fit, 0)
        );

        SELECT SCOPE_IDENTITY() AS id, 'inserted' AS operacao;
    END
END
GO

-- ============================================================
-- sp_GetEmpresaByCNPJ
-- ============================================================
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
        e.score_fit, e.criado_em, e.atualizado_em,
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

-- ============================================================
-- sp_ListEmpresas
-- Lista com filtros opcionais
-- ============================================================
CREATE OR ALTER PROCEDURE sp_ListEmpresas
    @cidade         NVARCHAR(100)   = NULL,
    @estado         NCHAR(2)        = NULL,
    @cnae_principal NVARCHAR(10)    = NULL,
    @com_lms        BIT             = NULL,
    @pagina         INT             = 1,
    @por_pagina     INT             = 20
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @offset INT = (@pagina - 1) * @por_pagina;

    SELECT
        e.id, e.cnpj, e.razao_social, e.nome_fantasia,
        e.cidade, e.estado, e.cnae_principal, e.cnae_descricao,
        e.website, e.score_fit, e.atualizado_em,
        lms.lms_detectado
    FROM empresas e
    LEFT JOIN (
        SELECT empresa_id, lms_detectado,
               ROW_NUMBER() OVER (PARTITION BY empresa_id ORDER BY scan_em DESC) AS rn
        FROM empresas_lms
    ) lms ON lms.empresa_id = e.id AND lms.rn = 1
    WHERE
        (@cidade IS NULL OR e.cidade = @cidade) AND
        (@estado IS NULL OR e.estado = @estado) AND
        (@cnae_principal IS NULL OR e.cnae_principal = @cnae_principal) AND
        (@com_lms IS NULL OR (@com_lms = 1 AND lms.lms_detectado IS NOT NULL)
                          OR (@com_lms = 0 AND lms.lms_detectado IS NULL))
    ORDER BY e.score_fit DESC, e.atualizado_em DESC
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
        (@cidade IS NULL OR e.cidade = @cidade) AND
        (@estado IS NULL OR e.estado = @estado) AND
        (@cnae_principal IS NULL OR e.cnae_principal = @cnae_principal) AND
        (@com_lms IS NULL OR (@com_lms = 1 AND lms.lms_detectado IS NOT NULL)
                          OR (@com_lms = 0 AND lms.lms_detectado IS NULL));
END
GO

-- ============================================================
-- sp_SaveLMSResult
-- ============================================================
CREATE OR ALTER PROCEDURE sp_SaveLMSResult
    @empresa_id     INT,
    @lms_detectado  NVARCHAR(100),
    @url_detectada  NVARCHAR(500)   = NULL,
    @confianca      DECIMAL(5,2)    = 0
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO empresas_lms (empresa_id, lms_detectado, url_detectada, confianca)
    VALUES (@empresa_id, @lms_detectado, @url_detectada, @confianca);

    SELECT SCOPE_IDENTITY() AS id;
END
GO

-- ============================================================
-- sp_UpsertDecisor
-- Insert ou Update de contato LinkedIn
-- ============================================================
CREATE OR ALTER PROCEDURE sp_UpsertDecisor
    @empresa_id     INT,
    @nome           NVARCHAR(200),
    @cargo          NVARCHAR(200)   = NULL,
    @linkedin_url   NVARCHAR(500)   = NULL,
    @email          NVARCHAR(150)   = NULL
AS
BEGIN
    SET NOCOUNT ON;

    IF @linkedin_url IS NOT NULL AND EXISTS (
        SELECT 1 FROM decisores WHERE linkedin_url = @linkedin_url
    )
    BEGIN
        UPDATE decisores SET
            nome          = @nome,
            cargo         = ISNULL(@cargo, cargo),
            email         = ISNULL(@email, email),
            ativo         = 1,
            atualizado_em = GETDATE()
        WHERE linkedin_url = @linkedin_url;

        SELECT id, 'updated' AS operacao FROM decisores WHERE linkedin_url = @linkedin_url;
    END
    ELSE
    BEGIN
        INSERT INTO decisores (empresa_id, nome, cargo, linkedin_url, email)
        VALUES (@empresa_id, @nome, @cargo, @linkedin_url, @email);

        SELECT SCOPE_IDENTITY() AS id, 'inserted' AS operacao;
    END
END
GO

-- ============================================================
-- sp_GetDecisoresByEmpresa
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetDecisoresByEmpresa
    @empresa_id INT,
    @usuario_id INT = NULL  -- para log LGPD (AC 14)
AS
BEGIN
    SET NOCOUNT ON;

    -- Log LGPD: registra quem consultou dados de pessoas físicas
    IF @usuario_id IS NOT NULL
    BEGIN
        INSERT INTO auditoria_acesso (usuario_id, tipo_dado, dado_id, acao)
        VALUES (@usuario_id, 'empresa_decisores', @empresa_id, 'visualizou');
    END

    SELECT id, empresa_id, nome, cargo, linkedin_url, email, ativo, criado_em
    FROM decisores
    WHERE empresa_id = @empresa_id AND ativo = 1
    ORDER BY nome;
END
GO

-- ============================================================
-- sp_GetDossie360
-- Retorna todos os dados consolidados de uma empresa (AC 06)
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

    -- Dados da empresa
    SELECT
        e.id, e.cnpj, e.razao_social, e.nome_fantasia,
        e.cnae_principal, e.cnae_descricao,
        e.logradouro, e.numero, e.complemento, e.bairro,
        e.cidade, e.estado, e.cep, e.telefone, e.website,
        e.score_fit, e.criado_em, e.atualizado_em
    FROM empresas e
    WHERE e.id = @empresa_id;

    -- LMS detectados
    SELECT lms_detectado, url_detectada, confianca, scan_em
    FROM empresas_lms
    WHERE empresa_id = @empresa_id
    ORDER BY scan_em DESC;

    -- Decisores
    SELECT id, nome, cargo, linkedin_url, email
    FROM decisores
    WHERE empresa_id = @empresa_id AND ativo = 1
    ORDER BY nome;

    -- Último acesso à demo (se houver)
    SELECT TOP 1
        da.acessado_em, da.ip_address,
        dl.token, u.nome AS comercial_responsavel
    FROM demo_acessos da
    INNER JOIN demo_links dl ON dl.id = da.demo_link_id
    INNER JOIN usuarios u ON u.id = dl.usuario_id
    WHERE dl.empresa_id = @empresa_id
    ORDER BY da.acessado_em DESC;
END
GO

-- ============================================================
-- sp_CreateDemoLink
-- ============================================================
CREATE OR ALTER PROCEDURE sp_CreateDemoLink
    @decisor_id INT,
    @empresa_id INT,
    @usuario_id INT,
    @expira_em  DATETIME2 = NULL
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @token UNIQUEIDENTIFIER = NEWID();

    INSERT INTO demo_links (token, decisor_id, empresa_id, usuario_id, expira_em)
    VALUES (@token, @decisor_id, @empresa_id, @usuario_id, @expira_em);

    SELECT SCOPE_IDENTITY() AS id, @token AS token;
END
GO

-- ============================================================
-- sp_RegistrarAcessoDemo
-- Registra acesso ao link de demo (AC 11)
-- ============================================================
CREATE OR ALTER PROCEDURE sp_RegistrarAcessoDemo
    @token      UNIQUEIDENTIFIER,
    @ip_address NVARCHAR(45)    = NULL,
    @user_agent NVARCHAR(500)   = NULL
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @link_id    INT;
    DECLARE @empresa_id INT;
    DECLARE @decisor_id INT;
    DECLARE @usuario_id INT;
    DECLARE @eh_primeiro_acesso BIT = 0;

    SELECT
        @link_id    = dl.id,
        @empresa_id = dl.empresa_id,
        @decisor_id = dl.decisor_id,
        @usuario_id = dl.usuario_id
    FROM demo_links dl
    WHERE dl.token = @token AND dl.ativo = 1
      AND (dl.expira_em IS NULL OR dl.expira_em > GETDATE());

    IF @link_id IS NULL
    BEGIN
        SELECT -1 AS acesso_id, 'link_invalido' AS status;
        RETURN;
    END

    -- Verifica se é o primeiro acesso
    IF NOT EXISTS (SELECT 1 FROM demo_acessos WHERE demo_link_id = @link_id)
        SET @eh_primeiro_acesso = 1;

    INSERT INTO demo_acessos (demo_link_id, ip_address, user_agent)
    VALUES (@link_id, @ip_address, @user_agent);

    DECLARE @acesso_id INT = SCOPE_IDENTITY();

    -- Cria notificação para o comercial responsável no primeiro acesso (AC 12)
    IF @eh_primeiro_acesso = 1
    BEGIN
        DECLARE @empresa_nome NVARCHAR(200);
        DECLARE @decisor_nome NVARCHAR(200);

        SELECT @empresa_nome = razao_social FROM empresas WHERE id = @empresa_id;
        SELECT @decisor_nome = nome FROM decisores WHERE id = @decisor_id;

        INSERT INTO notificacoes (usuario_id, tipo, titulo, mensagem, empresa_id, decisor_id)
        VALUES (
            @usuario_id,
            'demo_acesso',
            N'Lead acessou a demonstração!',
            CONCAT(N'', @decisor_nome, N' de ', @empresa_nome, N' acabou de acessar o link da demo.'),
            @empresa_id,
            @decisor_id
        );
    END

    SELECT @acesso_id AS acesso_id, 'ok' AS status, @eh_primeiro_acesso AS primeiro_acesso;
END
GO

-- ============================================================
-- sp_RegistrarModuloDemo
-- Registra módulo visualizado e tempo (AC 13)
-- ============================================================
CREATE OR ALTER PROCEDURE sp_RegistrarModuloDemo
    @acesso_id      INT,
    @modulo_nome    NVARCHAR(200),
    @tempo_segundos INT = 0
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (SELECT 1 FROM demo_modulos WHERE demo_acesso_id = @acesso_id AND modulo_nome = @modulo_nome)
    BEGIN
        UPDATE demo_modulos SET
            tempo_segundos = tempo_segundos + @tempo_segundos,
            registrado_em  = GETDATE()
        WHERE demo_acesso_id = @acesso_id AND modulo_nome = @modulo_nome;
    END
    ELSE
    BEGIN
        INSERT INTO demo_modulos (demo_acesso_id, modulo_nome, tempo_segundos)
        VALUES (@acesso_id, @modulo_nome, @tempo_segundos);
    END

    SELECT SCOPE_IDENTITY() AS id;
END
GO

-- ============================================================
-- sp_GetTimelineEmpresa
-- Histórico completo de interações por empresa
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetTimelineEmpresa
    @empresa_id INT,
    @pagina     INT = 1,
    @por_pagina INT = 30
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @offset INT = (@pagina - 1) * @por_pagina;

    SELECT
        'demo_acesso'       AS tipo_evento,
        da.acessado_em      AS ocorrido_em,
        d.nome              AS decisor_nome,
        d.cargo             AS decisor_cargo,
        u.nome              AS usuario_responsavel,
        da.ip_address,
        NULL                AS detalhe
    FROM demo_acessos da
    INNER JOIN demo_links dl ON dl.id = da.demo_link_id
    INNER JOIN decisores d   ON d.id  = dl.decisor_id
    INNER JOIN usuarios u    ON u.id  = dl.usuario_id
    WHERE dl.empresa_id = @empresa_id

    ORDER BY ocorrido_em DESC
    OFFSET @offset ROWS FETCH NEXT @por_pagina ROWS ONLY;
END
GO

-- ============================================================
-- sp_GetNotificacoes
-- Lista notificações do usuário (lidas e não lidas)
-- ============================================================
CREATE OR ALTER PROCEDURE sp_GetNotificacoes
    @usuario_id     INT,
    @apenas_nao_lidas BIT = 0,
    @pagina         INT = 1,
    @por_pagina     INT = 20
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @offset INT = (@pagina - 1) * @por_pagina;

    SELECT
        n.id, n.tipo, n.titulo, n.mensagem,
        n.lida, n.criado_em, n.lida_em,
        e.razao_social AS empresa_nome,
        d.nome AS decisor_nome
    FROM notificacoes n
    LEFT JOIN empresas e  ON e.id = n.empresa_id
    LEFT JOIN decisores d ON d.id = n.decisor_id
    WHERE n.usuario_id = @usuario_id
      AND (@apenas_nao_lidas = 0 OR n.lida = 0)
    ORDER BY n.criado_em DESC
    OFFSET @offset ROWS FETCH NEXT @por_pagina ROWS ONLY;
END
GO

-- ============================================================
-- sp_MarcarNotificacaoLida
-- ============================================================
CREATE OR ALTER PROCEDURE sp_MarcarNotificacaoLida
    @notificacao_id INT,
    @usuario_id     INT
AS
BEGIN
    SET NOCOUNT ON;

    UPDATE notificacoes SET
        lida    = 1,
        lida_em = GETDATE()
    WHERE id = @notificacao_id AND usuario_id = @usuario_id;

    SELECT @@ROWCOUNT AS atualizado;
END
GO

-- ============================================================
-- sp_LogAcessoDados (LGPD - AC 14)
-- Registro manual de acesso a dados sensíveis
-- ============================================================
CREATE OR ALTER PROCEDURE sp_LogAcessoDados
    @usuario_id INT,
    @tipo_dado  NVARCHAR(100),
    @dado_id    INT,
    @acao       NVARCHAR(50),
    @ip_address NVARCHAR(45) = NULL
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO auditoria_acesso (usuario_id, tipo_dado, dado_id, acao, ip_address)
    VALUES (@usuario_id, @tipo_dado, @dado_id, @acao, @ip_address);

    SELECT SCOPE_IDENTITY() AS id;
END
GO

-- ============================================================
-- sp_UpdateEmpresaWebsite
-- Atualiza o website de uma empresa por ID
-- ============================================================
CREATE OR ALTER PROCEDURE sp_UpdateEmpresaWebsite
    @empresa_id INT,
    @website    NVARCHAR(300)
AS
BEGIN
    SET NOCOUNT ON;

    UPDATE empresas
    SET website = @website, atualizado_em = GETDATE()
    WHERE id = @empresa_id;

    IF @@ROWCOUNT = 0
        RETURN;

    SELECT id, cnpj, razao_social, nome_fantasia, website
    FROM empresas
    WHERE id = @empresa_id;
END
GO

PRINT '==> Todas as procedures criadas com sucesso.';
GO
