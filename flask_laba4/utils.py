def validate_expense_form(device: str, price: str):
    errors = []

    if not device or not device.strip():
        errors.append("Поле 'Устройство' обязательно.")

    if not price or not price.strip():
        errors.append("Поле 'Стоимость' обязательно.")
    else:
        try:
            value = float(price.replace(",", "."))
            if value <= 0:
                errors.append("Стоимость должна быть положительным числом.")
        except ValueError:
            errors.append("Стоимость должна быть числом.")
    if len(price) > 10:
        errors.append("Слишком большое число")
    if len(device) > 100:
        errors.append("Слишком длинное название")
    return errors
