import random
from experiments.OrderGenerator import OrderGenerator
from world.GridWorld import GridWorld
from agents.BDIAgent import BDIAgent
from communication.Manager import Manager
from communication.Network import Network
from .StatsCollector import StatsCollector
import global_config as cfg
from .maps import MAP_1, MAP_2, MAP_3


class Experiment:
    def __init__(
        self,
        layout: str,
        orders: list[dict],
        agent_starts: dict[int, tuple[int, int]],
        cart_positions: list[tuple[int, int]],
        seed: int | None = None,
        max_ticks: int = cfg.MAX_TICKS,
        render: bool = False,
        config_overrides: dict | None = None,
    ):
        """
        Args:
            layout (str): Diseño del mapa.
            orders (list[dict]): Lista de pedidos a completar.
            agent_starts (dict[int, tuple[int, int]]): Posiciones iniciales de los agentes.
            cart_positions (list[tuple[int, int]]): Posiciones de los carros.
            seed (int | None): Semilla para reproducibilidad.
            max_ticks (int): Número máximo de ticks para la simulación.
            render (bool): Si es True, se renderiza la simulación.
            config_overrides (dict | None): Parámetros de configuración a sobrescribir.
        """
        self.layout = layout
        self.orders = [dict(o) for o in orders]  # Copia para no mutar la lista original
        self.agent_starts = agent_starts
        self.cart_positions = cart_positions
        self.seed = seed
        self.max_ticks = max_ticks
        self.render = render
        self.config_overrides = config_overrides or {}

    def _apply_config(self):
        """Aplica los parámetros variables sobre global_config y fija la semilla."""
        for key, value in self.config_overrides.items():
            if not hasattr(cfg, key):
                raise ValueError(f"Parámetro desconocido en global_config: {key}")
            setattr(cfg, key, value)
        random.seed(self.seed)                  # Fija la semilla para reproducibilidad

    def run(self) -> dict:
        """Ejecuta una simulación completa y devuelve el informe de estadísticas."""
        self._apply_config()

        # Inicialización del mundo, agentes, managers y red de comunicación
        world = GridWorld(self.layout, agent_starts=self.agent_starts)
        network = Network()
        stats = StatsCollector()
        network.attach(stats)

        # Prepara la información de ubicación de productos en estantes y racks
        shelves_locations = {shelf.product: pos for pos, shelf in world.shelves.items()}
        racks_locations = {
            prod: pos
            for pos, rack in world.racks.items()
            for prod in rack.products
        }

        # Inicializa agentes
        agents = []
        for agent_id in sorted(self.agent_starts.keys()):
            beliefs = {
                "world": world,
                "position": None,
                "others": {},
                "carrying": None,
                "shelf_product_locations": shelves_locations,
                "rack_product_locations": racks_locations,
            }
            agent = BDIAgent(agent_id, beliefs, desires=[], network=network)
            agent.attach(stats)
            agents.append(agent)

        # Inicializa managers
        managers = []
        for pos in self.cart_positions:
            manager = Manager(pos, world.carts[pos], network, cfg.MAX_TEAM_SIZE)
            manager.attach(stats)
            managers.append(manager)

        pending_orders = [dict(o) for o in self.orders]
        for manager in managers:
            if pending_orders:
                manager.assign_order(pending_orders.pop(0))

        # Simulación principal
        for tick in range(1, self.max_ticks + 1):
            stats.set_tick(tick)

            # Mezcla el orden de ejecución de agentes y managers para simular concurrencia
            random.shuffle(agents)
            random.shuffle(managers)

            # Ejecuta un tick para cada agente
            for agent in agents:
                action = agent.tick(world.perceive(agent.id))
                ok = world.step(agent.id, action)
                agent.feedback(ok)

            # Ejecuta un tick para cada manager
            for manager in managers:
                manager.tick()
                if manager.finished_at is not None and pending_orders:
                    manager.assign_order(pending_orders.pop(0))

            # Entrega los mensajes pendientes a sus destinatarios
            network.deliver()

            # Actualiza estadísticas de batería y mensajes
            stats.update(
                "TICK_END",
                {
                    "avg_battery": sum(a.battery for a in agents) / len(agents),
                    "total_msgs": network.sent,
                },
            )

            # Renderiza el mundo si está habilitado
            if self.render:
                world.render(pause=0.01, agents=agents, managers=managers)

            # Condición de terminación temprana: todos los managers han terminado y no hay pedidos pendientes
            if all(m.finished_at is not None for m in managers) and not pending_orders:
                break

        # Genera el informe final de estadísticas
        report = stats.generate_report()
        report["seed"] = self.seed
        report["num_agents"] = len(agents)
        report["final_batteries"] = {a.id: round(a.battery, 2) for a in agents}
        return report

    @classmethod
    def scenario_1(cls, seed: int | None = None, num_agents: int = 3, render: bool = False) -> "Experiment":
        """Crea una instancia de Experiment para el escenario 1."""
        num_shelves = MAP_1.count("S")
        products = [f"Product {i}" for i in range(1, num_shelves + 1)]

        # Genera 100 pedidos usando OrderGenerator con ponderación gaussiana
        order_gen = OrderGenerator(
            products=products,
            seed=seed,
            mean_ratio=0.5,
            std_ratio=0.15,
            min_items=1,
            max_items=5,
            min_qty=1,
            max_qty=4,
            shuffle_catalog=True
        )
        orders = order_gen.generate_orders(100)

        # Define las posiciones iniciales de los agentes y los carros para el escenario 1
        agent_starts = {1: (1, 0), 2: (3, 0), 3: (5, 0), 4: (1, 2), 5: (3, 2), 6: (5, 2)}
        agent_starts = dict(list(agent_starts.items())[:num_agents])
        cart_positions = [(3, 18), (7, 18), (12, 18), (16, 18)]
        return cls(
            MAP_1,
            orders,
            agent_starts,
            cart_positions,
            seed=seed,
            render=render,
        )

    @classmethod
    def scenario_2(cls, seed: int | None = None, num_agents: int = 3, render: bool = False) -> "Experiment":
        num_shelves = MAP_2.count("S")
        products = [f"Product {i}" for i in range(1, num_shelves + 1)]

        # Genera 100 pedidos usando OrderGenerator con ponderación gaussiana
        order_gen = OrderGenerator(
            products=products,
            seed=seed,
            mean_ratio=0.5,
            std_ratio=0.15,
            min_items=1,
            max_items=5,
            min_qty=1,
            max_qty=4,
            shuffle_catalog=True
        )
        orders = order_gen.generate_orders(100)

        # Define las posiciones iniciales de los agentes y los carros para el escenario 2
        agent_starts = {1: (1, 12), 2: (1, 14), 3: (1, 16), 4: (3, 12), 5: (3, 14), 6: (3, 16)}
        agent_starts = dict(list(agent_starts.items())[:num_agents])
        cart_positions = [(8, 1), (11, 1), (11, 19), (14, 19)]
        return cls(
            MAP_2,
            orders,
            agent_starts,
            cart_positions,
            seed=seed,
            render=render,
        )

    @classmethod
    def scenario_3(cls, seed: int | None = None, num_agents: int = 3, render: bool = False) -> "Experiment":
        num_shelves = MAP_3.count("S")
        products = [f"Product {i}" for i in range(1, num_shelves + 1)]

        # Genera 100 pedidos usando OrderGenerator con ponderación gaussiana
        order_gen = OrderGenerator(
            products=products,
            seed=seed,
            mean_ratio=0.5,
            std_ratio=0.15,
            min_items=1,
            max_items=5,
            min_qty=1,
            max_qty=4,
            shuffle_catalog=True
        )
        orders = order_gen.generate_orders(100)

        # Define las posiciones iniciales de los agentes y los carros para el escenario 3
        agent_starts = {1: (13, 3), 2: (15, 3), 3: (17, 3), 4: (12, 5), 5: (14, 5), 6: (16, 5)}
        agent_starts = dict(list(agent_starts.items())[:num_agents])
        cart_positions = [(2, 11), (2, 14), (23, 1), (26, 1)]
        return cls(
            MAP_3,
            orders,
            agent_starts,
            cart_positions,
            seed=seed,
            render=render,
        )