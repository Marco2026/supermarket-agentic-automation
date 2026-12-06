class BatteryCharger:
    def __init__(self, id):
        self.id = id
        self.occupied_by = None  # ID of the agent currently charging

    def plug_in(self, agent_id):
        if self.occupied_by not in (None, agent_id):
            return False                 # ocupado por otro
        self.occupied_by = agent_id
        return True

    def unplug(self, agent_id):
        if self.occupied_by == agent_id:
            self.occupied_by = None