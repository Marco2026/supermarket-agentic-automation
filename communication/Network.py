from collections import defaultdict

from experiments.StatsCollector import Observable


class Network(Observable):
    """
    Canal de mensajes síncrono. Lo enviado durante un tick se entrega con
    deliver() al final de ese tick y se lee en el siguiente, así que ningún
    agente se beneficia de su posición en el orden de ejecución.
    """
    def __init__(self):
        super().__init__()
        self._pending = []                  # mensajes enviados durante el tick actual
        self._inboxes = defaultdict(list)   # agent_id -> [msg, ...]
        self.agents = set()                 # ids de agentes registrados
        self.sent = 0                       # métrica: mensajes intercambiados

    def register(self, agent_id):
        """Registra un agente para que pueda recibir mensajes."""
        self.agents.add(agent_id)

    def send(self, msg):
        """msg: dict con al menos "type", "from" y "to"."""
        self._pending.append(msg)
        self.sent += 1
        self.notify("MESSAGE_SENT", msg_type=msg["type"], sender=msg["from"], receiver=msg["to"])

    def broadcast(self, msg):
        """Un mensaje a cada agente registrado (cuenta como un mensaje por destinatario)."""
        for agent_id in sorted(self.agents):
            self.send({**msg, "to": agent_id})

    def deliver(self):
        """Entrega todos los mensajes pendientes a sus destinatarios."""
        for msg in self._pending:
            self._inboxes[msg["to"]].append(msg)
        self._pending.clear()

    def receive(self, receiver_id):
        """
        Devuelve la lista de mensajes recibidos por el agente con id receiver_id
        y vacía su bandeja de entrada.
        """
        msgs, self._inboxes[receiver_id] = self._inboxes[receiver_id], []
        return msgs