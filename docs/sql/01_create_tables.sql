USE risknova;
GO

CREATE TABLE employees (
    id            INT           IDENTITY(1,1) PRIMARY KEY,
    login         VARCHAR(100)  NOT NULL,
    password_hash VARCHAR(255)  NOT NULL,
    full_name     NVARCHAR(255) NOT NULL,
    email         VARCHAR(255)  NULL,
    role          VARCHAR(50)   NOT NULL DEFAULT 'analyst',
    is_active     BIT           NOT NULL DEFAULT 1,
    created_date  DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    last_login    DATETIME      NULL,
    CONSTRAINT uq_employees_login UNIQUE (login),
    CONSTRAINT chk_employees_role CHECK (role IN ('admin', 'analyst'))
);
GO

CREATE TABLE clients (
    id           INT           IDENTITY(1,1) PRIMARY KEY,
    full_name    NVARCHAR(255) NOT NULL,
    email        VARCHAR(255)  NULL,
    phone        VARCHAR(50)   NULL,
    notes        NVARCHAR(MAX) NULL,
    created_date DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    is_active    BIT           NOT NULL DEFAULT 1
);
GO

CREATE TABLE issuers (
    id           INT           IDENTITY(1,1) PRIMARY KEY,
    name         NVARCHAR(255) NOT NULL,
    sector       NVARCHAR(100) NULL,
    country      NVARCHAR(100) NULL,
    description  NVARCHAR(MAX) NULL,
    created_date DATETIME      NOT NULL DEFAULT GETUTCDATE()
);
GO

CREATE TABLE financial_instruments (
    id              INT           IDENTITY(1,1) PRIMARY KEY,
    uid             VARCHAR(100)  NOT NULL,
    figi            VARCHAR(50)   NULL,
    isin            VARCHAR(20)   NULL,
    ticker          VARCHAR(30)   NULL,
    name            NVARCHAR(255) NULL,
    instrument_type VARCHAR(50)   NULL,
    currency        VARCHAR(10)   NULL,
    lot_size        INT           NULL,
    sector          VARCHAR(100)  NULL,
    issuer_id       INT           NULL,
    created_date    DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    updated_date    DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    CONSTRAINT uq_financial_instruments_uid UNIQUE (uid)
);
GO

CREATE INDEX idx_financial_instruments_ticker ON financial_instruments(ticker);
CREATE INDEX idx_financial_instruments_isin   ON financial_instruments(isin);
GO

CREATE TABLE portfolios (
    id           INT           IDENTITY(1,1) PRIMARY KEY,
    client_id    INT           NOT NULL,
    name         NVARCHAR(255) NOT NULL,
    risk_profile VARCHAR(50)   NOT NULL DEFAULT 'moderate',
    currency     VARCHAR(10)   NOT NULL DEFAULT 'RUB',
    description  NVARCHAR(MAX) NULL,
    created_date DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    updated_date DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    CONSTRAINT fk_portfolios_client FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
    CONSTRAINT chk_portfolios_risk  CHECK (risk_profile IN ('conservative', 'moderate', 'aggressive'))
);
GO

CREATE INDEX idx_portfolios_client_id ON portfolios(client_id);
GO

CREATE TABLE portfolio_positions (
    id             INT          IDENTITY(1,1) PRIMARY KEY,
    portfolio_id   INT          NOT NULL,
    instrument_uid VARCHAR(100) NOT NULL,
    quantity       INT          NOT NULL,
    avg_cost       FLOAT        NOT NULL,
    last_updated   DATETIME     NOT NULL DEFAULT GETUTCDATE(),
    CONSTRAINT fk_positions_portfolio FOREIGN KEY (portfolio_id) REFERENCES portfolios(id) ON DELETE CASCADE,
    CONSTRAINT chk_positions_quantity CHECK (quantity > 0),
    CONSTRAINT chk_positions_avg_cost CHECK (avg_cost > 0)
);
GO

CREATE INDEX idx_positions_portfolio_id   ON portfolio_positions(portfolio_id);
CREATE INDEX idx_positions_instrument_uid ON portfolio_positions(instrument_uid);
GO

