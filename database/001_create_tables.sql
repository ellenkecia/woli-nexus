-- ============================================================
-- Woli Nexus — Criação de Tabelas
-- Executar em ordem no SQL Server Management Studio
-- ============================================================

USE WoliNexus;
GO

-- ============================================================
-- USUARIOS
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='usuarios' AND xtype='U')
BEGIN
    CREATE TABLE usuarios (
        id            INT IDENTITY(1,1)   NOT NULL,
        nome          NVARCHAR(100)       NOT NULL,
        email         NVARCHAR(150)       NOT NULL,
        senha_hash    NVARCHAR(255)       NOT NULL,
        ativo         BIT                 NOT NULL DEFAULT 1,
        criado_em     DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_usuarios PRIMARY KEY (id),
        CONSTRAINT UQ_usuarios_email UNIQUE (email)
    );
    PRINT 'Tabela usuarios criada.';
END
GO

-- ============================================================
-- EMPRESAS
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='empresas' AND xtype='U')
BEGIN
    CREATE TABLE empresas (
        id              INT IDENTITY(1,1)   NOT NULL,
        cnpj            NVARCHAR(18)        NOT NULL,
        razao_social    NVARCHAR(200)       NOT NULL,
        nome_fantasia   NVARCHAR(200)       NULL,
        cnae_principal  NVARCHAR(10)        NULL,
        cnae_descricao  NVARCHAR(300)       NULL,
        logradouro      NVARCHAR(200)       NULL,
        numero          NVARCHAR(20)        NULL,
        complemento     NVARCHAR(100)       NULL,
        bairro          NVARCHAR(100)       NULL,
        cidade          NVARCHAR(100)       NULL,
        estado          NCHAR(2)            NULL,
        cep             NVARCHAR(9)         NULL,
        telefone        NVARCHAR(20)        NULL,
        website         NVARCHAR(300)       NULL,
        score_fit       DECIMAL(5,2)        NULL DEFAULT 0,
        criado_em       DATETIME2           NOT NULL DEFAULT GETDATE(),
        atualizado_em   DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_empresas PRIMARY KEY (id),
        CONSTRAINT UQ_empresas_cnpj UNIQUE (cnpj)
    );
    CREATE INDEX IX_empresas_cidade_estado ON empresas (cidade, estado);
    CREATE INDEX IX_empresas_cnae ON empresas (cnae_principal);
    PRINT 'Tabela empresas criada.';
END
GO

-- ============================================================
-- EMPRESAS_LMS
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='empresas_lms' AND xtype='U')
BEGIN
    CREATE TABLE empresas_lms (
        id              INT IDENTITY(1,1)   NOT NULL,
        empresa_id      INT                 NOT NULL,
        lms_detectado   NVARCHAR(100)       NOT NULL,
        url_detectada   NVARCHAR(500)       NULL,
        confianca       DECIMAL(5,2)        NOT NULL DEFAULT 0,
        scan_em         DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_empresas_lms PRIMARY KEY (id),
        CONSTRAINT FK_empresas_lms_empresa FOREIGN KEY (empresa_id)
            REFERENCES empresas (id)
    );
    CREATE INDEX IX_empresas_lms_empresa ON empresas_lms (empresa_id);
    PRINT 'Tabela empresas_lms criada.';
END
GO

-- ============================================================
-- DECISORES
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='decisores' AND xtype='U')
BEGIN
    CREATE TABLE decisores (
        id              INT IDENTITY(1,1)   NOT NULL,
        empresa_id      INT                 NOT NULL,
        nome            NVARCHAR(200)       NOT NULL,
        cargo           NVARCHAR(200)       NULL,
        linkedin_url    NVARCHAR(500)       NULL,
        email           NVARCHAR(150)       NULL,
        ativo           BIT                 NOT NULL DEFAULT 1,
        criado_em       DATETIME2           NOT NULL DEFAULT GETDATE(),
        atualizado_em   DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_decisores PRIMARY KEY (id),
        CONSTRAINT FK_decisores_empresa FOREIGN KEY (empresa_id)
            REFERENCES empresas (id)
    );
    CREATE INDEX IX_decisores_empresa ON decisores (empresa_id);
    PRINT 'Tabela decisores criada.';
END
GO

