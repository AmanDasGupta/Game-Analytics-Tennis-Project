import pandas as pd

from dashboard.charts.competition_charts import (
    build_category_lollipop_chart,
    build_category_treemap,
    build_gender_format_segmented_bar,
)


def test_category_treemap_renders_category_counts():
    df = pd.DataFrame({"category_name": ["ATP", "WTA"], "competition_count": [10, 8]})
    fig = build_category_treemap(df)
    assert len(fig.data) == 1
    assert fig.data[0].type == "treemap"


def test_category_lollipop_renders_top_circuits():
    df = pd.DataFrame({"category_name": ["ATP", "WTA", "ITF"], "competition_count": [10, 8, 5]})
    fig = build_category_lollipop_chart(df, top_n=2)
    assert len(fig.data) == 2
    assert len(fig.data[1].x) == 2


def test_gender_format_segmented_bar_is_percent_stacked():
    df = pd.DataFrame({
        "competition_format": ["singles", "singles", "doubles"],
        "gender": ["men", "women", "men"],
        "competition_count": [10, 8, 7],
    })
    fig = build_gender_format_segmented_bar(df)
    assert len(fig.data) == 2
    assert fig.layout.barnorm == "percent"


def test_missing_chart_data_returns_empty_figure_without_crashing():
    assert build_category_treemap(pd.DataFrame()).data == ()
    assert build_category_lollipop_chart(pd.DataFrame()).data == ()
    assert build_gender_format_segmented_bar(pd.DataFrame()).data == ()
