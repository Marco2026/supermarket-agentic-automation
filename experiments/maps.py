import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


COLORS = {
    "F": "snow",
    "S": "sienna",
    "C": "cornflowerblue",
    "W": "lightgray",
    "B": "greenyellow",
    "R": "dimgray",
}

MAP_1 = """
WBWBWBWWWWWRRRRNNNNN
WWWWWWWWWWWWWWWRNNNN
WBWBWBWWWWWWWWWRNNNN
WWWWWWWWWWWRRRRNNNNN
NNNNNNNNNFFNNNNNNNNN
SFFFFFFFFFFFFFFFFFFS
SFFFFFFFFFFFFFFFFFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
SFFSSFFSSFFSSFFSSFFS
FFFFFFFFFFFFFFFFFFFF
FFFCFFFCFFFFCFFFCFFF
FFFFFFFFFFFFFFFFFFFF
"""
MAP_2 = """
NSSSSSSFFFFFFFFSNNNNNN
SFFFFFFFCFFCFFFSNNNNNN
SFFFFFFFFFFFFFFSNNNNNN
SFFSFFSFFSFFSFFSNNNNNN
SFFSFFSFFSFFSFFSNNNNNN
SFFSFFSFFSFFSFFFSSNNNN
SFFSFFSFFSFFSFFFFFSNNN
SFFFFFFFFFFFFFFFFFSNNN
SFFFFFFFFFFFFFFFFFSNNN
SFFSSSSSSSSSFFFFSSNNNN
NFFNNNNNNNNNFFFSNNNNNN
WWWWWWWRNNNNFFFSNNNNNN
WBWBWWWRNNNNFFFSNNNNNN
WWWWWWWRNNNNFFFSNNNNNN
WBWBWWWRNNNNFFFSNNNNNN
WWWWWWWRNNNNFFFSNNNNNN
WBWBWWWRNNNNFFFSNNNNNN
WWWWWWWRNSSFFFFFSSSSSN
NNNNNNNNSFFFFFFFFFFFFS
NNNNNNNNSFFCFFCFFFFFFS
NNNNNNNNSFFFFFFFFFFFFS
NNNNNNNNSFFFFFFFFFFFFS
"""

MAP_3 = """
NSSSSSSSSNNNNNNNNNNNSFFFFFFFFS
SFFFFFFFFSNRRRRRRRRNSFFCFFCFFS
SFFFFFFFFSNWWWWWWWWNSFFFFFFFFS
SFFSFFSFFSNWWBWBWBWNSFFFFFFFFS
SFFSFFSFFSNWWWWWWWWNSFFSFFSFFS
SFFSFFSFFSNWBWBWBWWNSFFSFFSFFS
SFFSFFSFFSNWWWWWWWWNSFFSFFSFFS
SFFSFFSFFSNNNNWWNNNNSFFSFFSFFS
FFFFFFFFFSSSSSFFSSSSSFFSFFSFFS
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFS
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFS
FFCFFFFFFSSSSSSSSSSSSFFSSSSFFS
FFFFFFFFFFFFFFFFFFFFFFFSNNSFFS
FFFFFFFFFFFFFFFFFFFFFFFSNNSFFS
FFCFFFFFFSSSSSSSSSSSSFFSSSSFFS
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFS
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFS
SSSSSSSSSSSSSSSSSSSSSSSSSSSSSN
"""


def obtain_information(map_layout):
    """
    Obtiene información estadística sobre el mapa.

    Args:
        map_layout (str): El diseño del mapa.

    Returns:
        dict: Un diccionario con la información estadística del mapa.
    """
    lines = [line for line in map_layout.splitlines() if line]
    height = len(lines)
    width = len(lines[0])

    information = {key: 0 for key in COLORS.keys()}
    for row in lines:
        for cell in row:
            if cell in information:
                information[cell] += 1

    return {
        "width": width,
        "height": height,
        "num_shelfs": information["S"],
        "num_racks": information["R"],
        "num_carts": information["C"],
        "num_battery_chargers": information["B"],
        "total_walkable_area": information["F"] + information["W"] + information["B"],
        "total_area": information["F"] + information["W"] + information["B"] + information["S"] + information["R"] + information["C"],
    }


def _draw_map(ax, lines, show_labels=False):
    """
    Dibuja el mapa en el eje proporcionado.

    Args:
        ax: El eje de matplotlib donde se dibujará el mapa.
        lines: Lista de cadenas que representan el mapa.
        show_labels: Si es True, se muestran las etiquetas de los tipos de celda.
    """
    height = len(lines)
    width = len(lines[0])
    for y, row in enumerate(lines):
        for x, cell in enumerate(row):
            if cell == "N":
                continue
            ax.add_patch(
                Rectangle(
                    (x, y),
                    1,
                    1,
                    facecolor=COLORS[cell],
                    edgecolor="gray",
                    linewidth=1,
                )
            )
            if show_labels:
                text_color = "white" if cell in ("S", "C", "R") else "black"
                ax.text(
                    x + 0.5,
                    y + 0.5,
                    cell,
                    ha="center",
                    va="center",
                    color=text_color,
                    fontsize=8,
                    fontweight="bold",
                )

    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_aspect("equal")
    ax.axis("off")


def visualize_map(map_layout, mode="default"):
    """
    Visualiza el mapa usando matplotlib.
    
    Args:
        map_layout (str): El diseño del mapa.
        mode (str): El modo de visualización. Puede ser 'default', 'labels' o 'both'.
    """
    if mode not in ("default", "labels", "both"):
        raise ValueError(f"Modo desconocido: {mode!r}. Usa 'default', 'labels' o 'both'.")

    lines = [line for line in map_layout.splitlines() if line]

    if mode == "both":
        fig, (ax_default, ax_labels) = plt.subplots(1, 2, figsize=(14, 6.5))
        _draw_map(ax_default, lines, show_labels=False)
        _draw_map(ax_labels, lines, show_labels=True)
    else:
        fig, ax = plt.subplots(figsize=(7, 6.5))
        _draw_map(ax, lines, show_labels=(mode == "labels"))

    fig.tight_layout()
    plt.show()


if __name__ == "__main__":

    # Obtain information from the maps
    for s, v in obtain_information(MAP_1).items(): print(f"{s}: {v}")
    for s, v in obtain_information(MAP_2).items(): print(f"{s}: {v}")
    for s, v in obtain_information(MAP_3).items(): print(f"{s}: {v}")

    # Visualize the maps
    visualize_map(MAP_1)
    visualize_map(MAP_2)
    visualize_map(MAP_3)

    