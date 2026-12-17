import statistics
import matplotlib.pyplot as plt


def summarize_reports(reports: list[dict]) -> dict[str, tuple[float, float]]:
    """Calcula (media, desviación_típica) automáticamente para todas las métricas numéricas."""
    if not reports:
        return {}

    summary = {}
    numeric_keys = [
        k for k, v in reports[0].items()
        if isinstance(v, (int, float)) and not isinstance(v, bool)
    ]

    for key in numeric_keys:
        values = [r[key] for r in reports]
        mean_val = statistics.mean(values)
        std_val = statistics.pstdev(values) if len(values) > 1 else 0.0
        summary[key] = (mean_val, std_val)

    return summary


def run_batch(experiment_factory, seeds: range = range(10), **factory_kwargs) -> dict:
    """Ejecuta un escenario con varias semillas y devuelve sus estadísticas agregadas."""
    reports = [
        experiment_factory(seed=s, render=False, **factory_kwargs).run()
        for s in seeds
    ]
    return {
        "params": factory_kwargs,
        "raw": reports,
        "stats": summarize_reports(reports),
    }


def print_summary(batch_result: dict, metrics: list[str] | None = None):
    """Imprime de forma limpia las métricas elegidas (o todas si metrics=None)."""
    stats = batch_result["stats"]
    keys = metrics or list(stats.keys())
    print(f"=== Resultados {batch_result['params']} ===")
    for k in keys:
        if k in stats:
            mean_val, std_val = stats[k]
            print(f"  {k}: {mean_val:.2f} ± {std_val:.2f}")


def plot_metric_by_param(
    batch_results: list[dict],
    param_key: str,
    metric_key: str,
    ylabel: str | None = None,
    title: str | None = None,
):
    """Grafica media ± desviación típica de `metric_key` frente a `param_key`."""
    x = [b["params"][param_key] for b in batch_results]
    means = [b["stats"][metric_key][0] for b in batch_results]
    stds = [b["stats"][metric_key][1] for b in batch_results]

    plt.figure(figsize=(8, 5))
    plt.errorbar(x, means, yerr=stds, fmt="-o", capsize=5, linewidth=2)
    plt.xlabel(param_key)
    plt.ylabel(ylabel or metric_key)
    plt.title(title or f"{metric_key} vs {param_key}")
    plt.xticks(x)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()