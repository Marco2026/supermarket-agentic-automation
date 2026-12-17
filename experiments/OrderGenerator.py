import math
import random


class OrderGenerator:
    """Genera pedidos aleatorios donde la popularidad de los productos sigue
    una distribución gaussiana y la cantidad por producto es uniforme en [1, 4]."""

    def __init__(
        self,
        products: list[str],
        seed: int | None = None,
        mean_ratio: float = 0.5,
        std_ratio: float = 0.15,
        min_items: int = 1,
        max_items: int = 5,
        min_qty: int = 1,
        max_qty: int = 4,
        shuffle_catalog: bool = False,
    ):
        """
        :param products: Lista de nombres de productos disponibles (ej. ["Product 1", ..., "Product 60"]).
        :param seed: Semilla para reproducibilidad (siempre se obtienen los mismos pedidos para cualquier experimento).
        :param mean_ratio: Posición del pico de popularidad en [0, 1] (0.5 = productos centrales).
        :param std_ratio: Desviación típica relativa al número de productos (menor = más concentrado en unos pocos).
        :param min_items: Número mínimo de productos distintos por pedido.
        :param max_items: Número máximo de productos distintos por pedido.
        :param min_qty: Cantidad mínima de unidades por producto (1).
        :param max_qty: Cantidad máxima de unidades por producto (4).
        :param shuffle_catalog: Si es True, baraja qué productos son los "famosos" al crear el generador.
        """
        if not products:
            raise ValueError("La lista de productos no puede estar vacía.")

        self.rng = random.Random(seed)

        self.products = list(products)
        if shuffle_catalog:
            self.rng.shuffle(self.products)

        self.min_items = min_items
        self.max_items = min(max_items, len(self.products))
        self.min_qty = min_qty
        self.max_qty = max_qty

        # Precalcula los pesos gaussianos para cada índice i in [0, N-1]
        n = len(self.products)
        mu = mean_ratio * (n - 1)
        sigma = max(std_ratio * n, 1e-6)  # Evita división por cero

        self.weights = [
            math.exp(-0.5 * ((i - mu) / sigma) ** 2)
            for i in range(n)
        ]

    def generate_order(self) -> dict[str, int]:
        """Genera un único pedido {producto: cantidad} sin productos duplicados."""
        num_items = self.rng.randint(self.min_items, self.max_items)
        selected_products = self._weighted_sample_without_replacement(num_items)
        return {
            product: self.rng.randint(self.min_qty, self.max_qty)
            for product in selected_products
        }

    def generate_orders(self, count: int) -> list[dict[str, int]]:
        """Genera una lista de `count` pedidos."""
        return [self.generate_order() for _ in range(count)]

    def _weighted_sample_without_replacement(self, k: int) -> list[str]:
        """Selecciona `k` productos distintos respetando los pesos gaussianos."""
        pool_products = list(self.products)
        pool_weights = list(self.weights)
        chosen = []

        for _ in range(k):
            picked = self.rng.choices(pool_products, weights=pool_weights, k=1)[0]
            idx = pool_products.index(picked)
            chosen.append(picked)
            pool_products.pop(idx)
            pool_weights.pop(idx)

        return chosen

if __name__ == "__main__":
    # Ejemplo de uso
    products = [f"Product {i}" for i in range(1, 61)]
    generator = OrderGenerator(products)

    # Genera 5 pedidos de ejemplo
    for i in range(5):
        order = generator.generate_order()
        print(f"Pedido {i + 1}: {order}")