from config import (
    MODELS,
    TEMPERATURE_MIN,
    TEMPERATURE_MAX,
    COLORMAP,
)

from models import load_all_models
from temperature import constant_temperature

from visualization import (
    create_plotter,
    add_thermal_model,
    create_thermal_toggle,
    enable_object_dragging,
    MISSILE_HEIGHT,
    PLANE_HEIGHT,
)


def get_object_height(model_id):
    """
    Determine how high the model should be above the ground.
    """

    missile_ids = {
        "aim_9",
        "kh_38mt",
        "fateh_110",
        "patriot",
    }

    plane_ids = {
        "su25k",
        "su27m",
    }

    if model_id in missile_ids:
        return MISSILE_HEIGHT

    if model_id in plane_ids:
        return PLANE_HEIGHT

    return 0.0


def main():

    print("Starting M-SIM thermal simulation...")
    print()

    models = load_all_models(MODELS)

    plotter, ground_actor = create_plotter()

    thermal_actors = []
    skin_actors = []
    model_groups = {}

    try:

        for model_id, model in models.items():

            print(
                f"Processing: {model['name']}"
            )

            mesh = model["mesh"]

            temperature = constant_temperature(
                mesh,
                model["temperature"],
            )

            height = get_object_height(
                model_id
            )

            thermal_actor, model_skin_actors = add_thermal_model(
                plotter=plotter,
                mesh=mesh,
                components=model["components"],
                temperatures=temperature,
                temperature_min=TEMPERATURE_MIN,
                temperature_max=TEMPERATURE_MAX,
                colormap=COLORMAP,
                name=model_id,
                height=height,
            )

            thermal_actors.append(thermal_actor)
            skin_actors.extend(model_skin_actors)

            model_groups[model_id] = {
                "name": model["name"],
                "actors": [thermal_actor, *model_skin_actors],
            }

        # F2 switches between plain skin view and thermal overlay;
        # skin view is shown by default
        create_thermal_toggle(
            plotter, thermal_actors, skin_actors, default_visible=False
        )

        # Left-click-drag a model to move it; right-click drops it and
        # prints its position (or, with nothing being dragged,
        # right-click just reports the position of whatever's clicked)
        enable_object_dragging(plotter, ground_actor, model_groups)

        print()
        print("Launching visualization...")

        plotter.show()

    finally:

        plotter.close()

        print("M-SIM closed.")


if __name__ == "__main__":
    main()