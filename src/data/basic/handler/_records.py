from dataclasses import fields
from datetime import date, datetime
from typing import get_type_hints

from ..model_dataclasses import Customer, Order, Product


MODELS = {"customers": Customer, "products": Product, "orders": Order}


def field_names(model):
    return [field.name for field in fields(model)]


def record_from_values(model, values):
    converted = {}
    for name, field_type in get_type_hints(model).items():
        value = values[name]
        if field_type is date:
            value = value.date() if isinstance(value, datetime) else date.fromisoformat(value)
        elif field_type is int:
            value = int(value)
        elif value is None:
            value = ""
        converted[name] = value
    return model(**converted)
