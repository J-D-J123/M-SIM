import vtk
import pyvista as pv

# Scene dimensions in meters
GROUND_SIZE = 1000.0

RUNWAY_LENGTH = 500.0
RUNWAY_WIDTH = 45.0

TAXIWAY_LENGTH = 250.0
TAXIWAY_WIDTH = 15.0

# Object heights
MISSILE_HEIGHT = 1.524    # 5 feet
PLANE_HEIGHT = 30.48      # 100 feet

# Track placement offset along X axis across model loads
CURRENT_X_OFFSET = 0.0
MODEL_GAP = 5.0  # Spacing buffer in meters between models

TEMPERATURE_SCALAR_BAR_TITLE = "Temperature (°C)"


def create_ground():
    """Create the grass-covered ground."""
    return pv.Plane(
        center=(0, 0, 0),
        direction=(0, 0, 1),
        i_size=GROUND_SIZE,
        j_size=GROUND_SIZE,
        i_resolution=1,
        j_resolution=1,
    )


def create_runway():
    """Create the main airport runway."""
    return pv.Plane(
        center=(0, 0, 0.05),
        direction=(0, 0, 1),
        i_size=RUNWAY_LENGTH,
        j_size=RUNWAY_WIDTH,
        i_resolution=1,
        j_resolution=1,
    )


def create_taxiway():
    """Create a taxiway connected to the runway."""
    return pv.Plane(
        center=(0, -RUNWAY_WIDTH / 2 - TAXIWAY_LENGTH / 2, 0.06),
        direction=(0, 0, 1),
        i_size=TAXIWAY_WIDTH,
        j_size=TAXIWAY_LENGTH,
        i_resolution=1,
        j_resolution=1,
    )


def add_airfield(plotter):
    """Add the ground, runway, and taxiway to the scene.

    Returns the ground actor, since object dragging picks against it
    specifically to find where on the ground the cursor is pointing.
    """
    ground = create_ground()
    ground_actor = plotter.add_mesh(ground, color="forestgreen", name="ground")

    runway = create_runway()
    plotter.add_mesh(runway, color="dimgray", name="runway")

    taxiway = create_taxiway()
    plotter.add_mesh(taxiway, color="gray", name="taxiway")

    return ground_actor


def create_plotter():
    plotter = pv.Plotter()
    plotter.set_background("skyblue")

    ground_actor = add_airfield(plotter)

    # Add interactive CAD orientation box
    plotter.add_camera_orientation_widget()

    # Track state matching default visibility
    grid_visible = [False]

    def toggle_grid():
        if grid_visible[0]:
            plotter.remove_bounds_axes()
            grid_visible[0] = False
        else:
            plotter.show_grid()
            grid_visible[0] = True

        plotter.render()

    # Map F1 toggle to show/hide grid
    plotter.add_key_event("F1", toggle_grid)

    return plotter, ground_actor


def add_thermal_model(
    plotter,
    mesh,
    components,
    temperatures,
    temperature_min,
    temperature_max,
    colormap,
    name=None,
    height=0.0,
):
    """Add a model to the scene as two mutually-exclusive actor sets:

    - "skin" actors: the original mesh components, each with whatever
      native color/texture it loaded with. Visible by default.
    - a "thermal" actor: the merged mesh colored by temperature, with
      a shared scalar bar. Hidden by default, shown via F2.

    Both are translated identically so they land in the same spot.
    """

    global CURRENT_X_OFFSET

    mesh = mesh.copy()

    # Get initial bounding box: [xmin, xmax, ymin, ymax, zmin, zmax]
    bounds = mesh.bounds
    x_length = bounds[1] - bounds[0]
    x_center = (bounds[0] + bounds[1]) / 2.0
    lowest_z = bounds[4]

    # Calculate translation vector to place model next to previous models
    target_x = CURRENT_X_OFFSET + (x_length / 2.0)
    shift_x = target_x - x_center
    shift_z = height - lowest_z
    shift = (shift_x, 0.0, shift_z)

    mesh.translate(shift, inplace=True)

    # Increment X-offset for the next model
    CURRENT_X_OFFSET += x_length + MODEL_GAP

    mesh.point_data["Temperature"] = temperatures

    thermal_actor = plotter.add_mesh(
        mesh,
        scalars="Temperature",
        cmap=colormap,
        clim=[temperature_min, temperature_max],
        show_scalar_bar=True,
        scalar_bar_args={"title": TEMPERATURE_SCALAR_BAR_TITLE},
        name=name,
    )
    thermal_actor.SetVisibility(False)

    skin_actors = []
    for i, component in enumerate(components):
        component = component.copy()
        component.translate(shift, inplace=True)

        actor_name = f"{name}_skin_{i}" if name else None
        skin_actor = plotter.add_mesh(component, name=actor_name)
        skin_actors.append(skin_actor)

    return thermal_actor, skin_actors


def set_thermal_visibility(plotter, thermal_actors, skin_actors, visible):
    """Switch between the plain "skin" view and the thermal overlay."""

    for actor in thermal_actors:
        actor.SetVisibility(visible)

    for actor in skin_actors:
        actor.SetVisibility(not visible)

    if TEMPERATURE_SCALAR_BAR_TITLE in plotter.scalar_bars:
        plotter.scalar_bars[TEMPERATURE_SCALAR_BAR_TITLE].SetVisibility(
            visible
        )

    plotter.render()