CREATE TABLE client_reports (
    id           INT           IDENTITY(1,1) PRIMARY KEY,
    client_id    INT           NOT NULL,
    generated_by INT           NULL,
    format       VARCHAR(10)   NOT NULL,
    title        NVARCHAR(255) NOT NULL,
    filename     VARCHAR(255)  NOT NULL,
    file_path    VARCHAR(500)  NOT NULL,
    created_date DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    CONSTRAINT fk_reports_client   FOREIGN KEY (client_id)    REFERENCES clients(id)    ON DELETE CASCADE,
    CONSTRAINT fk_reports_employee FOREIGN KEY (generated_by) REFERENCES employees(id)  ON DELETE SET NULL,
    CONSTRAINT chk_reports_format  CHECK (format IN ('pdf', 'excel'))
);
GO

CREATE INDEX idx_client_reports_client_id ON client_reports(client_id);
GO

CREATE TABLE ai_chat_sessions (
    id           INT           IDENTITY(1,1) PRIMARY KEY,
    employee_id  INT           NOT NULL,
    title        NVARCHAR(500) NULL,
    context_type VARCHAR(50)   NULL,
    context_id   INT           NULL,
    created_date DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    updated_date DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    CONSTRAINT fk_ai_sessions_employee FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);
GO

CREATE INDEX idx_ai_sessions_employee_id ON ai_chat_sessions(employee_id);
GO

CREATE TABLE ai_chat_messages (
    id           INT           IDENTITY(1,1) PRIMARY KEY,
    session_id   INT           NOT NULL,
    role         VARCHAR(20)   NOT NULL,
    content      NVARCHAR(MAX) NOT NULL,
    tokens_used  INT           NULL,
    created_date DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    CONSTRAINT fk_ai_messages_session FOREIGN KEY (session_id) REFERENCES ai_chat_sessions(id) ON DELETE CASCADE,
    CONSTRAINT chk_ai_messages_role   CHECK (role IN ('user', 'assistant', 'system', 'tool'))
);
GO

CREATE INDEX idx_ai_messages_session_id ON ai_chat_messages(session_id);
GO

CREATE TABLE ai_configurations (
    id                INT           IDENTITY(1,1) PRIMARY KEY,
    provider          VARCHAR(50)   NOT NULL,
    model             VARCHAR(100)  NOT NULL,
    api_key_encrypted NVARCHAR(MAX) NULL,
    api_base_url      VARCHAR(500)  NULL,
    system_prompt     NVARCHAR(MAX) NOT NULL DEFAULT '',
    temperature       FLOAT         NOT NULL DEFAULT 0.7,
    max_tokens        INT           NOT NULL DEFAULT 2000,
    is_active         BIT           NOT NULL DEFAULT 1,
    created_date      DATETIME      NOT NULL DEFAULT GETUTCDATE(),
    updated_date      DATETIME      NOT NULL DEFAULT GETUTCDATE()
);
GO

CREATE TABLE system_settings (
    id                     INT          IDENTITY(1,1) PRIMARY KEY,
    setting_key            VARCHAR(100) NOT NULL,
    setting_value          TEXT         NOT NULL,
    description            VARCHAR(500) NULL,
    updated_date           DATETIME     NOT NULL DEFAULT GETUTCDATE(),
    updated_by_employee_id INT          NULL,
    CONSTRAINT uq_system_settings_key UNIQUE (setting_key)
);
GO

CREATE TABLE api_request_logs (
    id               INT          IDENTITY(1,1) PRIMARY KEY,
    api_name         VARCHAR(50)  NOT NULL,
    endpoint         VARCHAR(500) NULL,
    request_params   TEXT         NULL,
    response_status  INT          NULL,
    response_time_ms INT          NULL,
    cache_hit        BIT          NOT NULL DEFAULT 0,
    created_date     DATETIME     NOT NULL DEFAULT GETUTCDATE(),
    employee_id      INT          NULL
);
GO

CREATE INDEX idx_api_logs_api_name     ON api_request_logs(api_name);
CREATE INDEX idx_api_logs_created_date ON api_request_logs(created_date);
GO
