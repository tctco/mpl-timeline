from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest

from mpl_timeline import Layout, Node, TextContent, Theme, Timeline, timelineplot
from examples.patient_history import generate_synthetic_history


def test_node_validation():
    with pytest.raises(ValueError, match="width"):
        Node(x=1, width=0)
    with pytest.raises(ValueError, match="leader_mode"):
        Node(x=1, leader_mode="curved")
    with pytest.raises(ValueError, match="leader_angle"):
        Layout(leader_angle=90)
    with pytest.raises(ValueError, match="horizontal_direction"):
        Layout(horizontal_direction="up")
    with pytest.raises(ValueError, match="preferred_axis_margin"):
        Layout(axis_margin=10, preferred_axis_margin=5)


def test_synthetic_history_is_reproducible_and_seed_sensitive():
    first = generate_synthetic_history(42)
    repeated = generate_synthetic_history(42)
    different = generate_synthetic_history(43)
    assert first == repeated
    assert first != different
    assert "patient_id" not in first


@pytest.mark.parametrize("side", ["top", "bottom"])
def test_preferred_axis_margin_is_used_when_space_is_available(side):
    fig, ax = plt.subplots(figsize=(5, 4))
    preferred = 22
    result = timelineplot(
        nodes=[Node(x=1, title="Margin", side=side, width=60, height=30)],
        layout=Layout(minimum_level=0, axis_margin=8, preferred_axis_margin=preferred),
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    rendered = result.nodes[0]
    gap = rendered.bbox.y0 - rendered.anchor[1] if side == "top" else rendered.anchor[1] - rendered.bbox.y1
    assert gap == pytest.approx(preferred / 72)
    plt.close(fig)


@pytest.mark.parametrize("side", ["top", "bottom"])
def test_elastic_axis_margin_reclaims_space_but_preserves_hard_floor(side):
    fig, ax = plt.subplots(figsize=(5, 1.5))
    hard = 8
    preferred = 36
    result = timelineplot(
        nodes=[Node(x=1, title="Compact", side=side, width=60, height=30)],
        layout=Layout(
            baseline=0.5,
            minimum_level=0,
            axis_margin=hard,
            preferred_axis_margin=preferred,
            axes_padding=2,
        ),
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    rendered = result.nodes[0]
    gap = rendered.bbox.y0 - rendered.anchor[1] if side == "top" else rendered.anchor[1] - rendered.bbox.y1
    assert hard / 72 <= gap < preferred / 72
    plt.close(fig)


def test_multiline_text_uses_aligned_fanout_leaders_by_default():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, content=["First", "Second", "Third"])],
        layout=Layout(leader_angle=70, horizontal_length=15, minimum_level=30),
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    rendered = result.nodes[0]
    assert len(rendered.elbows) == 3
    assert len(rendered.connections) == 3
    assert len(rendered.content_bboxes) == 3
    assert [artist.get_text() for artist in rendered.content] == ["First", "Second", "Third"]
    assert len({round(elbow[0], 8) for elbow in rendered.elbows}) == 1
    slopes = []
    for elbow, connection, bbox in zip(rendered.elbows, rendered.connections, rendered.content_bboxes):
        assert connection[0] == pytest.approx(bbox.x0 - 4 / 72)
        assert abs(connection[0] - elbow[0]) == pytest.approx(15 / 72)
        run = abs(elbow[0] - rendered.anchor[0])
        rise = abs(elbow[1] - rendered.anchor[1])
        slopes.append(np.degrees(np.arctan2(rise, run)))
    assert len({round(slope, 4) for slope in slopes}) == 3
    centre_y = (rendered.bbox.y0 + rendered.bbox.y1) / 2
    centre_angle = np.degrees(
        np.arctan2(abs(centre_y - rendered.anchor[1]), abs(rendered.elbows[0][0] - rendered.anchor[0]))
    )
    assert centre_angle == pytest.approx(70)
    plt.close(fig)


def test_elbow_mode_keeps_multiline_text_in_one_card():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, content=["First", "Second"], leader_mode="elbow")],
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    rendered = result.nodes[0]
    assert len(rendered.elbows) == 1
    assert rendered.content_bboxes == []
    assert len(rendered.content) == 2
    plt.close(fig)


def test_fanout_rows_keep_their_natural_widths():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, content=["Short", "A substantially longer observation"], width=140)],
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    rendered = result.nodes[0]
    assert rendered.content_bboxes[0].width < rendered.content_bboxes[1].width
    plt.close(fig)


