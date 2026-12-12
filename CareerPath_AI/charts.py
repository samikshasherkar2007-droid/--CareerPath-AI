"""
charts.py - Plotly figures used by the pages. Colours follow the navy / purple theme.
"""
import plotly.graph_objects as go

PURPLE, LIGHT, NAVY, GOOD, BAD = "#7c3aed", "#c4b5fd", "#0f172a", "#10b981", "#ef4444"


def _style(fig, height=320):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, Segoe UI, sans-serif", color=NAVY))
    return fig


def career_bar_chart(results, top_n=6):
    top = results[:top_n][::-1]
    fig = go.Figure(go.Bar(x=[r["score"] for r in top], y=[r["career"] for r in top], orientation="h",
                           marker_color=PURPLE, text=[f'{r["score"]:.0f}' for r in top], textposition="outside"))
    fig.update_layout(title="Career compatibility score (0-100)", xaxis=dict(range=[0, 110]))
    return _style(fig)


def completion_gauge(pct, title="Skill completion"):
    fig = go.Figure(go.Indicator(mode="gauge+number", value=pct, number={"suffix": "%"}, title={"text": title},
                                 gauge={"axis": {"range": [0, 100]}, "bar": {"color": PURPLE},
                                        "steps": [{"range": [0, 40], "color": "#ede9fe"},
                                                  {"range": [40, 70], "color": "#ddd6fe"},
                                                  {"range": [70, 100], "color": "#c4b5fd"}]}))
    return _style(fig, 260)


def skill_comparison_chart(available, missing):
    labels = list(available) + list(missing)
    values = [1] * len(labels)
    colours = [GOOD] * len(available) + [BAD] * len(missing)
    status = ["Have"] * len(available) + ["Missing"] * len(missing)
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colours, text=status,
                           textposition="inside", hovertext=status, showlegend=False))
    fig.update_layout(title="Required skills: have (green) vs missing (red)", xaxis=dict(visible=False),
                      yaxis=dict(autorange="reversed"))
    return _style(fig, max(260, 28 * len(labels) + 80))


def stage_progress_chart(per_stage):
    fig = go.Figure(go.Bar(x=list(per_stage.keys()), y=list(per_stage.values()), marker_color=PURPLE,
                           text=[f"{v:.0f}%" for v in per_stage.values()], textposition="outside"))
    fig.update_layout(title="Roadmap progress by stage", yaxis=dict(range=[0, 110], title="% complete"))
    return _style(fig, 280)


def simple_bar(labels, values, title, y_title=""):
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color=PURPLE))
    fig.update_layout(title=title, yaxis_title=y_title)
    return _style(fig, 300)


def skill_category_pie(categories):
    """categories: dict {category: count}"""
    fig = go.Figure(go.Pie(labels=list(categories.keys()), values=list(categories.values()), hole=0.5,
                           marker=dict(colors=["#7c3aed", "#a78bfa", "#4c1d95", "#c4b5fd", "#312e81", "#ddd6fe",
                                               "#6d28d9", "#8b5cf6", "#1e1b4b", "#ede9fe"])))
    fig.update_layout(title="Your skills by category")
    return _style(fig, 300)
