class Rack:
    def __init__(self, id, products=[]):
        self.id = id
        self.products = products

    def assign_products(self, products):
        """Asigna una lista de productos al rack."""
        self.products.extend(products)
        return products

    def has_product(self, product):
        """Devuelve True si el rack contiene el producto, False en caso contrario."""
        return product in self.products

    def pick(self, product):
        """Saca una unidad. Devuelve el producto, o None si no contiene ese producto."""
        if self.has_product(product):
            return product
        return None