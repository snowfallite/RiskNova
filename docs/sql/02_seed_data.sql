USE risknova;
GO

INSERT INTO employees (login, password_hash, full_name, email, role, is_active)
VALUES ('admin', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iK8K',
        N'Администратор', 'admin@risknova.local', 'admin', 1);
GO

INSERT INTO employees (login, password_hash, full_name, email, role, is_active)
VALUES ('analyst', '$2b$12$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uRFvMRi7i',
        N'Иван Петрович Аналитик', 'analyst@risknova.local', 'analyst', 1);
GO

INSERT INTO employees (login, password_hash, full_name, email, role, is_active)
VALUES ('analyst2', '$2b$12$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uRFvMRi7i',
        N'Мария Сергеевна Иванова', 'ivanova@risknova.local', 'analyst', 1);
GO

INSERT INTO clients (full_name, email, phone, notes, is_active)
VALUES (N'Смирнов Алексей Владимирович', 'smirnov@example.com', '+7 (916) 123-45-67',
        N'VIP-клиент. Предпочитает консервативные стратегии.', 1);
GO

INSERT INTO clients (full_name, email, phone, notes, is_active)
VALUES (N'Козлова Елена Игоревна', 'kozlova@example.com', '+7 (903) 234-56-78',
        N'Интересует технологический сектор и дивидендные бумаги.', 1);
GO

INSERT INTO clients (full_name, email, phone, notes, is_active)
VALUES (N'Петров Дмитрий Николаевич', 'petrov@example.com', '+7 (926) 345-67-89',
        N'Агрессивная стратегия. Готов к высокому риску.', 1);
GO

INSERT INTO clients (full_name, email, phone, notes, is_active)
VALUES (N'Новикова Анна Сергеевна', 'novikova@example.com', '+7 (965) 456-78-90',
        N'Умеренный риск-профиль. Горизонт — 3 года.', 1);
GO

INSERT INTO clients (full_name, email, phone, notes, is_active)
VALUES (N'Морозов Сергей Александрович', 'morozov@example.com', '+7 (977) 567-89-01',
        NULL, 1);
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Сбербанк России', N'Финансы', N'Россия',
        N'Крупнейший банк России и Восточной Европы, предоставляющий широкий спектр финансовых услуг.');
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Газпром', N'Нефть и газ', N'Россия',
        N'Мировой лидер по запасам и добыче природного газа.');
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Лукойл', N'Нефть и газ', N'Россия',
        N'Одна из крупнейших международных вертикально интегрированных нефтегазовых компаний.');
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Яндекс', N'Технологии', N'Россия',
        N'Крупнейшая IT-компания России, развивающая поисковые и экосистемные сервисы.');
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Норильский никель', N'Металлы и добыча', N'Россия',
        N'Мировой лидер по производству палладия и никеля.');
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Роснефть', N'Нефть и газ', N'Россия',
        N'Крупнейшая нефтяная компания России, вертикально интегрированный холдинг.');
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Магнит', N'Потребительский', N'Россия',
        N'Одна из крупнейших розничных торговых сетей России.');
GO

INSERT INTO issuers (name, sector, country, description)
VALUES (N'Т-Банк', N'Финансы', N'Россия',
        N'Ведущий розничный банк, работающий преимущественно в онлайн-формате.');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('e6123145-9665-43e0-8413-cd61b8aa9b13', 'BBG004730N88', 'RU0009029540',
        'SBER', N'Сбербанк', 'INSTRUMENT_TYPE_SHARE', 'RUB', 10, N'Финансы');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('20ae4d6a-0dfa-4b45-b1b6-f8cf48f3b2a1', 'BBG0047315D0', 'RU0009029557',
        'SBERP', N'Сбербанк преф', 'INSTRUMENT_TYPE_SHARE', 'RUB', 10, N'Финансы');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('962e2a95-02a9-4171-abd7-aa198dbe643a', 'BBG004730RP0', 'RU0007661625',
        'GAZP', N'Газпром', 'INSTRUMENT_TYPE_SHARE', 'RUB', 10, N'Нефть и газ');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('a92887d6-21f5-4a62-a364-a28daefa84c1', 'BBG004731032', 'RU0009024216',
        'LKOH', N'Лукойл', 'INSTRUMENT_TYPE_SHARE', 'RUB', 1, N'Нефть и газ');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('10e17a87-3bce-4a1f-9dfc-720396f98a6c', 'BBG006L8G4H1', 'RU0009108602',
        'YNDX', N'Яндекс', 'INSTRUMENT_TYPE_SHARE', 'RUB', 1, N'Технологии');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('7a7a8c65-4f3b-4b23-9c2a-1a3456789012', 'BBG004731489', 'RU0007288411',
        'GMKN', N'Норильский никель', 'INSTRUMENT_TYPE_SHARE', 'RUB', 1, N'Металлы и добыча');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('b1b2c3d4-e5f6-7890-abcd-ef1234567890', 'BBG004731354', 'RU000A0J2Q06',
        'ROSN', N'Роснефть', 'INSTRUMENT_TYPE_SHARE', 'RUB', 10, N'Нефть и газ');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('c2d3e4f5-0123-4567-89ab-cdef01234567', 'BBG004RVFCY3', 'RU000A0JKQU8',
        'MGNT', N'Магнит', 'INSTRUMENT_TYPE_SHARE', 'RUB', 10, N'Потребительский');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('d3e4f5a6-1234-5678-90ab-def012345678', 'BBG00QPYJ5H0', 'RU000A107T94',
        'TCSG', N'Т-Банк', 'INSTRUMENT_TYPE_SHARE', 'RUB', 1, N'Финансы');
GO

