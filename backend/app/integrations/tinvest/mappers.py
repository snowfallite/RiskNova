from decimal import Decimal

from t_tech.invest.utils import quotation_to_decimal


def map_quotation(q) -> Decimal:
    return quotation_to_decimal(q)


def map_money_value(mv) -> dict:
    return {
        "amount": float(quotation_to_decimal(mv)),
        "currency": mv.currency,
    }
