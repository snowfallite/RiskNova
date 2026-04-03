
-- Справочник: Типы финансовых инструментов
CREATE TABLE FinancialInstrumentType (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(50) NOT NULL
);

-- Справочник: Профили рисков
CREATE TABLE RiskProfiles (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(50) NOT NULL
);

-- Справочник: Типы купонов
CREATE TABLE CouponTypes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(50) NOT NULL
);

-- Справочник: Типы облигаций
CREATE TABLE BondSecurityTypes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(50) NOT NULL
);

-- Справочник: Типы отчетов
CREATE TABLE ReportTypes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(50) NOT NULL
);

-- Клиенты
CREATE TABLE Clients (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(255) NOT NULL,
    contact_info NVARCHAR(255) NULL,
    create_date DATE NOT NULL DEFAULT GETDATE()
);

-- Сотрудники (включая портфельных менеджеров)
CREATE TABLE Employees (
    id INT IDENTITY(1,1) PRIMARY KEY,
    full_name NVARCHAR(255) NOT NULL,
    role NVARCHAR(100) NOT NULL,
    login NVARCHAR(50) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL
);

-- Провайдеры данных (например, MOEX API)
CREATE TABLE Providers (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(255) NOT NULL,
    hostname NVARCHAR(255) NULL,
    api_key NVARCHAR(MAX) NULL,
    port INT NULL
);

-- AI-агенты для анализа
CREATE TABLE Agent (
    id INT IDENTITY(1,1) PRIMARY KEY,
    model NVARCHAR(MAX) NOT NULL,
    system_prompt NVARCHAR(MAX) NOT NULL
);

-- Эмитенты (компании, государство РФ)
CREATE TABLE Issuers (
    id INT IDENTITY(1,1) PRIMARY KEY,
    full_name NVARCHAR(255) NOT NULL,
    short_name NVARCHAR(100) NOT NULL
);

-- Финансовые инструменты (общая таблица)
CREATE TABLE FinancialInstruments (
    id INT IDENTITY(1,1) PRIMARY KEY,
    issuer_id INT NOT NULL,
    type_id INT NOT NULL,
    figi NVARCHAR(30) NULL,
    isin NVARCHAR(12) NULL
);

-- Акции (расширение для акций)
CREATE TABLE Equities (
    instrument_id INT PRIMARY KEY,
    ticker NVARCHAR(30) NOT NULL,
    lot INT NOT NULL
);

-- Облигации (расширение для облигаций)
CREATE TABLE Bonds (
    instrument_id INT PRIMARY KEY,
    bond_type_id INT NOT NULL,
    name NVARCHAR(255) NOT NULL,
    face_value DECIMAL(19,4) NULL,
    maturity_date DATE NULL,
    has_amortization BIT NOT NULL DEFAULT 0,
    coupon_type_id INT NULL,
    duration_years DECIMAL(6,4) NULL
);

-- Купоны облигаций
CREATE TABLE Coupons (
    id INT IDENTITY(1,1) PRIMARY KEY,
    bond_id INT NOT NULL,
    payment_date DATE NOT NULL,
    amount DECIMAL(19,4) NULL,
    rate DECIMAL(9,6) NULL
);

-- Дивиденды по акциям
CREATE TABLE Dividends (
    id INT IDENTITY(1,1) PRIMARY KEY,
    equity_id INT NOT NULL,
    amount DECIMAL(19,4) NOT NULL,
    payment_date DATE NOT NULL
);

-- Портфели клиентов
CREATE TABLE Portfolio (
    id INT IDENTITY(1,1) PRIMARY KEY,
    client_id INT NOT NULL,
    risk_profile_id INT NOT NULL,
    name NVARCHAR(255) NOT NULL,
    create_date DATE NOT NULL DEFAULT GETDATE()
);

-- Позиции в портфеле
CREATE TABLE PortfolioPositions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    portfolio_id INT NOT NULL,
    instrument_id INT NOT NULL,
    quantity DECIMAL(18,6) NOT NULL,
    average_cost DECIMAL(18,6) NOT NULL,
    create_date DATE NOT NULL DEFAULT GETDATE()
);

-- Финансовые отчеты эмитентов
CREATE TABLE FinancialReports (
    id INT IDENTITY(1,1) PRIMARY KEY,
    issuer_id INT NOT NULL,
    report_type_id INT NOT NULL,
    responsible_employee_id INT NULL,
    revenue DECIMAL(19,2) NULL,
    net_income DECIMAL(19,2) NULL,
    total_debt DECIMAL(19,2) NULL,
    equity DECIMAL(19,2) NULL,
    operating_cash_flow DECIMAL(19,2) NULL,
    period_end_date DATE NULL
);

-- Отчеты по портфелю
CREATE TABLE PortfolioReports (
    id INT IDENTITY(1,1) PRIMARY KEY,
    portfolio_id INT NOT NULL,
    report_date DATE NOT NULL,
    income DECIMAL(19,4) NOT NULL,
    income_percent DECIMAL(9,6) NULL
);

-- Финансовые метрики эмитентов
CREATE TABLE FinancialMetrics (
    id INT IDENTITY(1,1) PRIMARY KEY,
    issuer_id INT NOT NULL,
    calculation_date DATE NOT NULL,
    roe DECIMAL(9,6) NULL,
    debt_to_equity DECIMAL(9,6) NULL
);

-- Сообщения AI-агентов
CREATE TABLE AgentMessages (
    id INT IDENTITY(1,1) PRIMARY KEY,
    agent_id INT NOT NULL,
    message_date DATE NOT NULL,
    content NVARCHAR(MAX) NOT NULL
);

-- Индексы для производительности
CREATE INDEX IX_Clients_Name ON Clients(name);
CREATE INDEX IX_Issuers_ShortName ON Issuers(short_name);
CREATE INDEX IX_FinancialInstruments_FIGI ON FinancialInstruments(figi);
CREATE INDEX IX_FinancialInstruments_ISIN ON FinancialInstruments(isin);
CREATE INDEX IX_Portfolio_Client ON Portfolio(client_id);
CREATE INDEX IX_PortfolioPositions_Portfolio ON PortfolioPositions(portfolio_id);
CREATE INDEX IX_PortfolioPositions_Instrument ON PortfolioPositions(instrument_id);
CREATE INDEX IX_Bonds_MaturityDate ON Bonds(maturity_date);
CREATE INDEX IX_Coupons_Bond ON Coupons(bond_id);
CREATE INDEX IX_Coupons_Date ON Coupons(payment_date);
CREATE INDEX IX_Dividends_Equity ON Dividends(equity_id);
CREATE INDEX IX_Dividends_Date ON Dividends(payment_date);
CREATE INDEX IX_FinancialReports_Issuer ON FinancialReports(issuer_id);
CREATE INDEX IX_FinancialMetrics_Issuer ON FinancialMetrics(issuer_id);


