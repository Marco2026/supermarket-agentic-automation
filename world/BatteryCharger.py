class BatteryCharger:
    def __init__(self, id):
        """Representa un cargador de baterías en el mundo."""
        self.id = id            # Identificador único del cargador
        self.occupied_by = None # ID del agente que está conectado al cargador (None si no hay ningún agente conectado). Utilizado para simular el sensor de proximidad del agente.

    def plug_in(self, agent_id):
        """
        Intenta conectar un agente al cargador.
        Devuelve True si la conexión fue exitosa, False si el cargador ya está ocupado por otro agente.
        """
        if self.occupied_by not in (None, agent_id):
            return False                 # ocupado por otro
        self.occupied_by = agent_id
        return True

    def unplug(self, agent_id):
        """
        Desconecta un agente del cargador.
        Devuelve True si la desconexión fue exitosa, False si el agente no está conectado al cargador.
        """
        if self.occupied_by == agent_id:
            self.occupied_by = None