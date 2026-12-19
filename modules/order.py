class Order:
    def __init__(self, order_id, customer_id, customer_name, customer_phone, customer_email,
                 customer_address, list_items, total_price, date, status="pending", note=""):
        self.order_id = order_id
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.customer_phone = customer_phone
        self.customer_email = customer_email
        self.customer_address = customer_address
        self.list_items = list_items
        self.total_price = total_price
        self.date = date
        self.status = status
        self.note = note

    def __str__(self):
        items_str = ""
        for item in self.list_items:
            items_str += f"(Product ID: {item['product_id']}, Qty: {item['quantity']}) "
        return (
            f"Order ID: {self.order_id} | "
            f"Customer: {self.customer_name} | "
            f"Phone: {self.customer_phone} | "
            f"Total: {self.total_price} | "
            f"Status: {self.status}"
        )