from collections import defaultdict


class Observer:
    """Interfaz base del patrón Observer."""
    def update(self, event_type: str, data: dict):
        raise NotImplementedError


class Observable:
    """Clase o mixin para los sujetos que emiten eventos."""
    def __init__(self):
        self._observers = []

    def attach(self, observer: Observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: Observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event_type: str, **data):
        for observer in self._observers:
            observer.update(event_type, data)


class StatsCollector(Observer):
    """Observador concreto que almacena los sucesos de la run en listas."""
    def __init__(self):
        self.current_tick = 0
        # Listas de eventos históricos
        self.ticks_history = []          # Estado por tick (batería media, mensajes, etc.)
        self.orders_completed = []       # Pedidos completados con tiempo de resolución
        self.restocks_events = []        # Reposiciones realizadas y abandonadas
        self.charging_events = []        # Veces que los agentes van a cargar
        self.collisions_blocked = []     # Bloqueos / replanificaciones
        self.messages_log = []           # Tráfico de red por tipo de mensaje
        self.abandoned_plans = []        # Planes fallidos / abortados
        self.battery_comsumptions = []   # Consumo de batería por tick
        self.dead_agents = []            # Agentes que se quedan sin batería (<= 0)

    def set_tick(self, tick: int):
        self.current_tick = tick

    def update(self, event_type: str, data: dict):
        record = {"tick": self.current_tick, **data}

        if event_type == "TICK_END":
            self.ticks_history.append(record)
        elif event_type == "ORDER_COMPLETED":
            self.orders_completed.append(record)
        elif event_type == "SHELF_RESTOCKED":
            self.restocks_events.append(record)
        elif event_type == "CHARGE_STARTED":
            self.charging_events.append(record)
        elif event_type == "AGENT_BLOCKED":
            self.collisions_blocked.append(record)
        elif event_type == "MESSAGE_SENT":
            self.messages_log.append(record)
        elif event_type == "PLAN_ABANDONED":
            self.abandoned_plans.append(record)
        elif event_type == "BATTERY_CONSUMED":
            self.battery_comsumptions.append(record)
        elif event_type == "AGENT_DIED":
            self.dead_agents.append(record)

    def generate_report(self):
        """Genera un resumen estadístico a partir de las listas almacenadas."""
        total_orders = len(self.orders_completed)
        avg_order_time = (
            sum(o["duration"] for o in self.orders_completed) / total_orders
            if total_orders > 0 else 0
        )
        msgs_by_type = defaultdict(int)
        for m in self.messages_log:
            msgs_by_type[m["msg_type"]] += 1

        battery_by_reason = defaultdict(float)
        for b in self.battery_comsumptions:
            battery_by_reason[b["reason"]] += b["amount"]

        total_battery = sum(battery_by_reason.values())
        battery_per_order = total_battery / total_orders if total_orders > 0 else 0.0

        return {
            "total_ticks": self.current_tick,
            "orders_completed": total_orders,
            "orders_completed_per_tick": round(total_orders / self.current_tick, 2) if self.current_tick > 0 else 0,
            "avg_order_duration_ticks": round(avg_order_time, 2),
            "total_restocks": len(self.restocks_events),
            "total_charges": len(self.charging_events),
            "total_blocks": len(self.collisions_blocked),
            "total_abandoned_plans": len(self.abandoned_plans),
            "total_messages": len(self.messages_log),
            "total_battery_consumed": round(total_battery, 2),
            "battery_per_order": round(battery_per_order, 3),
            "total_deaths": len(self.dead_agents),
            "dead_agents": list(self.dead_agents),
            "battery_consumed_by_reason": {k: round(v, 2) for k, v in battery_by_reason.items()},
            "messages_breakdown": dict(msgs_by_type),
        }