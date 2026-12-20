# Parámetros de gasto de batería en los agentes

MESSAGE_BATTERY_COST = 0.01                 # Coste de batería por enviar un mensaje
STEP_BATTERY_COST = 0.1                     # Coste de batería por cada paso que da el agente
PLAN_BATTERY_COST = 0.05                    # Coste de batería por planificar
CHARGE_RATE = 5                             # Nivel de carga por tick cuando está conectado
LOW_BATTERY_THRESHOLD = 25                  # Nivel de batería por debajo del cual el agente busca cargar
SAFETY_BATTERY_MARGIN = 5.0                 # Margen de batería para asegurar que el agente pueda llegar a un cargador con seguridad

# Otros parámetros de agentes

WAITING_TICKS = 3                           # Ticks que espera el agente tras un bloqueo sin replanificar
IDLE_TICKS_CHARGE_THRESHOLD = 10            # Cantidad de ticks que el agente debe estar ocioso antes de ir al cargador a esperar

# Parámetros de estanterías

MAX_STOCK_PER_SHELF = 10                    # Cantidad máxima de stock que puede tener una estantería

# Parámetros de la simulación

MAX_TICKS = 10000                           # Número máximo de ticks que dura la simulación antes de forzar el final
AGENTS_LIST = [1, 2, 3, 4, 5, 6]            # Lista de cantidades de agentes a evaluar en los experimentos
NUM_SEEDS = 30                              # Número de semillas aleatorias para cada escenario y cantidad de agentes en los experimentos
MAX_TEAM_SIZE = 4                           # Tamaño máximo del equipo de agentes que se pueden formar en los experimentos