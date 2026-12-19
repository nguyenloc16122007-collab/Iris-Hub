from datetime import datetime


class Product:
    def __init__(self, id, name, brand, price, quantity,
                 skin_type, target_problem, expiry_date,
                 category, detail, images):

        self.id = id
        self.name = name
        self.brand = brand
        self.price = price
        self.quantity = quantity
        self.skin_type = skin_type
        self.target_problem = target_problem
        self.category = category.lower()
        self.detail = detail
        self.images = images

        # xử lý ngày hết hạn
        if isinstance(expiry_date, str):
            self.expiry_date = datetime.strptime(
                expiry_date, "%d/%m/%Y"
            ).date()
        else:
            self.expiry_date = expiry_date

    def __str__(self):
        return (
            f"{self.id} - {self.name} "
            f"- {self.category.upper()} "
            f"- HSD: {self.expiry_date.strftime('%d/%m/%Y')}"
        )