INSERT INTO financial_instruments (uid, figi, isin, ticker, name, instrument_type, currency, lot_size, sector)
VALUES ('e4f5a6b7-2345-6789-01ab-ef0123456789', 'BBG004S68598', 'RU0009046510',
        'NLMK', N'НЛМК', 'INSTRUMENT_TYPE_SHARE', 'RUB', 10, N'Металлы и добыча');
GO

INSERT INTO portfolios (client_id, name, risk_profile, currency, description)
SELECT id, N'Консервативный портфель', 'conservative', 'RUB',
       N'Стратегия сохранения капитала. Упор на голубые фишки и дивидендные бумаги.'
FROM clients WHERE email = 'smirnov@example.com';
GO

INSERT INTO portfolios (client_id, name, risk_profile, currency, description)
SELECT id, N'Технологический рост', 'moderate', 'RUB',
       N'Фокус на IT-секторе и инновационных компаниях.'
FROM clients WHERE email = 'kozlova@example.com';
GO

INSERT INTO portfolios (client_id, name, risk_profile, currency, description)
SELECT id, N'Дивидендный доход', 'conservative', 'RUB',
       N'Дивидендные акции нефтегазового и финансового сектора.'
FROM clients WHERE email = 'kozlova@example.com';
GO

INSERT INTO portfolios (client_id, name, risk_profile, currency, description)
SELECT id, N'Агрессивный рост', 'aggressive', 'RUB',
       N'Высокий риск, ставка на рост малой и средней капитализации.'
FROM clients WHERE email = 'petrov@example.com';
GO

INSERT INTO portfolios (client_id, name, risk_profile, currency, description)
SELECT id, N'Сбалансированный', 'moderate', 'RUB',
       N'Равномерное распределение по секторам экономики.'
FROM clients WHERE email = 'novikova@example.com';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'e6123145-9665-43e0-8413-cd61b8aa9b13', 100, 285.40
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'smirnov@example.com' AND p.name = N'Консервативный портфель';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, '962e2a95-02a9-4171-abd7-aa198dbe643a', 50, 162.50
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'smirnov@example.com' AND p.name = N'Консервативный портфель';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'a92887d6-21f5-4a62-a364-a28daefa84c1', 10, 6820.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'smirnov@example.com' AND p.name = N'Консервативный портфель';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, '10e17a87-3bce-4a1f-9dfc-720396f98a6c', 30, 3750.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'kozlova@example.com' AND p.name = N'Технологический рост';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'd3e4f5a6-1234-5678-90ab-def012345678', 50, 2410.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'kozlova@example.com' AND p.name = N'Технологический рост';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'a92887d6-21f5-4a62-a364-a28daefa84c1', 5, 7100.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'kozlova@example.com' AND p.name = N'Дивидендный доход';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'e6123145-9665-43e0-8413-cd61b8aa9b13', 200, 270.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'kozlova@example.com' AND p.name = N'Дивидендный доход';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'b1b2c3d4-e5f6-7890-abcd-ef1234567890', 20, 495.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'kozlova@example.com' AND p.name = N'Дивидендный доход';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, '7a7a8c65-4f3b-4b23-9c2a-1a3456789012', 3, 14200.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'petrov@example.com' AND p.name = N'Агрессивный рост';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, '10e17a87-3bce-4a1f-9dfc-720396f98a6c', 20, 4100.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'petrov@example.com' AND p.name = N'Агрессивный рост';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'e4f5a6b7-2345-6789-01ab-ef0123456789', 100, 142.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'petrov@example.com' AND p.name = N'Агрессивный рост';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'e6123145-9665-43e0-8413-cd61b8aa9b13', 80, 292.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'novikova@example.com' AND p.name = N'Сбалансированный';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, '962e2a95-02a9-4171-abd7-aa198dbe643a', 100, 158.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'novikova@example.com' AND p.name = N'Сбалансированный';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, '10e17a87-3bce-4a1f-9dfc-720396f98a6c', 10, 3900.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'novikova@example.com' AND p.name = N'Сбалансированный';
GO

INSERT INTO portfolio_positions (portfolio_id, instrument_uid, quantity, avg_cost)
SELECT p.id, 'c2d3e4f5-0123-4567-89ab-cdef01234567', 5, 6400.00
FROM portfolios p JOIN clients c ON c.id = p.client_id
WHERE c.email = 'novikova@example.com' AND p.name = N'Сбалансированный';
GO

INSERT INTO system_settings (setting_key, setting_value, description)
VALUES ('cache_ttl_fundamentals', '300', 'TTL кэша фундаментальных данных (сек)');
GO

INSERT INTO system_settings (setting_key, setting_value, description)
VALUES ('cache_ttl_price', '300', 'TTL кэша цен (сек)');
GO

INSERT INTO system_settings (setting_key, setting_value, description)
VALUES ('cache_ttl_search', '1800', 'TTL кэша поиска инструментов (сек)');
GO

INSERT INTO system_settings (setting_key, setting_value, description)
VALUES ('cache_ttl_analytics', '600', 'TTL кэша аналитики портфеля (сек)');
GO

INSERT INTO system_settings (setting_key, setting_value, description)
VALUES ('max_positions_per_portfolio', '100', 'Максимальное число позиций в портфеле');
GO

INSERT INTO system_settings (setting_key, setting_value, description)
VALUES ('broker_api_url', 'https://invest-public-api.tinkoff.ru/rest', 'URL API брокера');
GO

INSERT INTO ai_configurations (provider, model, system_prompt, temperature, max_tokens, is_active)
VALUES ('openai', 'gpt-4o-mini',
        N'Ты — профессиональный финансовый аналитик российского фондового рынка. Отвечай структурированно, используй инструменты для получения актуальных данных.',
        0.7, 2000, 1);
GO
