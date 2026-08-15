from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import json

import pyvista as pv


def extract_meshes(dataset):
    """Recursively extract all usable meshes."""

    meshes = []

    if dataset is None:
        return meshes

    if isinstance(dataset, pv.MultiBlock):
        for block in dataset:
            meshes.extend(extract_meshes(block))

        return meshes

    if hasattr(dataset, "n_points") and dataset.n_points > 0:
        meshes.append(dataset)

    return meshes


def load_info(path: Path):
    """Load optional info.json next to the model."""

    info_path = path.parent / "info.json"

    if not info_path.exists():
        return {}

    with open(info_path, "r", encoding="utf-8") as file:
        content = file.read().strip()

    if not content:
        return {}

    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        print(f"  Warning: could not parse {info_path} ({exc}); ignoring")
        return {}


def apply_scale(mesh, scale):
    """Actually scale the mesh geometry."""

    if scale == 1.0:
        return mesh

    mesh.scale(
        (scale, scale, scale),
        inplace=True,
    )

    return mesh


def apply_rotation(mesh, rotation_x, rotation_y, rotation_z, pivot):
    """Rotate the mesh around a shared pivot, in degrees per axis.

    Applied in X, then Y, then Z order. rotation_z alone only changes
    heading (yaw) - it can't tip a model from "standing" to "lying
    flat". A model that's standing on end after only a Z rotation
    usually needs an X or Y rotation too (often a sign of a Y-up vs
    Z-up mismatch between how the model was authored and this scene).
    """

    # PyVista's rotate_x/y/z pivot around the global origin (0, 0, 0)
    # by default, not the mesh's own center. If the mesh isn't centered
    # at the origin, that swings it away instead of spinning it in
    # place. When a model is made of several components, they all need
    # to rotate around the *same* pivot (the whole assembly's center)
    # or they fly apart relative to each other.
    if rotation_x != 0.0:
        mesh.rotate_x(rotation_x, point=pivot, inplace=True)

    if rotation_y != 0.0:
        mesh.rotate_y(rotation_y, point=pivot, inplace=True)

    if rotation_z != 0.0:
        mesh.rotate_z(rotation_z, point=pivot, inplace=True)

    return mesh


def load_model(
    path: Path,
    rotation_x: float = 0.0,
    rotation_y: float = 0.0,
    rotation_z: float = 0.0,
):
    """Load and prepare a 3D model.

    Returns both the merged/combined mesh (used for placement and the
    thermal overlay) and the individual mesh components with their
    native colors/textures intact (used for the plain "skin" view),
    kept in the same coordinate space so both line up.
    """

    if not path.exists():
        raise FileNotFoundError(
            f"Model not found: {path}"
        )

    print(f"Loading: {path}")

    model = pv.read(path)

    raw_components = extract_meshes(model)

    if not raw_components:
        raise ValueError(
            f"No usable geometry found in {path}"
        )

    print(
        f"  Found {len(raw_components)} mesh component(s)"
    )

    # Read model metadata.
    info = load_info(path)

    # Explicit scale from info.json.
    scale = info.get("scale", 1.0)

    has_rotation = (
        rotation_x != 0.0
        or rotation_y != 0.0
        or rotation_z != 0.0
    )

    print(f"  Scale factor: {scale}")
    if has_rotation:
        print(
            f"  Rotation: x={rotation_x}°, "
            f"y={rotation_y}°, z={rotation_z}°"
        )

    # Scale each component first (scaling about the origin keeps the
    # assembly intact as long as every component is scaled the same way).
    components = [
        apply_scale(component.copy(), scale)
        for component in raw_components
    ]

    if has_rotation:
        # Find one shared pivot for the whole assembly (post-scale)
        # before rotating any individual component around it.
        scaled_combined = components[0].copy()
        for component in components[1:]:
            scaled_combined = scaled_combined.merge(component)

        pivot = scaled_combined.center

        components = [
            apply_rotation(
                component, rotation_x, rotation_y, rotation_z, pivot
            )
            for component in components
        ]

    combined = components[0].copy()
    for component in components[1:]:
        combined = combined.merge(component)

    print(
        f"  Geometry: "
        f"{combined.n_points:,} points, "
        f"{combined.n_cells:,} cells"
    )

    print(
        f"  Bounds: {combined.bounds}"
    )

    return combined, components


def load_all_models(model_config, max_workers=4):
    """Load all models in parallel."""

    loaded_models = {}

    with ThreadPoolExecutor(
        max_workers=max_workers
    ) as executor:

        futures = {
            executor.submit(
                load_model,
                config["path"],
                config.get("rotation_x", 0.0),
                config.get("rotation_y", 0.0),
                config.get("rotation_z", 0.0),
            ): (model_id, config)
            for model_id, config in model_config.items()
        }

        for future in as_completed(futures):

            model_id, config = futures[future]

            try:
                mesh, components = future.result()

                loaded_models[model_id] = {
                    "name": config["name"],
                    "mesh": mesh,
                    "components": components,
                    "temperature": config["temperature"],
                }

                print(
                    f"Finished: {config['name']}"
                )

            except Exception as exc:

                print(
                    f"FAILED: {config['name']}: {exc}"
                )

    return loaded_models