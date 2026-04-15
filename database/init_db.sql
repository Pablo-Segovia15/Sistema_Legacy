-- Crear base de datos
CREATE DATABASE IF NOT EXISTS sistema_oficios;
USE sistema_oficios;

-- ==================== TABLAS EXISTENTES ====================

-- Tabla de funcionarios
CREATE TABLE IF NOT EXISTS funcionarios (
    id_funcionario INT PRIMARY KEY AUTO_INCREMENT,
    nombre_completo VARCHAR(100) NOT NULL,
    cargo VARCHAR(50),
    area VARCHAR(50)
);

-- Tabla de oficios
CREATE TABLE IF NOT EXISTS oficios (
    id_oficio INT PRIMARY KEY AUTO_INCREMENT,
    numero_oficio VARCHAR(20) UNIQUE NOT NULL,
    fecha_emision DATE NOT NULL,
    asunto TEXT,
    dependencia_origen VARCHAR(100),
    estado CHAR(1) DEFAULT 'A',
    funcionario_id INT,
    FOREIGN KEY (funcionario_id) REFERENCES funcionarios(id_funcionario)
);

-- Tabla de cancelaciones
CREATE TABLE IF NOT EXISTS cancelaciones (
    id_cancelacion INT PRIMARY KEY AUTO_INCREMENT,
    oficio_id INT UNIQUE NOT NULL,
    fecha_cancelacion DATE NOT NULL,
    razon TEXT NOT NULL,
    usuario_cancela VARCHAR(50),
    FOREIGN KEY (oficio_id) REFERENCES oficios(id_oficio)
);

-- ==================== NUEVAS TABLAS ====================

-- Tabla de usuarios (mejorada con más roles)
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INT PRIMARY KEY AUTO_INCREMENT,
    nombre_usuario VARCHAR(50) UNIQUE NOT NULL,
    contrasena VARCHAR(255) NOT NULL,
    rol ENUM('administrador', 'capturista', 'consulta') DEFAULT 'capturista',
    email VARCHAR(100),
    intentos_fallidos INT DEFAULT 0,
    bloqueado BOOLEAN DEFAULT FALSE,
    ultimo_acceso DATETIME,
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de bitácora de auditoría
CREATE TABLE IF NOT EXISTS auditoria (
    id_auditoria INT PRIMARY KEY AUTO_INCREMENT,
    usuario VARCHAR(50) NOT NULL,
    accion VARCHAR(50) NOT NULL,
    tabla_afectada VARCHAR(50),
    registro_id INT,
    datos_anteriores TEXT,
    datos_nuevos TEXT,
    ip_address VARCHAR(45),
    fecha_hora DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de intentos de recuperación de contraseña
CREATE TABLE IF NOT EXISTS recuperacion (
    id_recuperacion INT PRIMARY KEY AUTO_INCREMENT,
    usuario_id INT,
    token VARCHAR(100) UNIQUE,
    expiracion DATETIME,
    usado BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id_usuario)
);

-- ==================== DATOS DE EJEMPLO ====================

-- Insertar usuarios con diferentes roles
-- Contraseñas: admin123 (para todos)
INSERT INTO usuarios (nombre_usuario, contrasena, rol, email) VALUES
('admin', '8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918', 'administrador', 'admin@sistema.com'),
('juan', '8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918', 'capturista', 'juan@sistema.com'),
('maria', '8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918', 'consulta', 'maria@sistema.com');

-- Insertar funcionarios
INSERT INTO funcionarios (nombre_completo, cargo, area) VALUES
('Juan Pérez Gómez', 'Director', 'Dirección General'),
('María López Sánchez', 'Coordinadora', 'Coordinación Administrativa'),
('Carlos Rodríguez Méndez', 'Analista', 'Unidad de Trámites');

-- Insertar oficios de ejemplo
INSERT INTO oficios (numero_oficio, fecha_emision, asunto, dependencia_origen, estado, funcionario_id) VALUES
('OF-2025-001', '2025-01-15', 'Solicitud de presupuesto anual', 'Finanzas', 'A', 1),
('OF-2025-002', '2025-01-20', 'Informe de actividades', 'Dirección', 'A', 2),
('OF-2025-003', '2025-02-01', 'Solicitud de personal', 'Recursos Humanos', 'C', 3);