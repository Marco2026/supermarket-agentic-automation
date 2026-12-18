import statistics
import matplotlib.pyplot as plt
from pathlib import Path
from global_config import MAX_TICKS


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


def _format_value(val: float) -> str:
    if val != 0 and abs(val) < 1:
        return f"{val:.3f}"
    if abs(val) >= 100:
        return f"{val:,.0f}"
    return f"{val:.1f}"


def build_result_path(
    scenario_name: str,
    param_key: str,
    x_values: list,
    metric_key: str,
    n_seeds: int,
    max_ticks: int = MAX_TICKS,
    results_dir: str = "experiments/results",
) -> Path:
    x_clean = param_key.replace("_", "")
    y_clean = metric_key.replace("_", "")
    x_val = str(x_values[0]) if len(x_values) == 1 else f"{x_values[0]}-{x_values[-1]}"
    filename = f"{scenario_name}_x_{x_clean}_{x_val}_y_{y_clean}_t_{max_ticks}_s_{n_seeds}.png"
    return Path(results_dir) / filename


def plot_metric_by_param(
    batch_results: list[dict],
    param_key: str,
    metric_key: str,
    ylabel: str | None = None,
    title: str | None = None,
    xlabel: str | None = None,
    ax=None,
    color: str = "#2563EB",
    show_seeds: bool = True,
    save_path: str | Path | None = None,
    show: bool = True
):
    """Grafica media ± desviación típica de `metric_key` frente a `param_key`."""
    x = [b["params"][param_key] for b in batch_results]
    means = [b["stats"][metric_key][0] for b in batch_results]
    stds = [b["stats"][metric_key][1] for b in batch_results]
    n_seeds = len(batch_results[0]["raw"]) if batch_results else 0

    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(8.5, 5), dpi=120)
    else:
        fig = ax.figure

    # Banda ± desviación típica
    lower = [m - s for m, s in zip(means, stds)]
    upper = [m + s for m, s in zip(means, stds)]
    ax.fill_between(x, lower, upper, color=color, alpha=0.16, label="± 1σ")

    # Puntos individuales de cada semilla
    if show_seeds:
        for b, xi in zip(batch_results, x):
            ys = [r[metric_key] for r in b["raw"] if metric_key in r]
            ax.scatter([xi] * len(ys), ys, color=color, alpha=0.28, s=22, zorder=2)

    # Línea principal con marcadores con borde blanco
    ax.plot(
        x, means,
        color=color, linewidth=2.4, marker="o", markersize=7.5,
        markerfacecolor=color, markeredgecolor="white", markeredgewidth=1.5,
        zorder=4, label="Media",
    )

    # Etiquetas numéricas sobre cada punto
    for xi, m in zip(x, means):
        ax.annotate(
            _format_value(m),
            (xi, m),
            textcoords="offset points",
            xytext=(0, 9),
            ha="center",
            fontsize=8.5,
            fontweight="semibold",
            color="#1E293B",
        )

    # Estética limpia de ejes y rejilla
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#334155", labelsize=9.5)
    ax.set_xticks(x)
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax.set_axisbelow(True)
    ax.margins(y=0.15)

    label_y = ylabel or metric_key
    label_x = xlabel or param_key.replace("_", " ").capitalize()
    ax.set_xlabel(label_x, fontsize=10.5, color="#1E293B", labelpad=8)
    ax.set_ylabel(label_y, fontsize=10.5, color="#1E293B", labelpad=8)
    ax.set_title(
        title or f"{label_y} (media ± σ, {n_seeds} semillas)",
        fontsize=12, fontweight="bold", color="#0F172A", pad=12, loc="center",
    )
    ax.legend(frameon=False, fontsize=9, loc="best")

    if standalone:
        fig.tight_layout()
        if save_path:
            out = Path(save_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(out, dpi=150, bbox_inches="tight")
        if show:
            plt.show()
        else:
            plt.close(fig)