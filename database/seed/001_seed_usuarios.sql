-- ============================================================
-- Woli Nexus — Seed: Usuário Admin inicial
-- ============================================================

USE WoliNexus;
GO

-- Senha padrão: 'WoliNexus@2026' (hash bcrypt - alterar em produção)
IF NOT EXISTS (SELECT 1 FROM usuarios WHERE email = 'admin@woli.com.br')
BEGIN
    INSERT INTO usuarios (nome, email, senha_hash)
    VALUES (
        N'Administrador',
        'admin@woli.com.br',
        '$2b$12$placeholder_hash_trocar_em_producao'
    );
    PRINT 'Usuário admin criado.';
END
GO