@pytest.mark.parametrize("side", ["top", "bottom"])
def test_fanout_nearest_row_respects_hard_axis_margin(side):
    fig, ax = plt.subplots(figsize=(5, 3))
    hard = 9
    result = timelineplot(
        nodes=[Node(x=1, content=["One", "Two", "Three", "Four"], side=side)],
        layout=Layout(
            baseline=0.5,
            minimum_level=0,
            axis_margin=hard,
            preferred_axis_margin=30,
            axes_padding=2,
        ),
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    rendered = result.nodes[0]
    nearest = min(rendered.content_bboxes, key=lambda bbox: abs((bbox.y0 + bbox.y1) / 2 - rendered.anchor[1]))
    gap = nearest.y0 - rendered.anchor[1] if side == "top" else rendered.anchor[1] - nearest.y1
    assert gap >= hard / 72
    plt.close(fig)


def test_aggregate_mode_remains_an_explicit_trunk_option():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, content=["First", "Second"], leader_mode="aggregate")],
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    assert len(result.nodes[0].elbows) == 1
    assert len(result.nodes[0].content) == 2
    plt.close(fig)


def test_timelineplot_returns_artists_and_preserves_ax():
    fig, ax = plt.subplots(figsize=(5, 3))
    nodes = [
        Node(x=1, title="First", content="Alpha", id="first", side="top"),
        Node(x=2, title="Second", content="Beta", id="second", side="bottom"),
    ]
    result = timelineplot(nodes=nodes, ax=ax, xlim=(0, 3), legend=False)
    assert result.ax is ax
    assert result.figure is fig
    assert len(result.nodes) == 2
    assert result.by_id("first").bbox.width > 0
    plt.close(fig)


def test_explicit_dimensions_are_applied_in_points():
    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    result = timelineplot(
        nodes=[Node(x=1, content=TextContent("some text"), width=100, height=50)],
        ax=ax,
        xlim=(0, 2),
        legend=False,
    )
    bbox = result.nodes[0].bbox
    assert bbox.width == pytest.approx(100 / 72)
    assert bbox.height == pytest.approx(50 / 72)
    plt.close(fig)


def test_natural_size_expands_for_longer_content():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6, 6))
    short = timelineplot(nodes=[Node(x=1, content="short")], ax=ax1, xlim=(0, 2), legend=False)
    long = timelineplot(nodes=[Node(x=1, content="a much longer content line")], ax=ax2, xlim=(0, 2), legend=False)
    assert long.nodes[0].bbox.width > short.nodes[0].bbox.width
    plt.close(fig)


def test_tidy_mapping_interface():
    data = {"year": [1, 2], "label": ["A", "B"], "status": ["x", "y"]}
    result = timelineplot(data=data, x="year", title="label", hue="status", xlim=(0, 3), palette={"x": "red", "y": "blue"})
    assert len(result.nodes) == 2
    assert result.legend is not None
    plt.close(result.figure)


def test_tidy_interface_maps_leader_mode():
    data = {
        "year": [1, 2],
        "notes": [["A", "B"], ["C", "D"]],
        "leaders": ["fanout", "elbow"],
    }
    result = timelineplot(
        data=data,
        x="year",
        content="notes",
        leader_mode="leaders",
        xlim=(0, 4),
        legend=False,
    )
    assert len(result.by_id("0").elbows) == 2
    assert len(result.by_id("1").elbows) == 1
    plt.close(result.figure)


def test_timeline_object_delegates_to_plotter():
    result = Timeline([Node(x=1, title="A")], Layout()).plot(xlim=(0, 2), theme=Theme(), legend=False)
    assert len(result.nodes) == 1
    plt.close(result.figure)


def test_physical_layout_is_dpi_independent():
    widths = []
    for dpi in (100, 300):
        fig, ax = plt.subplots(figsize=(5, 3), dpi=dpi)
        result = timelineplot(nodes=[Node(x=1, content="stable", width=72)], ax=ax, xlim=(0, 2), legend=False)
        widths.append(result.nodes[0].bbox.width)
        plt.close(fig)
    assert widths[0] == pytest.approx(1.0)
    assert widths[1] == pytest.approx(1.0)


def test_rect_is_measured_as_title_and_content_zones():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, title="Title", content="Content", width=90)],
        ax=ax,
        xlim=(0, 2),
        legend=False,
    )
    node = result.nodes[0]
    assert node.title_bbox.height > 0
    assert node.content_bbox.height > 0
    assert node.title_bbox.y1 <= node.content_bbox.y0
    assert node.bbox.contains(node.title_bbox.x0, node.title_bbox.y0)
    assert node.bbox.contains(node.content_bbox.x1, node.content_bbox.y1)
    plt.close(fig)


