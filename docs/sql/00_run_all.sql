-- ============================================================
-- RiskNova — Запуск всех скриптов
-- Выполнить в SSMS или DBeaver одним блоком
-- Подключение: localhost:1433 / sa / RiskNova_Pass123!
-- ============================================================

-- Создать БД если не существует
IF NOT EXISTS (SELECT 1 FROM sys.databases WHERE name = 'risknova')
BEGIN
    CREATE DATABASE risknova
    COLLATE Cyrillic_General_CI_AS;
    PRINT 'База данных risknova создана.';
END
ELSE
    PRINT 'База данных risknova уже существует.';
GO

:r 01_create_tables.sql
:r 02_seed_data.sql
