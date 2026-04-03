import os
from datetime import datetime, timezone, timedelta
from t_tech.invest import Client, InstrumentIdType
from t_tech.invest.utils import quotation_to_decimal

TOKEN = "t.c4YCr1QAPVfeMu2WNlBwx3EBIAM0725OuhiSR1HhxnPwQg8SuqEvII2Ambrp0w92Ne3zoTH4blC5q41lOgJSYw"
def get_bond_data(figi: str):
    with Client(TOKEN) as client:
        # 1. Основные параметры облигации
        bond_resp = client.instruments.bond_by(
            id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_FIGI, id=figi
        )
        print("--- ПОЛНЫЙ ОБЪЕКТ ОБЛИГАЦИИ (BondBy) ---")
        print(bond_resp)
        bond = bond_resp.instrument

        now = datetime.now(timezone.utc)

        # 2. НКД (Возвращает список accrued_interests)
        aci_resp = client.instruments.get_accrued_interests(
            instrument_id=bond.uid, from_=now, to=now
        )
        print("--- ПОЛНЫЙ ОБЪЕКТ НКД (GetAccruedInterests) ---")
        print(aci_resp)

        # 3. График купонов (Возвращает список events)
        coupons_resp = client.instruments.get_bond_coupons(
            instrument_id=bond.uid, from_=now, to=bond.maturity_date
        )
        print("--- ПОЛНЫЙ ОБЪЕКТ КУПОНОВ (GetBondCoupons) ---")
        print(coupons_resp)

        # 4. Последняя цена (Возвращает список last_prices)
        price_resp = client.market_data.get_last_prices(instrument_id=[bond.uid])
        print("--- ПОЛНЫЙ ОБЪЕКТ ЦЕНЫ (GetLastPrices) ---")
        print(price_resp)

        # ПРИМЕР БЕЗОПАСНОГО ИЗВЛЕЧЕНИЯ ДАННЫХ:
        current_aci = 0
        if aci_resp.accrued_interests:
            # Индекс  обязателен, так как это список
            current_aci = quotation_to_decimal(aci_resp.accrued_interests[0].value)

        print("\nИТОГОВЫЕ ДАННЫЕ:")
        print(f"Название: {bond.name}")
        print(f"НКД: {current_aci}")
        print(f"Амортизация: {'Да' if bond.amortization_flag else 'Нет'}")
        print(f"Частота купонов в год: {bond.coupon_quantity_per_year}")

        share = client.instruments.share_by(
        id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_FIGI,
        id="BBG004730N88"  # например, Сбербанк
        ).instrument

        # Дивиденды за последние 5 лет
        now = datetime.now(timezone.utc)
        divs = client.instruments.get_dividends(
            instrument_id=share.uid,
            from_=now - timedelta(days=365 * 5),
            to=now
        )

        for d in divs.dividends:
            print(f"Дата фиксации реестра: {d.record_date}")
            print(f"Дата объявления: {d.declared_date}")
            print(f"Дата выплаты: {d.payment_date}")
            print(f"Дивиденд на акцию: {quotation_to_decimal(d.dividend_net)}")
            print(f"Доходность (%): {quotation_to_decimal(d.yield_value)}")
            print(f"Последний день покупки: {d.last_buy_date}")
            print(f"Валюта: {d.dividend_type}")
            print()

if __name__ == "__main__":
    get_bond_data(figi="TCS00A10C5L7")

