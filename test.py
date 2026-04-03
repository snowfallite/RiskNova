
from t_tech.invest import Client, InstrumentIdType

TOKEN = token


CDN_BASE = "https://invest-brands.cdn-tinkoff.ru/"


def get_logo_url(client, figi: str, size: int = 160) -> str | None:
    # Сначала узнаём тип инструмента
    base = client.instruments.get_instrument_by(
        id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_FIGI,
        id=figi,
    ).instrument

    id_type = InstrumentIdType.INSTRUMENT_ID_TYPE_FIGI

    # Затем вызываем типизированный метод, где есть brand
    method_map = {
        "share": client.instruments.share_by,
        "bond": client.instruments.bond_by,
        "etf": client.instruments.etf_by,
        "future": client.instruments.future_by,
        "currency": client.instruments.currency_by,
    }

    method = method_map.get(base.instrument_type)
    if not method:
        return None

    resp = method(id_type=id_type, id=figi)
    brand = resp.instrument.brand

    if brand and brand.logo_name:
        name = brand.logo_name.rsplit(".", 1)[0]
        return f"{CDN_BASE}{name}x{size}.png"
    return None


with Client(TOKEN) as client:
    # Работает для чего угодно — не нужно знать тип заранее
    for figi in ["TCS10A10BP46", "TCS00A10DS74", "BBG333333333"]:
        url = get_logo_url(client, figi, size=320)
        print(f"{figi} -> {url}")