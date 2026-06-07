CREATE DATABASE IF NOT EXISTS urbanflow;
USE urbanflow;

CREATE TABLE IF NOT EXISTS motoristas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    cnh VARCHAR(30) NOT NULL,
    telefone VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS veiculos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    placa VARCHAR(10) NOT NULL UNIQUE,
    modelo VARCHAR(100),
    motorista_id INT,
    status VARCHAR(30) DEFAULT 'ativo',
    FOREIGN KEY (motorista_id) REFERENCES motoristas(id)
);

CREATE TABLE IF NOT EXISTS viagens (
    id INT AUTO_INCREMENT PRIMARY KEY,
    veiculo_id INT NOT NULL,
    origem VARCHAR(100),
    destino VARCHAR(100),
    data_inicio DATETIME DEFAULT CURRENT_TIMESTAMP,
    data_fim DATETIME NULL,
    FOREIGN KEY (veiculo_id) REFERENCES veiculos(id)
);

CREATE TABLE IF NOT EXISTS posicoes_gps (
    id INT AUTO_INCREMENT PRIMARY KEY,
    viagem_id INT NOT NULL,
    latitude DECIMAL(10,7) NOT NULL,
    longitude DECIMAL(10,7) NOT NULL,
    velocidade DECIMAL(5,2) NOT NULL,
    combustivel DECIMAL(5,2) NOT NULL,
    motor_ligado BOOLEAN NOT NULL,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (viagem_id) REFERENCES viagens(id)
);

CREATE TABLE IF NOT EXISTS alertas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    veiculo_id INT NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    mensagem TEXT NOT NULL,
    criticidade VARCHAR(20) DEFAULT 'media',
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (veiculo_id) REFERENCES veiculos(id)
);

INSERT INTO motoristas (nome, cnh, telefone) VALUES
('Carlos Silva', '12345678900', '(91) 99999-1111'),
('Mariana Costa', '98765432100', '(91) 99999-2222'),
('Rafael Souza', '45678912300', '(91) 99999-3333');

INSERT INTO veiculos (placa, modelo, motorista_id, status) VALUES
('JVM1A23', 'Fiat Fiorino', 1, 'ativo'),
('QDX4B91', 'Volkswagen Delivery', 2, 'ativo'),
('OTZ7C45', 'Mercedes-Benz Sprinter', 3, 'ativo');

INSERT INTO viagens (veiculo_id, origem, destino) VALUES
(1, 'Belém - Centro', 'Ananindeua'),
(2, 'Belém - Umarizal', 'Icoaraci'),
(3, 'Belém - Batista Campos', 'Marituba');