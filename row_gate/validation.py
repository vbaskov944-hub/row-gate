"""Validate the public row contract before returning a normalized row."""

import re

FIELDS = {"sku", "description", "quantity", "unit"}
SKU_PATTERN = re.compile(r"[A-Z]{2}-[0-9]{4}")
UNITS = ("pcs", "m", "kg")


class InvalidRow(ValueError):
    def __init__(self, fields):
        super().__init__("The specification row failed validation.")
        self.fields = fields


def validate_row(value):
    if not isinstance(value, dict):
        raise InvalidRow({"body": "Send a JSON object with the four row fields."})

    errors = {}
    unknown = sorted(value.keys() - FIELDS)
    if unknown:
        errors["body"] = "Unexpected fields: " + ", ".join(unknown) + "."

    sku = value.get("sku")
    if not isinstance(sku, str) or not SKU_PATTERN.fullmatch(sku):
        errors["sku"] = "Use two uppercase letters, a hyphen, and four digits, e.g. AB-0123."

    description = value.get("description")
    if not isinstance(description, str) or not 1 <= len(description.strip()) <= 80:
        errors["description"] = "Enter 1 to 80 characters after trimming spaces."

    quantity = value.get("quantity")
    if type(quantity) is not int or not 1 <= quantity <= 10000:
        errors["quantity"] = "Enter a whole number from 1 to 10000."

    unit = value.get("unit")
    if unit not in UNITS:
        errors["unit"] = "Use one of: pcs, m, kg."

    if errors:
        raise InvalidRow(errors)

    return {"sku": sku, "description": description.strip(), "quantity": quantity, "unit": unit}
