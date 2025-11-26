-- =================================================================
-- SCRIPT MESTRE DE CRIAÇÃO DO BANCO DE DADOS
-- Projeto Final: Sistema de Publicidade Inteligente (IoT + IA)
-- =================================================================

-- 1. TABELA DE USUÁRIOS (AUTENTICAÇÃO)
-- Cria a tabela para login no sistema administrativo
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL
);

-- Insere o usuário administrador padrão (admin / senha123)
-- O hash pode precisar ser resetado via script Python dependendo da versão do Werkzeug
INSERT IGNORE INTO users (username, password_hash)
VALUES (
    'admin', 
    'scrypt:32768:8:1$pyb0TF5R1KDzcr5f$cad55881a4f329c83e9c432e286e3577529a56068d6b94347bd406bb08516f5b81928ff2f5f188314f2b3b9c5b56155567a09115c9182b005305633faf41c2e3'
);

-- 2. TABELA DE PERFIL PÚBLICO (DADOS DE IA)
-- Armazena o histórico de detecções e análises de perfil
CREATE TABLE IF NOT EXISTS perfil_publico (
    id INT AUTO_INCREMENT PRIMARY KEY,
    
    -- Dados Temporais da Captura (Metadados do Arquivo)
    data DATE,
    hora TIME,
    
    -- Dados Demográficos (DeepFace)
    sexo VARCHAR(5),          -- 'H' ou 'M'
    idade INT,
    perfil VARCHAR(10),       -- Ex: 'H05', 'M02'
    
    -- Dados de Aparência e Emoção (DeepFace)
    oculos VARCHAR(3),        -- 'Sim', 'Nao' ou 'N/A'
    pele VARCHAR(50),         -- Ex: 'Branco', 'Pardo', 'Negro'
    sentimento VARCHAR(50),   -- Ex: 'Alegre', 'Triste'
    
    -- Auditoria e Rastreabilidade
    nomedoarquivo VARCHAR(255), -- Nome do arquivo de imagem original
    data_processamento DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP -- Quando foi inserido no banco
) ENGINE=InnoDB;

-- FIM DO SCRIPT