@pytest.mark.parametrize("direction", ["right", "left"])
def test_horizontal_segment_touches_rect_midpoint_with_equal_length(direction):
    fig, ax = plt.subplots(figsize=(6, 4))
    length_pt = 18
    result = timelineplot(
        nodes=[Node(x=1, title="A"), Node(x=2, title="B", side="bottom")],
        layout=Layout(horizontal_length=length_pt, horizontal_direction=direction, minimum_level=24),
        ax=ax,
        xlim=(0, 3),
        legend=False,
    )
    for rendered in result.nodes:
        expected_edge = rendered.bbox.x0 if direction == "right" else rendered.bbox.x1
        assert rendered.connection[0] == pytest.approx(expected_edge)
        assert rendered.connection[1] == pytest.approx((rendered.bbox.y0 + rendered.bbox.y1) / 2)
        assert abs(rendered.connection[0] - rendered.elbow[0]) == pytest.approx(length_pt / 72)
    plt.close(fig)


def test_diagonal_obeys_configured_angle():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, title="Angle")],
        layout=Layout(leader_angle=60, minimum_level=24),
        ax=ax,
        xlim=(0, 2),
        legend=False,
    )
    rendered = result.nodes[0]
    run = abs(rendered.elbow[0] - rendered.anchor[0])
    rise = abs(rendered.elbow[1] - rendered.anchor[1])
    assert np.degrees(np.arctan2(rise, run)) == pytest.approx(60)
    plt.close(fig)


@pytest.mark.parametrize(("lean", "near_x", "far_x"), [("right", 2.0, 1.8), ("left", 1.8, 2.0)])
def test_conflicting_nodes_nest_near_to_far_by_lean(lean, near_x, far_x):
    fig, ax = plt.subplots(figsize=(6, 4))
    result = timelineplot(
        nodes=[
            Node(id="near", x=near_x, title="Near", content="content", width=100, lean=lean),
            Node(id="far", x=far_x, title="Far", content="content", width=100, lean=lean),
        ],
        layout=Layout(minimum_level=20, horizontal_length=12, collision_padding=5),
        ax=ax,
        xlim=(0, 4),
        legend=False,
    )
    baseline_y = result.by_id("near").anchor[1]
    near_distance = abs(result.by_id("near").connection[1] - baseline_y)
    far_distance = abs(result.by_id("far").connection[1] - baseline_y)
    assert far_distance > near_distance
    assert result.by_id("far").bbox.y0 >= result.by_id("near").bbox.y1
    plt.close(fig)


def test_impossible_leader_content_crossing_is_reported():
    fig, ax = plt.subplots(figsize=(6, 4))
    with pytest.raises(RuntimeError, match="intersects content"):
        timelineplot(
            nodes=[
                Node(id="near", x=1.8, title="Near", content="content", width=100, lean="left"),
                Node(id="far", x=2.0, title="Far", content="content", width=100, lean="left"),
            ],
            layout=Layout(
                minimum_level=20,
                horizontal_length=12,
                horizontal_direction="right",
                collision_padding=5,
            ),
            ax=ax,
            xlim=(0, 4),
            legend=False,
        )
    plt.close(fig)


def test_default_horizontal_direction_follows_diagonal_lean():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, title="Left lean", lean="left")],
        layout=Layout(minimum_level=24),
        ax=ax,
        xlim=(0, 2),
        legend=False,
    )
    rendered = result.nodes[0]
    assert rendered.elbow[0] < rendered.anchor[0]
    assert rendered.connection[0] < rendered.elbow[0]
    plt.close(fig)


def test_explicit_horizontal_direction_can_override_lean():
    fig, ax = plt.subplots(figsize=(5, 3))
    result = timelineplot(
        nodes=[Node(x=1, title="Left lean", lean="left")],
        layout=Layout(minimum_level=24, horizontal_direction="right"),
        ax=ax,
        xlim=(0, 2),
        legend=False,
    )
    rendered = result.nodes[0]
    assert rendered.elbow[0] < rendered.anchor[0]
    assert rendered.connection[0] > rendered.elbow[0]
    plt.close(fig)


def test_uniform_right_convention_is_preserved_for_all_nodes():
    fig, ax = plt.subplots(figsize=(6, 4))
    result = timelineplot(
        nodes=[
            Node(x=1, title="A", lean="right"),
            Node(x=2, title="B", lean="right", side="bottom"),
            Node(x=3, title="C", lean="right"),
        ],
        layout=Layout(minimum_level=24, horizontal_direction="right"),
        ax=ax,
        xlim=(0, 5),
        legend=False,
    )
    for rendered in result.nodes:
        assert rendered.elbow[0] > rendered.anchor[0]
        assert rendered.connection[0] > rendered.elbow[0]
    plt.close(fig)
