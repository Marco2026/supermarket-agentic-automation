# Agent battery consumption parameters

MESSAGE_BATTERY_COST = 0.01
STEP_BATTERY_COST = 0.1
PLAN_BATTERY_COST = 0.05
CHARGE_RATE = 5  # Battery charge rate per tick when plugged in
LOW_BATTERY_THRESHOLD = 25  # Battery level below which the agent seeks charging
SAFETY_BATTERY_MARGIN = 5.0  # Battery margin to ensure the agent can reach a charger safely

# Other agent parameters

WAITING_TICKS = 3  # Ticks que espera el agente tras un bloqueo sin replanificar
IDLE_TICKS_CHARGE_THRESHOLD = 10  # Cantidad de ticks que el agente debe estar ocioso antes de ir al cargador a esperar

# Shelf parameters

MAX_STOCK_PER_SHELF = 10  # Maximum stock per shelf

# Experiment parameters

MAX_TICKS = 10000  # Maximum number of ticks for the simulation
AGENTS_LIST = [1, 2, 3, 4, 5, 6]
NUM_SEEDS = 30
MAX_TEAM_SIZE = 4  # Maximum number of agents that can be recruited by a manager