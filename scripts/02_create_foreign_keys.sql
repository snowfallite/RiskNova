-- =============================================
-- Создание связей между таблицами (Foreign Keys)
-- Московская биржа (MOEX)
-- =============================================

-- Связи для FinancialInstruments
ALTER TABLE FinancialInstruments
ADD CONSTRAINT FK_FinancialInstruments_Issuer 
    FOREIGN KEY (issuer_id) REFERENCES Issuers(id);

ALTER TABLE FinancialInstruments
ADD CONSTRAINT FK_FinancialInstruments_Type 
    FOREIGN KEY (type_id) REFERENCES FinancialInstrumentType(id);

-- Связи для Equities (Акции)
ALTER TABLE Equities
ADD CONSTRAINT FK_Equities_Instrument 
    FOREIGN KEY (instrument_id) REFERENCES FinancialInstruments(id);

-- Связи для Bonds (Облигации)
ALTER TABLE Bonds
ADD CONSTRAINT FK_Bonds_Instrument 
    FOREIGN KEY (instrument_id) REFERENCES FinancialInstruments(id);

ALTER TABLE Bonds
ADD CONSTRAINT FK_Bonds_BondType 
    FOREIGN KEY (bond_type_id) REFERENCES BondSecurityTypes(id);

ALTER TABLE Bonds
ADD CONSTRAINT FK_Bonds_CouponType 
    FOREIGN KEY (coupon_type_id) REFERENCES CouponTypes(id);

-- Связи для Coupons (Купоны)
ALTER TABLE Coupons
ADD CONSTRAINT FK_Coupons_Bond 
    FOREIGN KEY (bond_id) REFERENCES Bonds(instrument_id);

-- Связи для Dividends (Дивиденды)
ALTER TABLE Dividends
ADD CONSTRAINT FK_Dividends_Equity 
    FOREIGN KEY (equity_id) REFERENCES Equities(instrument_id);

-- Связи для Portfolio (Портфели)
ALTER TABLE Portfolio
ADD CONSTRAINT FK_Portfolio_Client 
    FOREIGN KEY (client_id) REFERENCES Clients(id);

ALTER TABLE Portfolio
ADD CONSTRAINT FK_Portfolio_RiskProfile 
    FOREIGN KEY (risk_profile_id) REFERENCES RiskProfiles(id);

-- Связи для PortfolioPositions (Позиции в портфеле)
ALTER TABLE PortfolioPositions
ADD CONSTRAINT FK_PortfolioPositions_Portfolio 
    FOREIGN KEY (portfolio_id) REFERENCES Portfolio(id);

ALTER TABLE PortfolioPositions
ADD CONSTRAINT FK_PortfolioPositions_Instrument 
    FOREIGN KEY (instrument_id) REFERENCES FinancialInstruments(id);

-- Связи для FinancialReports (Финансовые отчеты)
ALTER TABLE FinancialReports
ADD CONSTRAINT FK_FinancialReports_Issuer 
    FOREIGN KEY (issuer_id) REFERENCES Issuers(id);

ALTER TABLE FinancialReports
ADD CONSTRAINT FK_FinancialReports_ReportType 
    FOREIGN KEY (report_type_id) REFERENCES ReportTypes(id);

ALTER TABLE FinancialReports
ADD CONSTRAINT FK_FinancialReports_Employee 
    FOREIGN KEY (responsible_employee_id) REFERENCES Employees(id);

-- Связи для PortfolioReports (Отчеты по портфелю)
ALTER TABLE PortfolioReports
ADD CONSTRAINT FK_PortfolioReports_Portfolio 
    FOREIGN KEY (portfolio_id) REFERENCES Portfolio(id);

-- Связи для FinancialMetrics (Финансовые метрики)
ALTER TABLE FinancialMetrics
ADD CONSTRAINT FK_FinancialMetrics_Issuer 
    FOREIGN KEY (issuer_id) REFERENCES Issuers(id);

-- Связи для AgentMessages (Сообщения агентов)
ALTER TABLE AgentMessages
ADD CONSTRAINT FK_AgentMessages_Agent 
    FOREIGN KEY (agent_id) REFERENCES Agent(id);