-- ============================================================
-- DEMO_LINKS
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='demo_links' AND xtype='U')
BEGIN
    CREATE TABLE demo_links (
        id              INT IDENTITY(1,1)       NOT NULL,
        token           UNIQUEIDENTIFIER        NOT NULL DEFAULT NEWID(),
        decisor_id      INT                     NOT NULL,
        empresa_id      INT                     NOT NULL,
        usuario_id      INT                     NOT NULL,
        ativo           BIT                     NOT NULL DEFAULT 1,
        criado_em       DATETIME2               NOT NULL DEFAULT GETDATE(),
        expira_em       DATETIME2               NULL,
        CONSTRAINT PK_demo_links PRIMARY KEY (id),
        CONSTRAINT UQ_demo_links_token UNIQUE (token),
        CONSTRAINT FK_demo_links_decisor FOREIGN KEY (decisor_id)
            REFERENCES decisores (id),
        CONSTRAINT FK_demo_links_empresa FOREIGN KEY (empresa_id)
            REFERENCES empresas (id),
        CONSTRAINT FK_demo_links_usuario FOREIGN KEY (usuario_id)
            REFERENCES usuarios (id)
    );
    PRINT 'Tabela demo_links criada.';
END
GO

-- ============================================================
-- DEMO_ACESSOS
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='demo_acessos' AND xtype='U')
BEGIN
    CREATE TABLE demo_acessos (
        id              INT IDENTITY(1,1)   NOT NULL,
        demo_link_id    INT                 NOT NULL,
        ip_address      NVARCHAR(45)        NULL,
        user_agent      NVARCHAR(500)       NULL,
        acessado_em     DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_demo_acessos PRIMARY KEY (id),
        CONSTRAINT FK_demo_acessos_link FOREIGN KEY (demo_link_id)
            REFERENCES demo_links (id)
    );
    CREATE INDEX IX_demo_acessos_link ON demo_acessos (demo_link_id);
    PRINT 'Tabela demo_acessos criada.';
END
GO

-- ============================================================
-- DEMO_MODULOS
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='demo_modulos' AND xtype='U')
BEGIN
    CREATE TABLE demo_modulos (
        id              INT IDENTITY(1,1)   NOT NULL,
        demo_acesso_id  INT                 NOT NULL,
        modulo_nome     NVARCHAR(200)       NOT NULL,
        tempo_segundos  INT                 NOT NULL DEFAULT 0,
        registrado_em   DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_demo_modulos PRIMARY KEY (id),
        CONSTRAINT FK_demo_modulos_acesso FOREIGN KEY (demo_acesso_id)
            REFERENCES demo_acessos (id)
    );
    CREATE INDEX IX_demo_modulos_acesso ON demo_modulos (demo_acesso_id);
    PRINT 'Tabela demo_modulos criada.';
END
GO

-- ============================================================
-- NOTIFICACOES
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='notificacoes' AND xtype='U')
BEGIN
    CREATE TABLE notificacoes (
        id              INT IDENTITY(1,1)   NOT NULL,
        usuario_id      INT                 NOT NULL,
        tipo            NVARCHAR(50)        NOT NULL,
        titulo          NVARCHAR(200)       NOT NULL,
        mensagem        NVARCHAR(1000)      NULL,
        empresa_id      INT                 NULL,
        decisor_id      INT                 NULL,
        lida            BIT                 NOT NULL DEFAULT 0,
        criado_em       DATETIME2           NOT NULL DEFAULT GETDATE(),
        lida_em         DATETIME2           NULL,
        CONSTRAINT PK_notificacoes PRIMARY KEY (id),
        CONSTRAINT FK_notificacoes_usuario FOREIGN KEY (usuario_id)
            REFERENCES usuarios (id),
        CONSTRAINT FK_notificacoes_empresa FOREIGN KEY (empresa_id)
            REFERENCES empresas (id),
        CONSTRAINT FK_notificacoes_decisor FOREIGN KEY (decisor_id)
            REFERENCES decisores (id)
    );
    CREATE INDEX IX_notificacoes_usuario_lida ON notificacoes (usuario_id, lida);
    PRINT 'Tabela notificacoes criada.';
END
GO

-- ============================================================
-- AUDITORIA_ACESSO (LGPD - AC 14)
-- ============================================================
IF NOT EXISTS (SELECT 1 FROM sysobjects WHERE name='auditoria_acesso' AND xtype='U')
BEGIN
    CREATE TABLE auditoria_acesso (
        id              INT IDENTITY(1,1)   NOT NULL,
        usuario_id      INT                 NOT NULL,
        tipo_dado       NVARCHAR(100)       NOT NULL,
        dado_id         INT                 NOT NULL,
        acao            NVARCHAR(50)        NOT NULL,
        ip_address      NVARCHAR(45)        NULL,
        acessado_em     DATETIME2           NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_auditoria_acesso PRIMARY KEY (id),
        CONSTRAINT FK_auditoria_usuario FOREIGN KEY (usuario_id)
            REFERENCES usuarios (id)
    );
    CREATE INDEX IX_auditoria_usuario ON auditoria_acesso (usuario_id);
    CREATE INDEX IX_auditoria_dado ON auditoria_acesso (tipo_dado, dado_id);
    PRINT 'Tabela auditoria_acesso criada.';
END
GO

PRINT '==> Todas as tabelas criadas com sucesso.';
GO
