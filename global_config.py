# Agent battery consumption parameters

MESSAGE_BATTERY_COST = 0.01
STEP_BATTERY_COST = 0.1
PLAN_BATTERY_COST = 0.05
CHARGE_RATE = 5  # Battery charge rate per tick when plugged in
LOW_BATTERY_THRESHOLD = 25  # Battery level below which the agent seeks charging

# Other agent parameters

MAX_BLOCKED_TICKS = 3  # Ticks que espera el agente bloqueado antes de replanificar
IDLE_RESTOCK_THRESHOLD = 3  # Umbral de stock bajo para activar reposición cuando el agente está libre
IDLE_TICKS_RESTOCK_THRESHOLD = 10  # Cantidad de ticks que el agente debe estar ocioso antes de activar la reposición

# Shelf parameters

MAX_STOCK_PER_SHELF = 10  # Maximum stock per shelf

# Experiment parameters

MAX_TICKS = 10000  # Maximum number of ticks for the simulation
AGENTS_LIST = [1, 2, 3, 4, 5, 6]
NUM_SEEDS = 30