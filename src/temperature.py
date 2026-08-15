import numpy as np


def constant_temperature(mesh, temperature):
    """
    Assign the same temperature to every point.
    """

    return np.full(
        mesh.n_points,
        temperature,
        dtype=float,
    )


def height_gradient(
    mesh,
    cold_temperature,
    hot_temperature,
):
    """
    Temperature changes according to height.
    """

    z = mesh.points[:, 2]

    z_min = z.min()
    z_max = z.max()

    if z_max == z_min:
        return np.full(
            mesh.n_points,
            cold_temperature,
            dtype=float,
        )

    normalized = (
        (z - z_min)
        / (z_max - z_min)
    )

    return (
        cold_temperature
        + normalized
        * (
            hot_temperature
            - cold_temperature
        )
    )


def radial_gradient(
    mesh,
    center,
    cold_temperature,
    hot_temperature,
):
    """
    Hot in the center and cooler toward the edges.
    """

    center = np.asarray(center)

    distances = np.linalg.norm(
        mesh.points - center,
        axis=1,
    )

    max_distance = distances.max()

    if max_distance == 0:
        return np.full(
            mesh.n_points,
            hot_temperature,
            dtype=float,
        )

    normalized = distances / max_distance

    return (
        hot_temperature
        - normalized
        * (
            hot_temperature
            - cold_temperature
        )
    )