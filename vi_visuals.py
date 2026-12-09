import html

import math

import pandas as pd

import streamlit as st

import streamlit.components.v1 as components

from vi_signals import S, valid, corrected


TEAL = "#79cdbf"

AMBER = "#ebc354"

RED = "#e17d77"

GRAY = "#94a3b8"


def color(status):

    return {

        "Urgent": RED,

        "Attention": AMBER,

        "No concern": TEAL,

        "Learning": GRAY,

        "Unavailable": GRAY

    }.get(status, GRAY)


def gauge_svg(
    value,
    unit,
    low,
    high,
    c,
    label,
    small=False
):

    value = float(value)

    ratio = max(
        0,
        min(1, (value - low) / (high - low))
    )

    return f"""

    <svg viewBox="0 0 200 136"
         style="width:100%;max-width:240px">

        <path
            d="M20 100 A80 80 0 0 1 180 100"
            stroke="#374151"
            stroke-width="11"
            fill="none"
            stroke-linecap="round"
        />

        <path
            d="M20 100 A80 80 0 0 1 180 100"
            stroke="{c}"
            stroke-width="11"
            fill="none"
            stroke-linecap="round"
            stroke-dasharray="
                {ratio * math.pi * 80}
                {math.pi * 80}
            "
        />

        <text
            x="100"
            y="84"
            text-anchor="middle"
            fill="{c}"
            font-size="{30 if small else 33}"
            font-weight="600">

            {value:.1f}{html.escape(unit)}

        </text>

        <text
            x="100"
            y="125"
            text-anchor="middle"
            fill="#94a3b8"
            font-size="11">

            {html.escape(label)}

        </text>

    </svg>

    """


def show_svg(markup, height):

    components.html(

        '<html><body style="margin:0;'
        'background:transparent;'
        'font-family:Arial,sans-serif">'

        + markup

        + "</body></html>",

        height=height,

        scrolling=False
    )


def gauge(name, value, c):

    s = S[name]

    low = min(
        s.idle,
        s.cruise
    ) - max(
        10 * s.noise,
        abs(s.drift) * 40
    )

    high = max(
        s.idle,
        s.cruise
    ) + max(
        10 * s.noise,
        abs(s.drift) * 40
    )

    show_svg(

        gauge_svg(
            value,
            s.unit,
            low,
            high,
            c,
            s.label
        ),

        160
    )


def comparison_gauges(name, p):

    s = S[name]

    a = p["before"][-1]

    b = p["after"][-1]

    low = min(
        a, b, p["baseline"]
    ) - max(
        s.noise,
        abs(a - b) * 0.1
    )

    high = max(
        a, b, p["baseline"]
    ) + max(
        s.noise,
        abs(a - b) * 0.1
    )

    ca = (

        RED

        if s.warning is not None

        and s.direction * (a - s.warning) >= 0

        else AMBER
    )

    cb = (

        RED

        if s.warning is not None

        and s.direction * (b - s.warning) >= 0

        else TEAL
    )

    show_svg(

        '<div style="display:flex;gap:10px;'
        'justify-content:center">'

        + gauge_svg(
            a,
            s.unit,
            low,
            high,
            ca,
            "Without intervention",
            True
        )

        + gauge_svg(
            b,
            s.unit,
            low,
            high,
            cb,
            "With intervention",
            True
        )

        + "</div>",

        145
    )

    st.caption(
        f'40-day scenario · {p["condition"]} · '
        "standardized to 20°C ambient"
    )


def history_chart(v, name, condition):

    s = S[name]

    ref = v.monitor.baseline.get(
        name, {}
    ).get(condition)

    rows = []

    for r in v.history:

        if r["condition"] != condition:

            continue

        row = {

            "Day": r["day"],

            "Measured": (

                r["values"][name]

                if valid(r["values"][name], s)

                else None
            )
        }

        if ref:

            row["Usual"] = (

                ref[0]
                + s.ambient * (r["ambient"] - 20)

                if r["day"] >= 23

                else None
            )

        if s.warning is not None:

            row["Synthetic limit"] = s.warning

        rows.append(row)

    df = pd.DataFrame(rows)

    cols = [
        c for c in df
        if c != "Day"
    ]

    palette = {

        "Measured": TEAL,

        "Usual": GRAY,

        "Synthetic limit": RED
    }

    st.line_chart(

        df,

        x="Day",

        y=cols,

        color=[palette[c] for c in cols],

        height=260
    )


