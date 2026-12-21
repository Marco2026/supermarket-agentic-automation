from experiments.Experiment import Experiment
from experiments.Evaluator import (
    run_batch,
    print_summary,
    plot_metric_by_param,
    build_result_path,
)
from global_config import MAX_TICKS, AGENTS_LIST, NUM_SEEDS


METRICS_TO_SHOW = {
    "orders_completed": "Pedidos completados",
    "orders_completed_per_tick": "Pedidos por tick",
    "total_messages": "Mensajes totales",
    "total_battery_consumed": "Batería consumida total",
    "battery_per_order": "Batería total entre pedidos completados",
    "total_blocks": "Bloqueos totales",
    "total_deaths": "Muertes por batería",
}


def launch_experiment(num_escenario: int = 1, show: bool = False):
    """Función principal para ejecutar el experimento."""
    print(f"=== Experimento: Evaluación de agentes en el escenario {num_escenario} ===")
    print(f"Semillas por escenario: {NUM_SEEDS}")
    print(f"Métricas a mostrar: {METRICS_TO_SHOW}")

    scenario_name = f"scenario_{num_escenario}"
    experiment_factory = getattr(Experiment, scenario_name)

    # Lanza NUM_SEEDS semillas para 1, 2, 3, 4, 5 y 6 agentes
    results_by_agents = []
    for n_agents in AGENTS_LIST:
        batch = run_batch(experiment_factory, seeds=range(NUM_SEEDS), num_agents=n_agents)
        print_summary(batch, metrics=list(METRICS_TO_SHOW.keys()))
        results_by_agents.append(batch)

    # Gráficas de resultados medios ± desviación típica
    for metric_key, ylabel in METRICS_TO_SHOW.items():
        save_path = build_result_path(
            scenario_name=scenario_name,
            param_key="num_agents",
            x_values=AGENTS_LIST,
            metric_key=metric_key,
            n_seeds=NUM_SEEDS,
            max_ticks=MAX_TICKS,
        )
        plot_metric_by_param(
            results_by_agents,
            "num_agents",
            metric_key,
            title=f"Mapa {num_escenario}: {ylabel} (media ± σ, {NUM_SEEDS} semillas)",
            xlabel="Número de agentes",
            ylabel=ylabel,
            save_path=save_path,
            show=show,
        )


def launch_visual_experiment(num_escenario: int = 1, seed: int = 0, num_agents: int = 3):
    """Función para ejecutar el experimento visual de prueba."""
    print(f"=== Experimento visual: Escenario {num_escenario} ===")
    match num_escenario:
        case 1:
            Experiment.scenario_1(seed=seed, render=True, num_agents=num_agents).run()
        case 2:
            Experiment.scenario_2(seed=seed, render=True, num_agents=num_agents).run()
        case 3:
            Experiment.scenario_3(seed=seed, render=True, num_agents=num_agents).run()

if __name__ == "__main__":
    # Lanzar experimentos de la memoria
    launch_experiment(num_escenario=1)
    launch_experiment(num_escenario=2)
    launch_experiment(num_escenario=3)

    # Lanzar experimento visual de prueba (descomentar la línea)
    # launch_visual_experiment(num_escenario=1, num_agents=4)
