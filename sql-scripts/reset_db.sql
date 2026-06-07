-- ============================================================
-- UrbanFlow — Reset completo do banco
-- Respeita foreign keys desligando as checagens temporariamente
-- ============================================================

SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE alertas;
TRUNCATE TABLE posicoes_gps;
TRUNCATE TABLE viagens;

-- Descomente para também limpar veículos e motoristas:
-- TRUNCATE TABLE veiculos;
-- TRUNCATE TABLE motoristas;

SET FOREIGN_KEY_CHECKS = 1;

-- Reinicia os AUTO_INCREMENT para IDs começarem do 1
ALTER TABLE alertas      AUTO_INCREMENT = 1;
ALTER TABLE posicoes_gps AUTO_INCREMENT = 1;
ALTER TABLE viagens      AUTO_INCREMENT = 1;

-- Reinsere viagens iniciais (do schema original)
-- Comente estas linhas se quiser deixar o subscriber criar as viagens automaticamente
-- INSERT INTO viagens (veiculo_id, origem, destino) VALUES
-- (1, 'Belém - Centro',          'Ananindeua'),
-- (2, 'Belém - Umarizal',        'Icoaraci'),
-- (3, 'Belém - Batista Campos',  'Marituba');

-- Confirmação
SELECT 'alertas'      AS tabela, COUNT(*) AS registros FROM alertas
UNION ALL
SELECT 'posicoes_gps',           COUNT(*)               FROM posicoes_gps
UNION ALL
SELECT 'viagens',                COUNT(*)               FROM viagens;