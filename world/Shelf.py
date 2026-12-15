class Shelf:
    def __init__(self, id, product, quantity=None, max_stock=10):
        self.id = id
        self.product = product
        self.quantity = quantity    # None = stock infinito (MVP)
        self.max_stock = max_stock

    def has_stock(self):
        """Devuelve True si el estante tiene stock, False en caso contrario."""
        return self.quantity is None or self.quantity > 0
    
    def is_full(self):
        """Devuelve True si el estante está lleno, False en caso contrario."""
        return self.quantity is not None and self.quantity >= self.max_stock

    def pick(self):
        """Saca una unidad. Devuelve el producto, o None si no hay stock."""
        if not self.has_stock():
            return None
        if self.quantity is not None:
            self.quantity -= 1
        return self.product

    def restock(self, amount):
        """Agrega unidades. Devuelve la cantidad agregada."""
        if self.is_full():
            return 0
        if self.quantity is None:
            self.quantity = 0
        added = min(amount, self.max_stock - self.quantity)
        self.quantity += added
        return added