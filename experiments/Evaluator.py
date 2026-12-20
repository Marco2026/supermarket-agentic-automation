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
    raw = batch_result.get("raw", [])
    deaths_in_seeds = [(r.get("seed"), r.get("dead_agents", [])) for r in raw if r.get("total_deaths", 0) > 0]
    if deaths_in_seeds:
        details = ", ".join(f"seed={s} ({len(d)})" for s, d in deaths_in_seeds)
        print(f"  [!] Semillas con agentes sin batería: {len(deaths_in_seeds)}/{len(raw)} -> {details}")


def _format_value(val: float) -> str:
    """Formatea un valor numérico para mostrarlo en el gráfico."""
    if val != 0 and abs(val) < 1:
        return f"{val:.3f}"
    if abs(val) >= 100:
        return f"{val:,.0f}"
    return f"{val:.1f}"


def build_result_path(
    scenario_name: str,
    param_key: str,
    x_values: list | None,
    metric_key: str,
    n_seeds: int,
    max_ticks: int = MAX_TICKS,
    results_dir: str = "experiments/results",
) -> Path:
    """
    Construye una ruta de archivo para guardar los resultados del experimento.
    
    Args:
        scenario_name: Nombre del escenario (ej. "scenario_1").
        param_key: Nombre del parámetro que varía (ej. "num_agents").
        x_values: Lista de valores del parámetro (ej. [1, 2, 3, 4]).
        metric_key: Nombre de la métrica a graficar (ej. "orders_completed").
        n_seeds: Número de semillas utilizadas en el experimento.
        max_ticks: Número máximo de ticks simulados.
        results_dir: Carpeta base donde se guardarán los resultados.
    
    Returns:
        Ruta completa del archivo de resultados (Path).
    """
    x_clean = param_key.replace("_", "")
    y_clean = metric_key.replace("_", "")
    if x_values:
        x_val = str(x_values[0]) if len(x_values) == 1 else f"{x_values[0]}-{x_values[-1]}"
        x_part = f"x_{x_clean}_{x_val}"
    else:
        x_part = f"x_{x_clean}"
    filename = f"{scenario_name}_{x_part}_y_{y_clean}_t_{max_ticks}_s_{n_seeds}.png"
    return Path(results_dir) / filename


def _finalize_plot(
        fig,
        ax,
        xlabel: str,
        ylabel: str,
        title: str,
        save_path: str | Path | None,
        show: bool,
        standalone: bool
):
    """
    Ajusta el estilo del gráfico y lo guarda/muestra según los parámetros.

    Args:
        fig: Figura de matplotlib.
        ax: Eje de matplotlib.
        xlabel: Etiqueta del eje X.
        ylabel: Etiqueta del eje Y.
        title: Título del gráfico.
        save_path: Ruta para guardar la figura (si None, no se guarda).
        show: Si es True, se muestra la figura (si ax es None).
        standalone: Si es True, se asume que el gráfico es independiente y se ajusta el layout.
    """
    # Ajustes estéticos del gráfico
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#334155", labelsize=9.5)
    ax.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")
    ax.set_axisbelow(True)
    ax.margins(0.15)

    # Ajusta etiquetas y título del gráfico
    ax.set_xlabel(xlabel, fontsize=10.5, color="#1E293B", labelpad=8)
    ax.set_ylabel(ylabel, fontsize=10.5, color="#1E293B", labelpad=8)
    ax.set_title(title, fontsize=12, fontweight="bold", color="#0F172A", pad=12, loc="center")
    ax.legend(frameon=False, fontsize=9, loc="best")

    # Guarda o muestra la figura según los parámetros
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
    """
    Grafica media ± desviación típica de `metric_key` frente a `param_key`.
    
    Args:
        batch_results: Lista de resultados de lotes (cada uno con 'params', 'raw', 'stats').
        param_key: Nombre del parámetro que varía (eje X).
        metric_key: Nombre de la métrica a graficar (eje Y).
        ylabel: Etiqueta del eje Y (si None, se usa metric_key).
        title: Título del gráfico (si None, se genera automáticamente).
        xlabel: Etiqueta del eje X (si None, se usa param_key).
        ax: Eje de matplotlib para dibujar (si None, se crea uno nuevo).
        color: Color de la línea y puntos.
        show_seeds: Si es True, se muestran los puntos individuales de cada semilla.
        save_path: Ruta para guardar la figura (si None, no se guarda).
        show: Si es True, se muestra la figura (si ax es None).
    """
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

    ax.set_xticks(x)
    label_y = ylabel or metric_key
    label_x = xlabel or param_key.replace("_", " ").capitalize()
    _finalize_plot(
        fig, ax,
        xlabel=label_x,
        ylabel=label_y,
        title=title or f"{label_y} (media ± σ, {n_seeds} semillas)",
        save_path=save_path,
        show=show,
        standalone=standalone,
    )


