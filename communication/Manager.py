from experiments.StatsCollector import Observable


class Manager(Observable):
    """Manager de un carro. Dos niveles de comunicación:

    Nivel 1, reclutamiento (manager <-> todos los agentes):
      RECRUIT (broadcast) -> OFFER (si libre, con coste) -> ENROLL (los mejores)
      -> DECLINE (si el agente ya se ha comprometido con otro manager)

    Nivel 2, reparto de tareas (manager <-> su equipo), Contract Net:
      CFP -> PROPOSE -> ACCEPT -> DONE / FAIL
    Al sobrar agentes (quedan menos productos que miembros ociosos) o al terminar:
      RELEASE, y esos agentes quedan libres para otros managers.
    """
    BID_WINDOW = 2   # ticks entre la petición y la decisión (ida y vuelta)
    COOLDOWN = 5     # ticks mínimos entre rondas repetidas si no ha pasado nada nuevo

    def __init__(self, pos, cart, network, max_team=4):
        super().__init__()
        self.id = pos                                       # El carro se identifica por su posición
        self.cart = cart                                    # Carrito que gestiona el manager
        self.network = network                              # Red de comunicación con los agentes
        self.max_team = max_team                            # Máximo de agentes que puede reclutar
        self.team = set()                                   # Empieza sin agentes
        self.tasks = {}                                     # Task_id -> {"product", "state", "agent"}
        self.offers = []                                    # (coste, id_agente)
        self.bids = []                                      # (coste, id_agente, task_id)
        self.t = 0                                          # Ticks transcurridos desde que se asignó el pedido
        self.started_at = None                              # Tick en el que se asignó el pedido
        self.finished_at = None                             # Tick en el que se terminó el pedido
        self._recruit_start = self._last_recruit = None     # Tick en el que se lanzó la última ronda de reclutamiento
        self._cfp_start = self._last_cfp = None             # Tick en el que se lanzó la última ronda de reparto de tareas

    def assign_order(self, order):
        """Asigna un pedido al carrito y prepara las tareas para los agentes."""
        self.started_at = self.t
        self.cart.assign_order(order)
        units = [p for p, qty in order.items() for _ in range(qty)]
        self.tasks = {i: {"product": p, "state": "open", "agent": None}
                      for i, p in enumerate(units)}
        self.finished_at = None

    def tick(self):
        """Avanza un tick de simulación y procesa los mensajes recibidos."""
        if self.finished_at is not None:
            return
        self.t += 1
        event = self._read_messages()

        enrolled = False
        if self._recruit_start is not None and self.t - self._recruit_start >= self.BID_WINDOW:     # Ha pasado el tiempo de espera para recibir ofertas de reclutamiento, se aceptan las mejores
            enrolled = self._enroll()
            self._recruit_start = None
        if self._cfp_start is not None and self.t - self._cfp_start >= self.BID_WINDOW:             # Ha pasado el tiempo de espera para recibir ofertas de reparto de tareas, se aceptan las mejores
            self._award()
            self._cfp_start = None

        if self.tasks and self._pending() == 0:                                                     # Todas las tareas han sido completadas, se termina el pedido
            self._finish()
            return
        self._release_surplus()
        self._maybe_recruit(event)
        self._maybe_announce(event or enrolled)

    # ------------------------------------------------------------------
    # Estado
    # ------------------------------------------------------------------
    def _open_tasks(self):
        """Devuelve un diccionario de tareas abiertas: task_id -> producto."""
        return {i: t["product"] for i, t in self.tasks.items() if t["state"] == "open"}

    def _pending(self):
        """Devuelve el número de tareas abiertas o en curso (no completadas)."""
        return sum(t["state"] != "done" for t in self.tasks.values())

    def _busy(self):
        """Devuelve el conjunto de agentes ocupados con tareas (no libres)."""
        return {t["agent"] for t in self.tasks.values() if t["state"] == "awarded"}

    def _target_size(self):
        """Devuelve el tamaño del equipo objetivo, basado en el número de tareas pendientes."""
        return min(self.max_team, self._pending())

    def _read_messages(self):
        """Lee los mensajes recibidos y actualiza el estado interno del manager. Devuelve True si algo ha cambiado y conviene actuar ya."""
        event = False                        # algo ha cambiado: conviene actuar ya
        for msg in self.network.receive(self.id):
            kind = msg["type"]
            if kind == "OFFER":                                                 # Un agente ha respondido a la ronda de reclutamiento con un coste, se añade a la lista de ofertas
                self.offers.append((msg["cost"], msg["from"]))
            elif kind == "DECLINE":                                             # Un agente rechazó la oferta de enrolamiento, se le descarta del equipo
                self.team.discard(msg["from"])
                event = True
            elif kind == "PROPOSE":                                             # Un agente propone un coste para una tarea, se añade a la lista de ofertas
                self.bids += [(cost, msg["from"], task_id)
                              for task_id, cost in msg["bids"].items()]
            elif kind == "DONE":                                                # Un agente ha completado una tarea, se marca como completada
                task = self.tasks.get(msg["task_id"])
                if task is not None and task["state"] == "awarded" and task["agent"] == msg["from"]:
                    task["state"] = "done"
                    event = True
            elif kind == "FAIL":                                                # Un agente ha fallado una tarea, se marca como abierta de nuevo y se libera al agente
                task = self.tasks.get(msg["task_id"])
                if task is not None and task["state"] == "awarded" and task["agent"] == msg["from"]:
                    task.update(state="open", agent=None)
                    event = True
            elif kind == "LEAVE":                                               # Un agente ha abandonado el equipo, se le descarta y se liberan sus tareas
                self.team.discard(msg["from"])
                for task in self.tasks.values():
                    if task["state"] == "awarded" and task["agent"] == msg["from"]:
                        task.update(state="open", agent=None)
                event = True
        return event

    # ------------------------------------------------------------------
    # Nivel 1: reclutamiento y liberación
    # ------------------------------------------------------------------
    def _maybe_recruit(self, event):
        """Si hay tareas abiertas y no hay suficientes miembros, lanza una ronda de reclutamiento."""
        if self._recruit_start is not None or len(self.team) >= self._target_size():            # Ya hay una ronda en curso o ya hay suficientes miembros
            return
        if event or self._last_recruit is None or self.t - self._last_recruit >= self.COOLDOWN: # Ha pasado suficiente tiempo desde la última ronda de reclutamiento
            self.offers = []
            self.network.broadcast({"type": "RECRUIT", "from": self.id,                         # Solicita ofertas de reclutamiento a todos los agentes, indicando cuántos miembros necesita
                                "slots": self._target_size() - len(self.team)})
            self._recruit_start = self._last_recruit = self.t

    def _enroll(self):
        """Acepta a los agentes que han hecho la mejor oferta y les envía un mensaje de enrolamiento."""
        slots = self._target_size() - len(self.team)
        chosen = sorted(self.offers)[:max(slots, 0)]                                            # Menor coste primero
        for _, agent_id in chosen:
            self.team.add(agent_id)
            self.network.send({"type": "ENROLL", "from": self.id, "to": agent_id})              # Envía un mensaje de enrolamiento a los agentes elegidos
        self.offers = []
        return bool(chosen)

    def _release_surplus(self):
        """Si hay más miembros ociosos que tareas abiertas, libera los que sobran."""
        idle = sorted(self.team - self._busy())
        surplus = len(idle) - len(self._open_tasks())
        for agent_id in idle[::-1][:max(surplus, 0)]:
            self._release(agent_id)

    def _release(self, agent_id):
        """Libera a un agente del equipo enviándole un mensaje de liberación."""
        self.team.discard(agent_id)
        self.network.send({"type": "RELEASE", "from": self.id, "to": agent_id})

    def _finish(self):
        """Marca el pedido como completado, entrega el pedido y libera a todos los miembros del equipo."""
        self.cart.deliver_order()
        for agent_id in sorted(self.team):
            self._release(agent_id)
        self.finished_at = self.t
        self.notify("ORDER_COMPLETED", cart_id=self.cart.id, duration=self.finished_at - self.started_at)

    # ------------------------------------------------------------------
    # Nivel 2: reparto de tareas entre los miembros del equipo
    # ------------------------------------------------------------------
    def _maybe_announce(self, urgent):
        """Si hay tareas abiertas y miembros libres, lanza una ronda de reparto de tareas (CFP)."""
        if self._cfp_start is not None:                                                         # Ya hay una ronda en curso, no se lanza otra
            return
        idle, tasks = self.team - self._busy(), self._open_tasks()
        if not idle or not tasks:                                                               # No hay miembros libres o no hay tareas abiertas, no se lanza la ronda
            return
        if urgent or self._last_cfp is None or self.t - self._last_cfp >= self.COOLDOWN:        # Ha pasado suficiente tiempo desde la última ronda de reparto de tareas
            self.bids = []
            for agent_id in sorted(idle):
                self.network.send({"type": "CFP", "from": self.id, "to": agent_id, "tasks": tasks})
            self._cfp_start = self._last_cfp = self.t

    def _award(self):
        """Acepta las mejores ofertas y asigna las tareas a los agentes correspondientes (ACCEPT)."""
        busy = set()
        for cost, agent_id, task_id in sorted(self.bids):                                       # Menor coste primero
            task = self.tasks[task_id]
            if task["state"] != "open" or agent_id in busy or agent_id not in self.team:        # La tarea ya ha sido asignada, el agente ya tiene otra tarea o el agente ya no está en el equipo, se ignora la oferta
                continue
            task.update(state="awarded", agent=agent_id)
            busy.add(agent_id)
            self.network.send({"type": "ACCEPT", "from": self.id, "to": agent_id,
                           "task_id": task_id, "product": task["product"]})
        self.bids = []