def network(c, selected):

    parts = [

        '<svg viewBox="0 0 340 220" '
        'style="width:100%;max-width:500px;'
        'display:block;margin:auto">'
    ]

    groups = [

        (
            65,
            c["good"],
            TEAL,
            "No target scenario",
            "Other"
        ),

        (
            275,
            c["bad"],
            AMBER,
            "Target scenario",
            "Target"
        )
    ]

    for x, n, col, label, key in groups:

        opacity = (
            1 if selected in ("All", key)
            else 0.15
        )

        parts.append(

            f'<g opacity="{opacity}">'

            f'<line x1="170" y1="140" '
            f'x2="{x}" y2="65" stroke="{col}"/>'
        )

        for i in range(12 if n else 0):

            xx = x + 39 * math.cos(
                i * math.pi / 6
            )

            yy = 65 + 39 * math.sin(
                i * math.pi / 6
            )

            parts.append(

                f'<line x1="{x}" y1="65" '
                f'x2="{xx}" y2="{yy}" '
                f'stroke="{col}" opacity=".4"/>'

                f'<circle cx="{xx}" cy="{yy}" '
                f'r="3.5" fill="{col}"/>'
            )

        parts.append(

            f'<circle cx="{x}" cy="65" r="26" '
            f'fill="#1c2430" stroke="{col}"/>'

            f'<text x="{x}" y="71" '
            f'text-anchor="middle" fill="{col}" '
            f'font-size="19">{n}</text>'

            f'<text x="{x}" y="12" '
            f'text-anchor="middle" '
            f'fill="#cbd5e1" font-size="10">'
            f'{label}</text></g>'
        )

    parts.append(

        '<circle cx="170" cy="140" r="43" '
        'fill="#203940" stroke="#79cdbf" '
        'stroke-width="2"/>'

        '<text x="170" y="144" '
        'text-anchor="middle" fill="#f1f5f9" '
        'font-size="13">Your vehicle</text>'
    )

    parts.append(

        '<text x="170" y="214" '
        'text-anchor="middle" '
        'fill="#94a3b8" font-size="11">'

        f'{c["n"]} comparable histories'

        '</text></svg>'
    )

    show_svg("".join(parts), 290)


def fleet_chart(v, name, c):

    ref = v.monitor.baseline.get(
        name, {}
    ).get("idle")

    if not ref:

        st.info("The individual reference is not ready.")

        return

    df = pd.DataFrame([

        {

            "Day": r["day"],

            "Your vehicle": (

                S[name].direction
                * (
                    corrected(r, name)
                    - ref[0]
                )

                if valid(r["values"][name], S[name])

                else None
            )
        }

        for r in v.history

        if r["condition"] == "idle"

        and r["day"] < 80
    ])

    for label, key, count in [

        ("Other scenarios", "good_curve", "good"),

        ("Target scenario", "bad_curve", "bad")
    ]:

        if c[count] >= 3:

            df[label] = c[key][:len(df)]

    colors = {

        "Your vehicle": AMBER,

        "Other scenarios": TEAL,

        "Target scenario": RED
    }

    columns = [
        x for x in df
        if x != "Day"
    ]

    st.line_chart(

        df,

        x="Day",

        y=columns,

        color=[colors[x] for x in columns],

        height=270
    )

    st.caption(

        "Idle readings standardized for ambient temperature. "

        f"Adverse deviation ({S[name].unit.strip()}); "

        "positive means worse in the model. "

        "Fleet curves are medians by days since connection, "

        "not matched by time to failure. "

        "Groups below 3 are omitted."
    )