def plot_metric_vs_metric(
    batch_results: list[dict],
    x_metric_key: str,
    y_metric_key: str,
    param_key: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    title: str | None = None,
    ax=None,
    color: str = "#2563EB",
    show_seeds: bool = True,
    save_path: str | Path | None = None,
    show: bool = True,
):
    """
    Grafica la relación entre dos métricas (medias ± σ en ambos ejes).
    
    Args:
        batch_results: Lista de resultados de lotes (cada uno con 'params', 'raw', 'stats').
        x_metric_key: Nombre de la métrica para el eje X.
        y_metric_key: Nombre de la métrica para el eje Y.
        param_key: Nombre del parámetro que varía (para anotaciones de puntos).
        xlabel: Etiqueta del eje X (si None, se usa x_metric_key).
        ylabel: Etiqueta del eje Y (si None, se usa y_metric_key).
        title: Título del gráfico (si None, se genera automáticamente).
        ax: Eje de matplotlib para dibujar (si None, se crea uno nuevo).
        color: Color de la línea y puntos.
        show_seeds: Si es True, se muestran los puntos individuales de cada semilla.
        save_path: Ruta para guardar la figura (si None, no se guarda).
        show: Si es True, se muestra la figura (si ax es None).
    """
    # Extrae medias y desviaciones típicas de las métricas para cada lote
    x_means = [b["stats"][x_metric_key][0] for b in batch_results]
    x_stds = [b["stats"][x_metric_key][1] for b in batch_results]
    y_means = [b["stats"][y_metric_key][0] for b in batch_results]
    y_stds = [b["stats"][y_metric_key][1] for b in batch_results]
    n_seeds = len(batch_results[0]["raw"]) if batch_results else 0

    # Configuración del gráfico
    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(8.5, 5), dpi=120)
    else:
        fig = ax.figure

    # Banda ± desviación típica en ambos ejes
    if show_seeds:
        for b in batch_results:
            xs = [r[x_metric_key] for r in b["raw"] if x_metric_key in r and y_metric_key in r]
            ys = [r[y_metric_key] for r in b["raw"] if x_metric_key in r and y_metric_key in r]
            ax.scatter(xs, ys, color=color, alpha=0.22, s=20, zorder=2)

    # Línea principal con marcadores con borde blanco y barras de error
    ax.errorbar(
        x_means, y_means, xerr=x_stds, yerr=y_stds,
        fmt="none", ecolor=color, elinewidth=1.2, capsize=3, alpha=0.45, zorder=3, label="± 1σ",
    )
    ax.plot(
        x_means, y_means,
        color=color, linewidth=2.2, marker="o", markersize=7.5,
        markerfacecolor=color, markeredgecolor="white", markeredgewidth=1.5,
        zorder=4, label="Media",
    )

    # Añade anotaciones con los valores de los parámetros
    if param_key:
        for b, xm, ym in zip(batch_results, x_means, y_means):
            ax.annotate(
                f"{b['params'][param_key]} ag.",
                (xm, ym),
                textcoords="offset points",
                xytext=(6, 7),
                ha="left",
                fontsize=8.5,
                fontweight="semibold",
                color="#1E293B",
            )

    # Ajusta etiquetas y título del gráfico
    label_x = xlabel or x_metric_key
    label_y = ylabel or y_metric_key
    _finalize_plot(
        fig, ax,
        xlabel=label_x,
        ylabel=label_y,
        title=title or f"{label_y} vs {label_x} (media ± σ, {n_seeds} semillas)",
        save_path=save_path,
        show=show,
        standalone=standalone,
    )