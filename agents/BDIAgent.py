from experiments.StatsCollector import Observable

from .pathfinding import astar, adjacent_floor
import random
from global_config import IDLE_TICKS_CHARGE_THRESHOLD, MESSAGE_BATTERY_COST, STEP_BATTERY_COST, PLAN_BATTERY_COST, CHARGE_RATE, LOW_BATTERY_THRESHOLD, WAITING_TICKS, SAFETY_BATTERY_MARGIN


DELTAS = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}
NAMES = {v: k for k, v in DELTAS.items()}



class BDIAgent(Observable):

    def __init__(self, agent_id, beliefs, desires=None, intentions=None, network=None):
        """Inicializa un agente BDI con un identificador único, creencias, deseos, intenciones y una red de comunicación."""
        super().__init__()
        self.id = agent_id
        self.network = network                                              # Red de comunicación con otros agentes y manager
        self.team = None                                                    # Manager al que pertenezco
        self._offers = {}                                                   # Coste que ofrecí al ser reclutado
        if network is not None:
            network.register(agent_id)
            
        # beliefs: {"world": ..., "position": None, "others": {}, "carrying": None,
        #           "shelf_product_locations": {producto: (x, y)}, "rack_product_locations": {producto: (x, y)}}
        self.beliefs = beliefs                                              # Creencias sobre el mundo y los demás agentes (actualizadas cada tick)
        self.desires = desires if desires is not None else []               # Lista de deseos (la primera es la que se intenta cumplir primero)
        self.intentions = intentions if intentions is not None else []      # Lista de intenciones (la primera es la que se ejecuta este tick)
        self.battery = 100                                                  # Nivel de batería (0-100). Si llega a 0, el agente muere y no puede moverse ni actuar
        self.charging = False                                               # True si está enchufado a un cargador (no se mueve ni consume batería)
        self.blocked_ticks = 0                                              # Número de ticks consecutivos bloqueado por otro agente (para replanificar)
        self.idle_ticks = 0                                                 # Número de ticks consecutivos sin intenciones ni deseos (para ir al cargador a esperar)
        self._last_action = "WAIT"                                          # Acción ejecutada en el tick anterior (para feedback)
        self._source = None                                                 # Fuente de la acción: "reactive" o "deliberative"

    # ------------------------------------------------------------------
    # Ciclo principal: lo llama el bucle de simulación una vez por tick
    # ------------------------------------------------------------------
    def tick(self, percept):
        """
        Devuelve la acción a ejecutar este tick.
        Llama a perceive(), social(), react() y deliberate() (a deliberate solo en el caso de que no se disparen reglas reactivas).
        """
        self.perceive(percept)                                              # Actualiza creencias sobre el mundo y los demás agentes
        self.social()                                                       # Procesa mensajes recibidos y envía respuestas según el protocolo de comunicación

        # Si está enchufado, carga la batería y espera a que se complete la carga antes de deliberar
        if self.charging:
            if self.battery < 100:
                self.battery = min(100, self.battery + CHARGE_RATE)
            if self.battery < 100:
                self._last_action, self._source = "WAIT", "reactive"
                return "WAIT"
            # Carga completa: deliberate() ejecuta UNPLUG este mismo tick
            self.charging = False

        action, source = self.react(), "reactive"                           # Reglas de comportamiento reactivo (evitar colisiones, recargar batería, repuesto de estanterías)
        if action is None:                                                  # Ninguna regla reactiva se dispara
            action, source = self.deliberate(), "deliberative"
        self._last_action, self._source = action, source
        return action

    def feedback(self, success):
        """
        Proporciona el resultado de la acción ejecutada el tick anterior (si tuvo éxito o no).
        """
        action = self._last_action
        if success and action in DELTAS:         # sé que me he movido: actualizo mi posición
            self._consume_battery(STEP_BATTERY_COST, "step")
            x, y = self.beliefs["position"]
            dx, dy = DELTAS[action]
            self.beliefs["position"] = (x + dx, y + dy)

        if self._source == "deliberative":
            if action in DELTAS:                 # movimiento
                if success:
                    self.intentions[0]["path"].pop(0)
                    self.blocked_ticks = 0
                else:
                    self._register_block()
            elif action in ("PLUG_IN", "UNPLUG"):
                if success:
                    self.intentions.pop(0)
                    self.charging = (action == "PLUG_IN")
                else:
                    self._abandon(f"{action} ha fallado")
            elif isinstance(action, tuple):      # ("PICK_SHELF", pos) / ("PICK_RACK", pos) / ("PUT", pos) / ("RESTOCK", pos)
                if success:
                    done = self.intentions.pop(0)
                    if self.network is not None and done.get("task_id") is not None:
                        self._send({"type": "DONE", "from": self.id,
                                           "to": done["target"], "task_id": done["task_id"]})
                else:
                    kind, pos = action
                    if kind == "PICK_SHELF":
                        shelf = self.beliefs["world"].shelves.get(pos)
                        if shelf is not None and not shelf.has_stock():
                            self.intentions.insert(0, {
                                "type": "RESTOCK_SHELF",
                                "target": shelf.product,
                                "amount": 10
                            })
                        else:
                            self._abandon(f"{action} ha fallado")
                    elif kind == "RESTOCK":
                        shelf = self.beliefs["world"].shelves.get(pos)
                        if (shelf is not None and shelf.is_full()
                                and len(self.intentions) >= 3
                                and self.intentions[1]["type"] == "RESTOCK_SHELF"
                                and self.intentions[2]["type"] == "PICK_SHELF"
                                and self.intentions[2]["target"] == pos):
                            # La estantería ya está llena: entregamos directamente el producto que ya llevamos
                            del self.intentions[:3]
                        else:
                            self._abandon(f"{action} ha fallado")
                    else:
                        self._abandon(f"{action} ha fallado")
        elif success and action in DELTAS:       # me movió la reactiva: la ruta ya no vale porque se calculó desde la posición anterior
            if self.intentions and self.intentions[0]["type"] == "GO_TO":
                self.intentions[0]["path"] = None

        self.update_intentions(adopt=False)                 # prepara el siguiente tick

    def done(self):
        return not self.intentions and not self.desires

    def _consume_battery(self, amount, reason):
        was_alive = self.battery > 0
        self.battery -= amount
        self.notify("BATTERY_CONSUMED", agent_id=self.id, amount=amount, reason=reason)
        if was_alive and self.battery <= 0:
            self.notify("AGENT_DIED", agent_id=self.id, battery=round(self.battery, 2), reason=reason)
    # ------------------------------------------------------------------
    # Creencias
    # ------------------------------------------------------------------
    def perceive(self, percept):
        self.beliefs["position"] = percept["position"]
        self.beliefs["others"] = percept["others"]
        self.beliefs["carrying"] = percept["carrying"]

    # ------------------------------------------------------------------
    # Capa reactiva:
    # ------------------------------------------------------------------
    def react(self):
        """Reglas de comportamiento reactivo. Devuelve acción o None."""
        # Regla: no moverse si la batería está agotada
        if self.battery <= 0:
            return "WAIT"
        # Regla: no entrar en una celda ocupada por otro agente (simula sensor de proximidad)
        if self._next_cell() in self.beliefs["others"].values():
            self._register_block()
            return "WAIT"                        # la intención se conserva
        
        # Regla: si la batería está baja y no lleva un objeto en la mano, abandona la misión actual y va a cargar
        if (not self.charging
                and not self._is_charging_flow()
                and self.battery < LOW_BATTERY_THRESHOLD
                and self.beliefs["carrying"] is None):
            if self.intentions:
                self._abandon("batería baja")

            self.desires.insert(0, {"type": "CHARGE"})
            self.idle_ticks = 0
            if self.team is not None:
                if self.network is not None:
                    self._send({"type": "LEAVE", "from": self.id, "to": self.team})
                self.team = None
            return None

        # Regla: si está completamente libre se va al cargador, carga y se queda allí hasta tener nueva tarea
        if self._is_free() and not self.intentions and not self.desires:
            self.idle_ticks += 1
        else:
            self.idle_ticks = 0
        
        if self.idle_ticks >= IDLE_TICKS_CHARGE_THRESHOLD:
            self.idle_ticks = 0
            world = self.beliefs["world"]
            at_charger = self.beliefs["position"] in world.chargers

            if not at_charger or self.battery < 100:
                self.desires.append({"type": "CHARGE"})
        return None

    def _is_charging_flow(self):
        """Devuelve True si el agente está en medio de un flujo de carga (intenciones CHARGE, PLUG_IN o UNPLUG)."""
        return (
            any(d["type"] == "CHARGE" for d in self.desires)
            or any(i["type"] in ("CHARGE", "PLUG_IN", "UNPLUG") for i in self.intentions)
        )

    def _next_cell(self):
        """Celda a la que me llevaría el plan este tick (sin efectos secundarios)."""
        if self.intentions and self.intentions[0]["type"] == "GO_TO":
            return self.intentions[0]["path"][0]
        return None

    def _register_block(self):
        """Incrementa el contador de ticks bloqueado por otro agente y replanifica si se supera el límite."""
        self.blocked_ticks += 1
        next_cell = self._next_cell()
        blocker_id = next(
            (aid for aid, pos in self.beliefs["others"].items() if pos == next_cell),
            None,
        )
        # Rompe simetría: el agente con mayor id cede primero; el otro espera un poco más antes de replanificar
        limit = WAITING_TICKS if (blocker_id is None or self.id > blocker_id) else WAITING_TICKS + 3
        # Si se supera el límite de ticks bloqueado, replanifica la ruta evitando al agente bloqueador
        if self.blocked_ticks >= limit:
            self._replan()
        self.notify("AGENT_BLOCKED", agent_id=self.id, blocked_ticks=self.blocked_ticks)

    # ------------------------------------------------------------------
    # Capa deliberativa
    # ------------------------------------------------------------------
    def update_intentions(self, adopt=True):
        """
        Adopta deseos, expande FETCH, planifica rutas y descarta intenciones
        cumplidas. Al terminar, intentions[0] es una intención lista para actuar
        (GO_TO con ruta no vacía, PICK_SHELF, PICK_RACK, PUT o RESTOCK), o no queda ninguna.

        adopt: si True, adopta un deseo si no hay intenciones; si False, no adopta deseos
        """
        while True:
            # Si no hay intenciones, adopta un deseo (si hay) y vuelve a evaluar
            if not self.intentions:
                if not adopt or not self.desires:
                    return
                self._adopt(self.desires.pop(0))     # deseo -> intenciones
                continue

            current = self.intentions[0]
            kind = current["type"]

            # Si la intención es FETCH, expándela en pasos concretos (GO_TO, PICK_SHELF, GO_TO, PUT) y vuelve a evaluar
            if kind == "FETCH":
                self.intentions[0:1] = self._expand_fetch(current)

            # Si la intención es CHARGE, expándela en pasos concretos (GO_TO, PLUG_IN, UNPLUG)
            elif kind == "CHARGE":
                expanded = self._expand_charge()
                if expanded is None:
                    return  # todos los cargadores ocupados: esperar al siguiente tick
                self.intentions[0:1] = expanded

            # Si la intención es GO_TO, planifica la ruta si no la tiene ya. Si ya llegó, descarta la intención y vuelve a evaluar
            elif kind == "GO_TO":
                if current["path"] is None:          # ruta perezosa: desde donde estoy
                    current["path"] = self._plan_path(
                        current["target"],
                        exact=current.get("exact", False)
                    )
                    # Si no hay ruta, abandona la intención y vuelve a evaluar
                    if current["path"] is None:
                        self._abandon(f"no hay ruta a {current['target']}")
                        continue
                # Si la ruta está vacía, ya llegó: descarta la intención y vuelve a evaluar
                if not current["path"]:              # ya he llegado
                    self.intentions.pop(0)
                    continue
                return

            # Si la intención es RESTOCK_SHELF, se expande en pasos concretos (GO_TO, PICK_RACK, GO_TO, RESTOCK) y vuelve a evaluar
            elif kind == "RESTOCK_SHELF":
                shelf_pos = self.beliefs["shelf_product_locations"].get(current["target"])
                shelf = self.beliefs["world"].shelves.get(shelf_pos)
                
                # Si ya llegó al objetivo (ej. 10) o no existe, termina la misión
                if shelf is None or shelf.quantity >= current["amount"]:
                    self.intentions.pop(0)
                    continue
                
                # Planifica solo 1 viaje (ida al rack -> coger -> ida a estantería -> dejar)
                # Mantiene RESTOCK_SHELF en intentions[4] para evaluar la siguiente unidad al terminar
                rack_pos = self.beliefs["rack_product_locations"].get(current["target"])
                if rack_pos is None:
                    self._abandon(f"no hay rack con {current['target']}")
                    continue

                unit_plan = [
                    {"type": "GO_TO", "target": rack_pos, "path": None},
                    {"type": "PICK_RACK", "target": (rack_pos, current["target"])},
                    {"type": "GO_TO", "target": shelf_pos, "path": None},
                    {"type": "RESTOCK", "target": shelf_pos}
                ]
                self.intentions[0:0] = unit_plan # Inserta el viaje ANTES de RESTOCK_SHELF
            
            # Si la intención es PICK_SHELF, PICK_RACK, PUT o RESTOCK, no hace nada: la acción se ejecuta en deliberate()
            elif kind in ("PICK_SHELF", "PICK_RACK", "PUT", "RESTOCK", "PLUG_IN", "UNPLUG"):
                return

            else:
                raise ValueError(f"Intención desconocida: {current}")

    def deliberate(self):
        """Acción que propone la intención actual."""
        self.update_intentions(adopt=True)                  # Adopta deseos, expande intenciones, planifica rutas y descarta intenciones cumplidas
        if not self.intentions:
            return "WAIT"
        current = self.intentions[0]
        if current["type"] == "GO_TO":
            x, y = self.beliefs["position"]
            nx, ny = current["path"][0]
            return NAMES[(nx - x, ny - y)]                  # Devuelve la dirección a la que se mueve el agente este tick
        if current["type"] in ("PLUG_IN", "UNPLUG", "CHARGE"):
            return "WAIT" if current["type"] == "CHARGE" else current["type"]
        return (current["type"], current["target"])         # Si la intención es PICK_SHELF, PICK_RACK, PUT o RESTOCK, devuelve la acción correspondiente con el objetivo

    def _adopt(self, desire):
        """Convierte un deseo en intenciones concretas. Se llama cuando no hay intenciones y hay deseos."""
        kind = desire["type"]
        if kind == "GO_TO":
            self.intentions.append({"type": "GO_TO", "target": desire["target"], "path": None})
        elif kind == "FULFILL_ORDER":
            # una intención FETCH por cada unidad pedida (capacidad 1)
            self.intentions += [{"type": "FETCH", "product": p, "cart": desire["cart"]}
                                for p, qty in desire["order"].items() for _ in range(qty)]
        elif kind == "CHARGE":
            self.intentions.append({"type": "CHARGE"})
        elif kind == "RESTOCK_SHELF":
            self.intentions.append({"type": "RESTOCK_SHELF", "target": desire["product"], "amount": desire["target_stock"]})
        else:
            raise ValueError(f"Deseo desconocido: {desire}")

    def _expand_charge(self):
        """Elige el cargador libre más cercano y planifica ida, enchufe, carga y desenchufe."""
        world = self.beliefs["world"]
        occupied = set(self.beliefs["others"].values())
        free_chargers = [pos for pos in world.chargers if pos not in occupied]
        if not free_chargers:
            return None

        self._consume_battery(PLAN_BATTERY_COST, "plan_charge")
        pos = self.beliefs["position"]
        path = astar(world, pos, free_chargers)
        if path is None:
            return None

        target = path[-1] if path else pos  # si path == [], ya está encima del cargador
        return [
            {"type": "GO_TO", "target": target, "exact": True, "path": path},
            {"type": "PLUG_IN"},
            {"type": "UNPLUG"},
        ]

    def _expand_fetch(self, fetch):
        """FETCH(producto) -> ir a la estantería, coger, ir al carro, depositar."""
        shelf = self.beliefs["shelf_product_locations"].get(fetch["product"])
        if shelf is None:
            self._abandon(f"no hay estantería con {fetch['product']}")
            return []
        cart = fetch["cart"]
        return [{"type": "GO_TO", "target": shelf, "path": None},
                {"type": "PICK_SHELF", "target": shelf},
                {"type": "GO_TO", "target": cart, "path": None},
                {"type": "PUT", "target": cart, "task_id": fetch.get("task_id")}]

    def _abandon(self, reason):
        """Abandona la intención actual y notifica al manager si es necesario."""
        if self.network is not None:                 # Avisa a los managers de las tareas perdidas
            for i in self.intentions:
                if i["type"] in ("FETCH", "PUT") and i.get("task_id") is not None:
                    cart = i["cart"] if i["type"] == "FETCH" else i["target"]
                    self._send({"type": "FAIL", "from": self.id, "to": cart,
                                   "task_id": i["task_id"]})
        self.intentions.clear()
        self.notify("PLAN_ABANDONED", agent_id=self.id, reason=reason)

    def _plan_path(self, target, blocked=frozenset(), exact=False):
        """
        Devuelve la ruta a target (lista de celdas) o None si no hay ruta.
        Si exact es True, el objetivo es la celda target; si es False, el 
        objetivo es cualquiera de las celdas de suelo adyacentes a target
        (para interactuar con él).
        """
        self._consume_battery(PLAN_BATTERY_COST, "plan_path")
        world = self.beliefs["world"]
        goals = [target] if exact else adjacent_floor(world, target)
        return astar(world, self.beliefs["position"], goals, blocked=blocked)

    def _path_cost(self, target):
        """Pasos hasta una celda de suelo adyacente a target (None si no hay ruta)."""
        if target is None:
            return None
        path = self._plan_path(target)
        return None if path is None else len(path)

    def _replan(self):
            """Bloqueo persistente: nueva ruta evitando a los agentes cercanos."""
            self.blocked_ticks = 0
            current = self.intentions[0]
            target = current["target"]
            exact = current.get("exact", False)
            blocked = set(self.beliefs["others"].values())
            path = self._plan_path(target, blocked=blocked, exact=exact)
            if path is not None:
                current["path"] = path
            elif exact and target in blocked:
                # Otro agente ocupó ese cargador antes de llegar: reelegir otro
                self.intentions[0:3] = [{"type": "CHARGE"}]
            else:
                # Sin ruta alternativa: apartarse a una celda libre adyacente para romper deadlocks
                side_cell = self._find_sidestep(blocked)
                if side_cell is not None:
                    current["path"] = None
                    self.intentions.insert(
                        0, {"type": "GO_TO", "target": side_cell, "exact": True, "path": [side_cell]}
                    )

    def _find_sidestep(self, blocked):
        """Devuelve una celda de suelo adyacente a la posición actual que no esté bloqueada por otro agente."""
        world = self.beliefs["world"]
        x, y = self.beliefs["position"]
        next_cell = self._next_cell()
        candidates = []
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if (0 <= nx < world.width and 0 <= ny < world.height
                    and world.get_cell(nx, ny) in ("F", "W", "B")
                    and (nx, ny) not in blocked
                    and (nx, ny) != next_cell):
                candidates.append((nx, ny))
        return random.choice(candidates) if candidates else None

    # ------------------------------------------------------------------
    # Capa social
    # ------------------------------------------------------------------
    def social(self):
        """Procesa mensajes recibidos y envía respuestas según el protocolo de comunicación."""
        if self.network is None:
            return
        msgs = self.network.receive(self.id)
        for m in msgs:                                   # 1. mi manager me libera
            if m["type"] == "RELEASE" and m["from"] == self.team:
                self.team = None
        self._resolve_enrollments([m for m in msgs if m["type"] == "ENROLL"])   # 2. equipo
        for m in msgs:                                   # 3. el resto
            if m["type"] == "RECRUIT":
                self._offer(m)
            elif m["type"] == "CFP":
                self._bid(m)
            elif m["type"] == "ACCEPT" and m["from"] == self.team:
                self.intentions.append({"type": "FETCH", "product": m["product"],
                                        "cart": m["from"], "task_id": m["task_id"]})
        self.update_intentions(adopt=False)              # tocar intenciones => plan listo

    def _send(self, msg):
        """Envía un mensaje a otro agente o manager, consumiendo batería."""
        self._consume_battery(MESSAGE_BATTERY_COST, "message")
        self.network.send(msg)

    def _is_free(self):
        """
        Devuelve True si el agente no tiene equipo, no tiene intenciones ni deseos,
        no lleva nada en la mano y le alcanza la batería para actuar.
        """
        return (
            self.team is None
            and self.done()
            and self.beliefs["carrying"] is None
            and self.battery >= LOW_BATTERY_THRESHOLD
            and not self.charging
        )

    def _offer(self, recruit):
        """Nivel 1: respondo al reclutamiento si estoy libre (coste = pasos al carro)."""
        cost = self._path_cost(recruit["from"]) if self._is_free() else None
        if cost is not None:
            self._offers[recruit["from"]] = cost
            self._send({"type": "OFFER", "from": self.id, "to": recruit["from"], "cost": cost})

    def _resolve_enrollments(self, enrolls):
        """Si varios managers me reclutan a la vez y estoy libre, elijo el más cercano y rechazo al resto."""
        if not enrolls:
            return
        chosen = None
        if self._is_free():
            chosen = min(enrolls, key=lambda m: (self._offers.get(m["from"], float("inf")),
                                                 m["from"]))
            self.team = chosen["from"]
        for m in enrolls:
            if m is not chosen:
                self._send({"type": "DECLINE", "from": self.id, "to": m["from"]})

    def _bid(self, cfp):
        """Nivel 2: solo puja el equipo del manager, y solo si no tiene tarea ni lleva un producto y le alcanza la batería."""
        if (cfp["from"] != self.team
                or not self.done()
                or self.beliefs["carrying"] is not None
                or self.battery < LOW_BATTERY_THRESHOLD
                or self.charging):
            return

        world = self.beliefs["world"]
        cart = cfp["from"]
        chargers = list(world.chargers) if world is not None else []
        safety_margin = SAFETY_BATTERY_MARGIN

        bids = {}
        cost_cache = {}
        skipped_by_battery = False          # Si no hay suficiente batería para ninguna tarea, se va a cargar y abandona la subasta
        for task_id, product in cfp["tasks"].items():
            if product not in cost_cache:
                shelf = self.beliefs["shelf_product_locations"].get(product)
                cost_to_shelf = self._path_cost(shelf)
                if cost_to_shelf is None:
                    cost_cache[product] = None
                else:
                    shelf_to_cart = abs(shelf[0] - cart[0]) + abs(shelf[1] - cart[1])
                    cart_to_charger = (
                        min(abs(cart[0] - cx) + abs(cart[1] - cy) for cx, cy in chargers)
                        if chargers else 0
                    )
                    # Calcula el coste de batería total del viaje: ida a estantería, ida a carro, ida a cargador, más costes fijos de planificación y mensajes
                    trip_battery = (
                        (cost_to_shelf + shelf_to_cart + cart_to_charger) * STEP_BATTERY_COST
                        + 2 * PLAN_BATTERY_COST
                        + MESSAGE_BATTERY_COST
                    )
                    cost_cache[product] = (cost_to_shelf, trip_battery)

            entry = cost_cache[product]
            if entry is not None:
                cost_to_shelf, trip_battery = entry
                if self.battery - trip_battery >= safety_margin:
                    bids[task_id] = cost_to_shelf
                else:
                    skipped_by_battery = True

        if bids and self.battery - MESSAGE_BATTERY_COST >= LOW_BATTERY_THRESHOLD:
            self._send({"type": "PROPOSE", "from": self.id, "to": cfp["from"], "bids": bids})
        elif skipped_by_battery and self.battery >= LOW_BATTERY_THRESHOLD:
            self.desires.insert(0, {"type": "CHARGE"})
            self._send({"type": "LEAVE", "from": self.id, "to": self.team})
            self.team = None