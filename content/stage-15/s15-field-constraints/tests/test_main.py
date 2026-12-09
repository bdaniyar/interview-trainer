from decimal import Decimal

import pytest
from pydantic import ValidationError

from main import Product


@pytest.mark.parametrize("sku, price, quantity", [
    ("ABC-1234", "10.50", 0),
    ("XYZ-9876", "0.001", 1),
])
def test_valid(sku, price, quantity):
    product = Product(sku=sku, price=price, quantity=quantity)

    assert product.sku == sku
    assert isinstance(product.price, Decimal)
    assert product.price == Decimal(price)
    assert product.quantity == quantity


@pytest.mark.parametrize(("field", "value"), [
    ("sku", "bad"),
    ("sku", "AbC-1234"),
    ("sku", "ABC-1234-extra"),
    ("sku", "extra-ABC-1234"),
    ("sku", "ABC-123"),
    ("price", 0),
    ("price", "-1.50"),
    ("quantity", -1),
])
def test_invalid(field, value):
    data = {"sku": "ABC-1234", "price": "1", "quantity": 1}
    data[field] = value

    with pytest.raises(ValidationError):
        Product(**data)
