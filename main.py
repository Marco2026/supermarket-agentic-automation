from experiments.Experiment import Experiment
from experiments.Evaluator import run_batch, print_summary, plot_metric_by_param


METRICS_TO_SHOW = [
    "orders_completed",
    "orders_completed_per_tick",
    "total_messages",
]

NUM_SEEDS = 10


# Lanza NUM_SEEDS semillas para 1, 2, 3, 4, 5 y 6 agentes
results_by_agents = []
for n_agents in [1, 2, 3, 4, 5, 6]:
    batch = run_batch(Experiment.scenario_3, seeds=range(NUM_SEEDS), num_agents=n_agents)
    print_summary(batch, metrics=METRICS_TO_SHOW)
    results_by_agents.append(batch)

# Gráficas de resultados medios ± desviación típica
plot_metric_by_param(results_by_agents, "num_agents", "orders_completed", ylabel="Pedidos completados")
plot_metric_by_param(results_by_agents, "num_agents", "orders_completed_per_tick", ylabel="Ticks medios por pedido")
plot_metric_by_param(results_by_agents, "num_agents", "total_messages", ylabel="Mensajes totales")
plot_metric_by_param(results_by_agents, "num_agents", "total_battery_consumed", ylabel="Batería consumida total")
plot_metric_by_param(results_by_agents, "num_agents", "total_blocks", ylabel="Bloqueos totales")