def create_thermal_toggle(
    plotter, thermal_actors, skin_actors, default_visible=False
):
    """Wire up F2 to switch between plain skin and thermal coloring."""

    thermal_visible = [default_visible]

    set_thermal_visibility(
        plotter, thermal_actors, skin_actors, thermal_visible[0]
    )

    def toggle_thermal():
        thermal_visible[0] = not thermal_visible[0]
        set_thermal_visibility(
            plotter, thermal_actors, skin_actors, thermal_visible[0]
        )

    # Map F2 toggle to switch between skin and thermal view
    plotter.add_key_event("F2", toggle_thermal)


def create_measurements(plotter):
    """Create measurement overlays for the scene."""
    measurements = []

    line = pv.Line(pointa=(-50, 0, 0), pointb=(50, 0, 0))
    actor = plotter.add_mesh(
        line,
        color="white",
        line_width=3,
        name="measurement_line",
    )
    actor.SetVisibility(False)
    measurements.append(actor)

    return measurements


def toggle_measurements(plotter, measurements):
    """Toggle measurement overlays visibility."""
    visible = not measurements[0].GetVisibility()
    for actor in measurements:
        actor.SetVisibility(visible)
    plotter.render()


def enable_object_dragging(plotter, ground_actor, model_groups):
    """Left-click-drag a model around the ground; right-click to drop it
    and print its position. Right-click with nothing being dragged just
    reports the position of whatever model is under the cursor.

    model_groups: {model_id: {"name": display_name, "actors": [actor, ...]}}
    Every actor listed for a model (its thermal actor and all of its
    skin actors) is moved together, so it doesn't matter whether F2 is
    on or off while you drag.
    """

    interactor = plotter.iren.interactor
    renderer = plotter.renderer

    # Map every actor (thermal + all skin components) back to its model,
    # so whichever one the picker happens to hit resolves the same way.
    actor_to_model = {}
    for model_id, group in model_groups.items():
        for actor in group["actors"]:
            actor_to_model[actor] = model_id

    # General picker: hits whatever's frontmost under the cursor, used to
    # decide what got clicked/right-clicked on.
    select_picker = vtk.vtkCellPicker()
    select_picker.SetTolerance(0.0005)

    # Ground-only picker: always resolves to the ground plane regardless
    # of what model is currently under the cursor. Used to figure out
    # where on the ground the mouse is pointing while dragging.
    ground_picker = vtk.vtkCellPicker()
    ground_picker.SetTolerance(0.0005)
    ground_picker.AddPickList(ground_actor)
    ground_picker.PickFromListOn()

    default_style = interactor.GetInteractorStyle()

    state = {
        "model_id": None,
        "last_xy": None,
    }

    def report_position(model_id):
        group = model_groups[model_id]
        cx, cy, cz = group["actors"][0].GetCenter()
        print(
            f"{group['name']}: X={cx:.2f}m, Y={cy:.2f}m, Z={cz:.2f}m"
        )

    def pick_ground_xy(x, y):
        ground_picker.Pick(x, y, 0, renderer)
        if ground_picker.GetActor() is not ground_actor:
            return None
        px, py, _ = ground_picker.GetPickPosition()
        return px, py

    def on_left_press(_obj, _event):
        x, y = interactor.GetEventPosition()

        select_picker.Pick(x, y, 0, renderer)
        actor = select_picker.GetActor()
        model_id = actor_to_model.get(actor)

        if model_id is None:
            return

        xy = pick_ground_xy(x, y)
        if xy is None:
            return

        state["model_id"] = model_id
        state["last_xy"] = xy

        # Take over the mouse while dragging so the camera doesn't
        # rotate/pan underneath the object being moved.
        interactor.SetInteractorStyle(vtk.vtkInteractorStyleUser())

        print(f"Picked up {model_groups[model_id]['name']} - "
              f"move the mouse, right-click to drop.")

    def on_mouse_move(_obj, _event):
        if state["model_id"] is None:
            return

        x, y = interactor.GetEventPosition()
        xy = pick_ground_xy(x, y)
        if xy is None:
            return

        dx = xy[0] - state["last_xy"][0]
        dy = xy[1] - state["last_xy"][1]
        state["last_xy"] = xy

        for actor in model_groups[state["model_id"]]["actors"]:
            px, py, pz = actor.GetPosition()
            actor.SetPosition(px + dx, py + dy, pz)

        plotter.render()

    def on_right_press(_obj, _event):
        if state["model_id"] is not None:
            report_position(state["model_id"])
            state["model_id"] = None
            state["last_xy"] = None
            interactor.SetInteractorStyle(default_style)
            plotter.render()
            return

        # Not dragging - treat right-click as a plain position query.
        x, y = interactor.GetEventPosition()
        select_picker.Pick(x, y, 0, renderer)
        actor = select_picker.GetActor()
        model_id = actor_to_model.get(actor)
        if model_id is not None:
            report_position(model_id)

    interactor.AddObserver("LeftButtonPressEvent", on_left_press, 1.0)
    interactor.AddObserver("MouseMoveEvent", on_mouse_move, 1.0)
    interactor.AddObserver("RightButtonPressEvent", on_right_press, 1.0)