''' Результат работы данного кода 
--- ПОЛНЫЙ ОБЪЕКТ ОБЛИГАЦИИ (BondBy) ---
BondResponse(instrument=Bond(figi='TCS00A10C5L7', ticker='RU000A10C5L7', class_code='TQCB', isin='RU000A10C5L7', lot=1, currency='rub', klong=Quotation(units=0, nano=0), kshort=Quotation(units=0, nano=0), dlong=Quotation(units=0, nano=500000000), dshort=Quotation(units=0, nano=0), dlong_min=Quotation(units=0, nano=500000000), dshort_min=Quotation(units=0, nano=0), short_enabled_flag=False, name='Селигдар 001Р-04', exchange='moex_weekend_plus_bonds', coupon_quantity_per_year=12, maturity_date=datetime.datetime(2028, 1, 8, 0, 0, tzinfo=datetime.timezone.utc), nominal=MoneyValue(currency='rub', units=1000, nano=0), initial_nominal=MoneyValue(currency='rub', units=1000, nano=0), state_reg_date=datetime.datetime(2025, 7, 16, 0, 0, tzinfo=datetime.timezone.utc), placement_date=datetime.datetime(2025, 7, 22, 0, 0, tzinfo=datetime.timezone.utc), placement_price=MoneyValue(currency='rub', units=1000, nano=0), aci_value=MoneyValue(currency='rub', units=6, nano=250000000), country_of_risk='RU', country_of_risk_name='Российская Федерация', sector='materials', issue_kind='non_documentary', issue_size=12500000, issue_size_plan=12500000, trading_status=<SecurityTradingStatus.SECURITY_TRADING_STATUS_NORMAL_TRADING: 5>, otc_flag=False, buy_available_flag=True, sell_available_flag=True, floating_coupon_flag=False, perpetual_flag=False, amortization_flag=False, min_price_increment=Quotation(units=0, nano=10000000), api_trade_available_flag=True, uid='1dcf87a3-0709-4a1b-a610-bd1e44ae0188', real_exchange=<RealExchange.REAL_EXCHANGE_MOEX: 1>, position_uid='1413787e-2602-48eb-adb3-0bf66a2833a7', asset_uid='dbcf6b8a-7342-4644-b5b1-15d2bcddf4b0', for_iis_flag=True, for_qual_investor_flag=False, weekend_flag=False, blocked_tca_flag=False, subordinated_flag=False, liquidity_flag=True, first_1min_candle_date=datetime.datetime(2025, 7, 22, 11, 45, tzinfo=datetime.timezone.utc), first_1day_candle_date=datetime.datetime(2025, 7, 22, 0, 0, tzinfo=datetime.timezone.utc), risk_level=<RiskLevel.RISK_LEVEL_LOW: 1>, brand=BrandData(logo_name='seligdar.png', logo_base_color='#f5f5f6', text_color='#000000'), bond_type=<BondType.BOND_TYPE_UNSPECIFIED: 0>, call_date=datetime.datetime(1970, 1, 1, 0, 0, tzinfo=datetime.timezone.utc), dlong_client=Quotation(units=0, nano=500000000), dshort_client=Quotation(units=0, nano=0), required_tests=[]))
--- ПОЛНЫЙ ОБЪЕКТ НКД (GetAccruedInterests) ---
GetAccruedInterestsResponse(accrued_interests=[AccruedInterest(date=datetime.datetime(2026, 3, 30, 0, 0, tzinfo=datetime.timezone.utc), value=Quotation(units=6, nano=250000000), value_percent=Quotation(units=0, nano=625000000), nominal=Quotation(units=1000, nano=0))])
--- ПОЛНЫЙ ОБЪЕКТ КУПОНОВ (GetBondCoupons) ---
GetBondCouponsResponse(events=[Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 4, 18, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=9, fix_date=datetime.datetime(2026, 4, 17, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 3, 19, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 4, 18, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 5, 18, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=10, fix_date=datetime.datetime(2026, 5, 15, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 4, 18, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 5, 18, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 6, 17, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=11, fix_date=datetime.datetime(2026, 6, 16, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 5, 18, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 6, 17, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 7, 17, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=12, fix_date=datetime.datetime(2026, 7, 16, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 6, 17, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 7, 17, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 8, 16, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=13, fix_date=datetime.datetime(2026, 8, 14, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 7, 17, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 8, 16, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 9, 15, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=14, fix_date=datetime.datetime(2026, 9, 14, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 8, 16, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 9, 15, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 10, 15, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=15, fix_date=datetime.datetime(2026, 10, 14, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 9, 15, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 10, 15, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 11, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=16, fix_date=datetime.datetime(2026, 11, 13, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 10, 15, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 11, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2026, 12, 14, 0, 
0, tzinfo=datetime.timezone.utc), coupon_number=17, fix_date=datetime.datetime(2026, 12, 11, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 11, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2026, 12, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 1, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=18, fix_date=datetime.datetime(2027, 
1, 12, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2026, 12, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 1, 13, 0, 0, 
tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 2, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=19, fix_date=datetime.datetime(2027, 2, 11, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 1, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 2, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 3, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=20, fix_date=datetime.datetime(2027, 3, 12, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 2, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 3, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 4, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=21, 
fix_date=datetime.datetime(2027, 4, 12, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 3, 14, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 4, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 5, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=22, fix_date=datetime.datetime(2027, 5, 12, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 4, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 5, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 6, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=23, fix_date=datetime.datetime(2027, 6, 10, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 5, 13, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 6, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 7, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=24, fix_date=datetime.datetime(2027, 7, 9, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', 
units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 6, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 7, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 8, 11, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=25, fix_date=datetime.datetime(2027, 8, 10, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 7, 12, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 8, 11, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 9, 10, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=26, fix_date=datetime.datetime(2027, 9, 9, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 8, 11, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 9, 10, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 
10, 10, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=27, fix_date=datetime.datetime(2027, 10, 8, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 9, 10, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 10, 10, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 11, 9, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=28, fix_date=datetime.datetime(2027, 11, 8, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 10, 10, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 11, 
9, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30), Coupon(figi='TCS00A10C5L7', coupon_date=datetime.datetime(2027, 12, 9, 0, 0, tzinfo=datetime.timezone.utc), coupon_number=29, fix_date=datetime.datetime(2027, 12, 8, 0, 0, tzinfo=datetime.timezone.utc), pay_one_bond=MoneyValue(currency='rub', units=15, nano=620000000), coupon_type=<CouponType.COUPON_TYPE_FIX: 5>, coupon_start_date=datetime.datetime(2027, 11, 9, 0, 0, tzinfo=datetime.timezone.utc), coupon_end_date=datetime.datetime(2027, 12, 9, 0, 0, tzinfo=datetime.timezone.utc), coupon_period=30)])
--- ПОЛНЫЙ ОБЪЕКТ ЦЕНЫ (GetLastPrices) ---
GetLastPricesResponse(last_prices=[LastPrice(figi='TCS00A10C5L7', price=Quotation(units=104, nano=370000000), time=datetime.datetime(2026, 3, 30, 16, 51, 19, 675603, tzinfo=datetime.timezone.utc), instrument_uid='1dcf87a3-0709-4a1b-a610-bd1e44ae0188', last_price_type=<LastPriceType.LAST_PRICE_EXCHANGE: 1>)])

ИТОГОВЫЕ ДАННЫЕ:
Название: Селигдар 001Р-04
НКД: 6.25000000
Амортизация: Нет
Частота купонов в год: 12
Дата фиксации реестра: 2025-07-18 00:00:00+00:00
Дата объявления: 2025-07-16 00:00:00+00:00
Дата выплаты: 2025-08-01 00:00:00+00:00
Дивиденд на акцию: 34.84000000
Доходность (%): 10.83000000
Последний день покупки: 2025-07-17 00:00:00+00:00
Валюта:

Дата фиксации реестра: 2024-07-11 00:00:00+00:00
Дата объявления: 2024-07-01 00:00:00+00:00
Дата выплаты: 2024-07-21 00:00:00+00:00
Дивиденд на акцию: 33.30000000
Доходность (%): 10.44000000
Последний день покупки: 2024-07-10 00:00:00+00:00
Валюта:

Дата фиксации реестра: 2023-05-11 00:00:00+00:00
Дата объявления: 2023-04-21 00:00:00+00:00
Дата выплаты: 2023-06-16 00:00:00+00:00
Дивиденд на акцию: 25.00000000
Доходность (%): 10.46000000
Последний день покупки: 2023-05-10 00:00:00+00:00
Валюта:

Дата фиксации реестра: 2021-05-12 00:00:00+00:00
Дата объявления: 2021-03-19 00:00:00+00:00
Дата выплаты: 2021-05-26 00:00:00+00:00
Дивиденд на акцию: 18.70000000
Доходность (%): 5.84000000
Последний день покупки: 2021-05-11 00:00:00+00:00
Валюта: 

'''