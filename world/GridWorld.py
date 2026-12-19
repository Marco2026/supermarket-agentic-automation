import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import random

from .Rack import Rack
from .Shelf import Shelf
from .Cart import Cart
from .BatteryCharger import BatteryCharger
from global_config import MAX_STOCK_PER_SHELF


# Colores de las celdas del mapa
COLORS = {
    "F": "snow",
    "S": "sienna",
    "C": "cornflowerblue",
    "W": "lightgray",
    "B": "greenyellow",
    "R": "dimgray",
}

# Celdas válidas y celdas transitables
VALID_CELLS = set("FSCWBRN")
WALKABLE_CELLS = set("FWB")

# Acciones de movimiento: (dx, dy). La fila 0 está arriba.
MOVES = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
    "WAIT": (0, 0)
}


class GridWorld:
    def __init__(self, grid, agent_starts=None):
        """
        grid: lista de strings o string multilínea que representa el mapa.
        agent_starts: dict {id: (x, y)} o lista de posiciones [(x, y), ...] (ids 0, 1, ...).
        """
        if isinstance(grid, str):
            grid = [line.strip() for line in grid.strip().splitlines() if line.strip()]

        if not all(len(row) == len(grid[0]) for row in grid):
            raise ValueError("All rows in the grid must have the same length")

        invalid = {c for row in grid for c in row} - VALID_CELLS
        if invalid:
            raise ValueError(f"Invalid cells in grid: {invalid}")

        # Guardar dimensiones y mapa
        self.width = len(grid[0])                       # Ancho del mapa (número de columnas)
        self.height = len(grid)                         # Alto del mapa (número de filas)
        self.grid = grid                                # Lista de strings que representa el mapa

        # Diccionarios de agentes y su estado
        self.agents = {}                                # id_agente -> (x, y)
        self.carrying = {}                              # id_agente -> producto que lleva (o None)
        self._initial_positions = {}                    # id_agente -> (x, y) (para resetear)

        # Diccionarios de objetos del mundo
        self.shelves = {}                               # (x, y) -> Shelf
        self.carts = {}                                 # (x, y) -> Cart
        self.chargers = {}                              # (x, y) -> BatteryCharger
        self.racks = {}                                 # (x, y) -> Rack
        self.load_shelves_carts_chargers_and_racks()

        # Opciones de matplotlib para renderizar el mundo y los agentes
        self._fig = None
        self._ax = None                                 
        self._info_ax = None
        self._info_text = None
        self._agent_artists = []

        if agent_starts is not None:
            self.spawn_agents(agent_starts)

    # ------------------------------------------------------------------
    # Consulta del mapa
    # ------------------------------------------------------------------
    def get_cell(self, x, y):
        """Devuelve el tipo de celda en la posición (x, y)."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x]
        raise IndexError("Cell coordinates are out of bounds")

    def _adjacent(self, agent_id, target):
        """Devuelve True si el agente está en una celda adyacente a la posición target."""
        x, y = self.agents[agent_id]
        return abs(x - target[0]) + abs(y - target[1]) == 1 

    # ------------------------------------------------------------------
    # Agentes
    # ------------------------------------------------------------------
    def spawn_agents(self, starts):
        """
        starts: dict {id: (x, y)} o lista de posiciones [(x, y), ...] (ids 0, 1, ...).
        Crea los agentes en las posiciones especificadas.
        Se llama una vez al crear el mundo; los agentes no aparecen ni desaparecen después.
        """
        if not isinstance(starts, dict):
            starts = dict(enumerate(starts))

        positions = list(starts.values())
        if len(set(positions)) != len(positions):
            raise ValueError("Dos agentes comparten posición inicial")
        for aid, (x, y) in starts.items():
            if not (0 <= x < self.width and 0 <= y < self.height):
                raise ValueError(f"Agente {aid}: {(x, y)} fuera del mapa")
            if self.grid[y][x] not in WALKABLE_CELLS:
                raise ValueError(f"Agente {aid}: {(x, y)} no es suelo (F, W o B)")

        self._initial_positions = dict(starts)
        self.agents = dict(starts)
        self.carrying = {a: None for a in starts}

    def reset(self):
        """
        Reinicia el mundo al estado inicial.
        (No se utiliza en la simulación, pero puede ser útil para pruebas.)
        """
        self.agents = dict(self._initial_positions)
        self.carrying = {a: None for a in self._initial_positions}
        for charger in self.chargers.values():
            charger.occupied_by = None

    def perceive(self, agent_id):
        """Lo único que el agente puede saber del estado dinámico del mundo."""
        x, y = self.agents[agent_id]
        return {
            "position": self.agents[agent_id],                                      # Posición del agente
            "others": {a: p for a, p in self.agents.items()
                        if a != agent_id and abs(p[0] - x) + abs(p[1] - y) <= 1},   # Se le otorga la posición de los demás agentes cercanos para simular que tuviera un sensor de proximidad
            "carrying": self.carrying[agent_id]                                     # Producto que lleva el agente (o None)
        }

    def step(self, agent_id, action):
        """
        Ejecuta la acción de un agente. Devuelve True si tuvo éxito.
        Un movimiento fallido (pared, estantería, borde u otro agente) no mueve al agente:
        es información útil para la capa reactiva.
        """
        # Valorar acciones de manipulación de objetos (pick, put, restock)
        if isinstance(action, tuple):                                   
            kind, target = action
            if kind == "PICK_SHELF":                                    # Recoger de una estantería (shelf)
                return self._pick_shelf(agent_id, target)               # target = (pos) (posición de la estantería)
            elif kind == "PICK_RACK":                                   # Recoger de una estantería del almacén (rack)
                return self._pick_rack(agent_id, target[0], target[1])  # target = (pos, product) (posición del rack y producto, ya que un rack tiene varios productos)
            elif kind == "PUT":                                         # Colocar un objeto en un carrito (cart)
                return self._put(agent_id, target)                      # target = (pos) (posición del carrito)
            elif kind == "RESTOCK":                                     # Colocar un objeto en una estantería (shelf)
                return self._restock(agent_id, target)                  # target = (pos) (posición de la estantería)

        # Valorar acciones de carga y descarga de batería (plug_in, unplug)
        if action == "PLUG_IN":
            return self._plug_in(agent_id)
        if action == "UNPLUG":
            return self._unplug(agent_id)    

        # Valorar acciones de movimiento (UP, DOWN, LEFT, RIGHT, WAIT)
        if action not in MOVES:
            raise ValueError(f"Acción desconocida: {action}")

        dx, dy = MOVES[action]
        x, y = self.agents[agent_id]
        nx, ny = x + dx, y + dy

        if action == "WAIT":
            return True
        if not (0 <= nx < self.width and 0 <= ny < self.height):        # Movimiento fuera del mapa
            return False
        if self.grid[ny][nx] not in WALKABLE_CELLS:                     # Movimiento a celda no transitable (pared, estantería, carrito, cargador o rack)
            return False
        if (nx, ny) in self.agents.values():                            # Movimiento a celda ocupada por otro agente (simulación de sensor de proximidad)
            return False

        self.agents[agent_id] = (nx, ny)                                # Movimiento exitoso: actualizar posición del agente
        return True

    def _pick_shelf(self, agent_id, target):
        """Recoge un producto de una estantería (shelf) si el agente está adyacente y no lleva nada."""
        shelf = self.shelves.get(target)
        if shelf is None or self.carrying[agent_id] is not None \
                or not self._adjacent(agent_id, target):
            return False
        product = shelf.pick()
        self.carrying[agent_id] = product
        return product is not None

    def _pick_rack(self, agent_id, target_pos, product):
        """Recoge un producto de un rack si el agente está adyacente y no lleva nada."""
        rack = self.racks.get(target_pos)
        if rack is None or self.carrying[agent_id] is not None \
                or not self._adjacent(agent_id, target_pos):
            return False
        picked = rack.pick(product)
        self.carrying[agent_id] = picked
        return picked is not None

    def _put(self, agent_id, target):
        """Coloca un producto en un carrito (cart) si el agente está adyacente y lleva algo."""
        cart, product = self.carts.get(target), self.carrying[agent_id]
        if cart is None or product is None or not self._adjacent(agent_id, target):
            return False
        if not cart.store(product):
            return False
        self.carrying[agent_id] = None
        return True

    def _restock(self, agent_id, target_pos):
        """Repone un producto en una estantería (shelf) si el agente está adyacente y lleva algo."""
        shelf = self.shelves.get(target_pos)
        product = self.carrying[agent_id]
        if shelf is None or product is None or shelf.product != product \
                or not self._adjacent(agent_id, target_pos):
            return False
        added = shelf.restock(1)
        if added > 0:
            self.carrying[agent_id] = None
            return True
        return False

    def _plug_in(self, agent_id):
        """Conecta el agente a un cargador (charger) si está sobre él."""
        charger = self.chargers.get(self.agents[agent_id])
        if charger is None:
            return False
        return charger.plug_in(agent_id)

    def _unplug(self, agent_id):
        """Desconecta el agente de un cargador (charger) si está sobre él."""
        charger = self.chargers.get(self.agents[agent_id])
        if charger is None:
            return False
        charger.unplug(agent_id)
        return True

    # ------------------------------------------------------------------
    # Initialize world
    # ------------------------------------------------------------------
    def load_shelves_carts_chargers_and_racks(self):
        """Carga las estanterías, carritos, cargadores y racks según el mapa."""
        products = list()
        for y, row in enumerate(self.grid):
            for x, cell in enumerate(row):
                if cell == "S":                                                     # Crea una estantería (shelf) con un producto y cantidad aleatoria
                    sid = len(self.shelves) + 1
                    product = f"Product {sid}"                                      # Nombre del producto asociado a la estantería (por ejemplo, "Product 1", "Product 2", ...)
                    product_quantity = random.randint(0, MAX_STOCK_PER_SHELF)       # Las unidades de producto por estantería siguen una distribución uniforme de 0 a MAX_STOCK_PER_SHELF
                    self.shelves[(x, y)] = Shelf(
                        id=sid,
                        product=product,
                        quantity=product_quantity,
                        max_stock=MAX_STOCK_PER_SHELF
                    )
                    products.append(product)
                elif cell == "R":                                                   # Crea un rack con una lista vacía de productos
                    rid = len(self.racks) + 1
                    self.racks[(x, y)] = Rack(rid, [])          
                elif cell == "C":                                                   # Crea un carrito (cart) con un identificador único y sin pedido asignado (None)
                    cid = len(self.carts) + 1
                    self.carts[(x, y)] = Cart(cid, None)
                elif cell == "B":                                                   # Crea un cargador (battery charger) con un identificador único y sin agente conectado (None)
                    bid = len(self.chargers) + 1
                    self.chargers[(x, y)] = BatteryCharger(bid)

        self._distribute_products_to_racks(products)

    def _distribute_products_to_racks(self, products):
        """Distribuye los productos entre los racks de forma equilibrada."""
        if not self.racks:
            return
        num_racks = len(self.racks)
        base, remainder = divmod(len(products), num_racks)
        start_index = 0
        for i, rack in enumerate(self.racks.values()):
            rack_size = base + (1 if i < remainder else 0)
            end_index = start_index + rack_size
            rack_products = products[start_index:end_index]
            rack.assign_products(rack_products)
            start_index = end_index

    # ------------------------------------------------------------------
    # Render
    # ------------------------------------------------------------------
    def _draw_static(self):
        """Dibuja el terreno una sola vez junto al panel lateral de estado."""
        self._fig, (self._ax, self._info_ax) = plt.subplots(
            1, 2, figsize=(13, 6.5), gridspec_kw={"width_ratios": [1.35, 1]}
        )
        for y, row in enumerate(self.grid):
            for x, cell in enumerate(row):
                if cell == "N":
                    continue  # no se dibuja nada
                self._ax.add_patch(Rectangle((x, y), 1, 1,
                                             facecolor=COLORS[cell],
                                             edgecolor="gray", linewidth=1))
        for (x, y), cart in self.carts.items():
            self._ax.text(x + 0.5, y + 0.5, f"C{cart.id}", ha="center",
                          va="center", color="white", fontsize=8, fontweight="bold")
        self._ax.set_xlim(0, self.width)
        self._ax.set_ylim(self.height, 0)   # eje y invertido: la fila 0 queda arriba
        self._ax.set_aspect("equal")
        self._ax.axis("off")

        self._info_ax.axis("off")
        self._info_text = self._info_ax.text(
            0.02, 0.98, "", va="top", ha="left",
            fontsize=9, family="monospace", transform=self._info_ax.transAxes
        )
        self._fig.tight_layout()

    def _format_panel_text(self, agents, managers):
        """Devuelve el texto que se muestra en el panel lateral de estado (útil para depurar)."""
        lines = ["AGENTES", "-" * 38]
        if agents is not None:
            for agent in sorted(agents, key=lambda a: a.id):
                carrying = self.carrying.get(agent.id) or "-"
                status = " [CARGANDO]" if agent.charging else ""
                lines.append(
                    f"Agente {agent.id} | Bat: {agent.battery:5.1f}%{status} | Lleva: {carrying}"
                )
        else:
            for aid in sorted(self.agents):
                carrying = self.carrying.get(aid) or "-"
                lines.append(f"Agente {aid} | Lleva: {carrying}")

        if managers is not None:
            lines += ["", "MANAGERS (PEDIDOS)", "-" * 38]
            for manager in sorted(managers, key=lambda m: (m.cart.id, m.id)):
                lines.append(f"Manager {manager.cart.id} {manager.id}:")
                if manager.finished_at is not None:
                    lines.append("  (Pedido completado)")
                elif not manager.cart.order:
                    lines.append("  (Sin pedido)")
                else:
                    for product, qty in manager.cart.order.items():
                        done = manager.cart.content.get(product, 0)
                        lines.append(f"  - {product}: {done}/{qty}")
        return "\n".join(lines)

    def render(self, pause=0.2, agents=None, managers=None):
        """
        Redibuja los agentes y el panel lateral de estado sobre la misma ventana.
        Llama a render() en cada tick; al terminar la simulación usa plt.show()
        para mantener la ventana abierta.
        """
        if self._fig is None or not plt.fignum_exists(self._fig.number):
            self._draw_static()
            self._agent_artists = []

        for artist in self._agent_artists:
            artist.remove()
        self._agent_artists = []

        for aid, (x, y) in self.agents.items():
            circle = Circle((x + 0.5, y + 0.5), 0.35, facecolor="tomato",
                            edgecolor="darkred", zorder=3)
            label = self._ax.text(x + 0.5, y + 0.5, str(aid), ha="center",
                                  va="center", color="white", zorder=4)
            self._ax.add_patch(circle)
            self._agent_artists += [circle, label]

        self._info_text.set_text(self._format_panel_text(agents, managers))
        self._fig.canvas.draw_idle()
        plt.pause(pause)