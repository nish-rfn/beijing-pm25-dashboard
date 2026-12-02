"""Beijing PM2.5 dashboard for a city environmental health officer (CCS4600 Task 5).

Run from the project folder:  .venv/Scripts/streamlit run app.py
Needs data/clean/beijing_cleaned.csv and data/model/*.csv from the notebook.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
CLEAN_CSV = ROOT / "data" / "clean" / "beijing_cleaned.csv"
CLEAN_GZ = ROOT / "data" / "model" / "hourly_dashboard.csv.gz"
CLEAN = CLEAN_CSV if CLEAN_CSV.exists() else CLEAN_GZ
MODEL = ROOT / "data" / "model"
LIMIT = 75  # China's daily PM2.5 limit, µg/m³

# The interface is ink on white. Colour carries data only: China's AQI bands for pollution level, one blue for model output.
INK, MUTED, RULE, SUBURB, MODEL_BLUE, LIMIT_RED = "#1D2733", "#5A6572", "#E2E5E9", "#8A95A1", "#2B5C8A", "#A63A28"
# HJ 633-2012 PM2.5 bands (upper edge, name, label). Each colour is darker than the last, so the order survives greyscale.
BANDS = [(35, "Excellent", "0 to 35", "#D5EBCB"), (75, "Good", "36 to 75", "#F2D57E"),
         (115, "Lightly polluted", "76 to 115", "#EE9F55"), (150, "Moderately polluted", "116 to 150", "#D0533F"),
         (250, "Heavily polluted", "151 to 250", "#8F2F5C"), (np.inf, "Severely polluted", "above 250", "#4E1A33")]
EDGES = [b[0] for b in BANDS[:-1]]
STEPS = [s for i, b in enumerate(BANDS) for s in ((i / 6, b[3]), ((i + 1) / 6, b[3]))]  # stepped scale over band index 0..5
# Smooth scale over µg/m³ (0 to 300), each band colour pinned at its band's middle, for charts that need finer shading
BLEND = [(0, BANDS[0][3])] + [(m / 300, b[3]) for m, b in zip((17.5, 55, 95, 132.5, 200, 300), BANDS)]
FONT = "Public Sans, sans-serif"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WD_ORDER = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]

st.set_page_config(page_title="Beijing PM2.5 monitor", layout="wide")


@st.cache_data(show_spinner="Loading 414,781 hourly readings...")
def load_hourly() -> pd.DataFrame:
    cols = ["station", "datetime", "month", "hour", "PM2.5", "wd", "WSPM", "station_type"]
    return pd.read_csv(CLEAN, usecols=cols, parse_dates=["datetime"])


@st.cache_data
def load_model():
    monthly = pd.read_csv(MODEL / "monthly_pm25.csv", parse_dates=["month"])
    test = pd.read_csv(MODEL / "test_predictions.csv", parse_dates=["month"])
    proj = pd.read_csv(MODEL / "projection.csv", parse_dates=["month"])
    metrics = json.loads((MODEL / "metrics.json").read_text(encoding="utf-8"))
    return monthly, test, proj, metrics


def band_index(values):
    return np.searchsorted(EDGES, np.asarray(values), side="left")  # 35 stays Excellent, 36 is Good


def band_color(values):
    return [BANDS[i][3] for i in band_index(values)]


def base_layout(fig, height=340, **kw):
    layout = dict(height=height, margin=dict(l=8, r=8, t=8, b=8), plot_bgcolor="white", paper_bgcolor="white",
                  font=dict(family=FONT, color=INK, size=13), hoverlabel=dict(font_family=FONT),
                  showlegend=False, hovermode="x unified")
    fig.update_layout(**{**layout, **kw})
    fig.update_xaxes(showgrid=False, linecolor=RULE)
    fig.update_yaxes(gridcolor=RULE, zeroline=False)
    return fig


def limit_line(fig):
    fig.add_hline(y=LIMIT, line=dict(color=LIMIT_RED, dash="dash", width=1),
                  annotation_text="Daily limit 75", annotation_position="top left",
                  annotation_font=dict(color=LIMIT_RED, size=12), annotation_bgcolor="rgba(255,255,255,0.85)")


def show(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


CSS = f"""<style>
[data-testid="stMainBlockContainer"]{{padding-top:2.5rem}}
.stApp h1{{max-width:24em;letter-spacing:-0.01em;line-height:1.15}}
.dek{{color:{MUTED};font-size:1.05rem;max-width:62ch;margin:-0.4rem 0 1.4rem}}
.key{{display:flex;flex-wrap:wrap;gap:6px 28px;margin:2px 0 6px;font-size:.85rem;color:{INK}}}
.key .grp{{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center}}
.key .grp b{{font-weight:600;color:{MUTED}}}
.key i{{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;border:1px solid rgba(29,39,51,.25)}}
.kpis{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:6px 0 28px;border-top:1px solid {RULE};border-bottom:1px solid {RULE}}}
.kpi{{padding:14px 18px 14px 0}}
.kpi + .kpi{{padding-left:18px;border-left:1px solid {RULE}}}
.kpi p{{margin:0}}
.kpi .l{{font-size:.85rem;color:{MUTED}}}
.kpi .v{{font-size:1.9rem;font-weight:600;font-variant-numeric:tabular-nums;line-height:1.15;margin:6px 0 4px;color:{INK}}}
.kpi .v.long{{font-size:1.35rem;line-height:1.6}}
.kpi .n{{font-size:.8rem;color:{MUTED}}}
@media (max-width:760px){{
  .stApp h1{{font-size:1.8rem}}
  .kpi .v.long{{font-size:1.05rem}}
  .kpis{{grid-template-columns:repeat(2,minmax(0,1fr))}}
  .kpi:nth-child(3){{border-left:0;padding-left:0}}
  .kpi:nth-child(n+3){{border-top:1px solid {RULE}}}
}}
.acts{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin:6px 0 20px;border-top:2px solid {INK}}}
.act{{padding:14px 18px 6px 0}}
.act + .act{{padding-left:18px;border-left:1px solid {RULE}}}
.act p{{margin:0;font-size:.92rem;color:{MUTED};line-height:1.5}}
.act p.h{{font-size:1.05rem;font-weight:600;color:{INK};margin-bottom:6px}}
@media (max-width:760px){{
  .acts{{grid-template-columns:1fr}}
  .act + .act{{border-left:0;padding-left:0;border-top:1px solid {RULE}}}
}}
[data-baseweb="tab"] p{{font-size:1rem;font-weight:600}}
[data-testid="stCaptionContainer"]{{opacity:1;color:{MUTED}}}
</style>"""


def kpi_row(cards):
    """A ruled strip of four figures; wraps to two columns on narrow screens instead of truncating like st.metric."""
    html = "".join(f'<div class="kpi"><p class="l">{label}</p><p class="v{" long" if len(value) > 10 else ""}">{value}</p><p class="n">{note}</p></div>'
                   for label, value, note in cards)
    st.markdown(f'<div class="kpis">{html}</div>', unsafe_allow_html=True)


def day_strip(city):
    """One stripe per day, coloured by the AQI band of the city-wide daily mean."""
    fig = go.Figure(go.Heatmap(z=[band_index(city.values)], x=city.index, y=[""], customdata=[city.values],
                               colorscale=STEPS, zmin=-0.5, zmax=5.5, showscale=False,
                               hovertemplate="%{x|%d %b %Y}: %{customdata:.0f} µg/m³<extra></extra>"))
    base_layout(fig, height=104, margin=dict(l=0, r=0, t=0, b=26), hovermode="closest")
    fig.update_yaxes(visible=False)
    fig.update_xaxes(ticks="outside", tickcolor=MUTED, tickfont=dict(color=MUTED, size=12), linecolor=MUTED)
    days = (city.index[-1] - city.index[0]).days
    if days > 730:  # long periods: one tick per year
        fig.update_xaxes(tickformat="%Y", dtick="M12", tick0="2014-01-01")
    else:  # shorter periods: month names centred under their month, every month or every quarter
        fig.update_xaxes(tickformat="%b %Y", dtick="M1" if days <= 190 else "M3", tick0="2013-03-01", ticklabelmode="period")
    show(fig)
    swatch = lambda b: f'<span><i style="background:{b[3]}"></i>{b[1]}, {b[2]}</span>'
    st.markdown(f'<div class="key"><span class="grp"><b>Within the limit</b>{"".join(swatch(b) for b in BANDS[:2])}</span>'
                f'<span class="grp"><b>Above the limit</b>{"".join(swatch(b) for b in BANDS[2:])}</span></div>',
                unsafe_allow_html=True)


missing = [p for p in [CLEAN, MODEL / "monthly_pm25.csv", MODEL / "projection.csv"] if not p.exists()]
if missing:
    st.error("Data files are missing: " + ", ".join(str(p.relative_to(ROOT)) for p in missing)
             + ". Run CCS4600_PA_Notebook.ipynb from top to bottom first. It creates these files.")
    st.stop()

st.markdown(CSS, unsafe_allow_html=True)
hourly = load_hourly()
monthly_all, test, proj, metrics = load_model()

# ---------- Filters ----------
stations = sorted(hourly["station"].unique())
month_starts = pd.date_range(hourly["datetime"].min().normalize(), hourly["datetime"].max(), freq="MS")
with st.sidebar:
    st.header("Filters")
    types_all = hourly.drop_duplicates("station").set_index("station")["station_type"]
    # One compact choice instead of 12 removable chips; "Pick stations" opens the full list for comparisons.
    group = st.radio("Stations", ["All 12 stations", "Urban (8)", "Suburban (4)", "Pick stations"],
                     help="Changes the charts in 'What happened'. The projection always uses the whole city.")
    if group == "Pick stations":
        picked = st.multiselect("Pick one or more stations", stations, default=["Dongsi", "Huairou"])
    elif group == "All 12 stations":
        picked = stations
    else:
        picked = [s for s in stations if types_all[s] == group.split()[0]]
    start, end = st.select_slider("Period", options=list(month_starts), value=(month_starts[0], month_starts[-1]),
                                  format_func=lambda d: d.strftime("%b %Y"),
                                  help="Sets which months the day strip and the 'What happened' charts show.")
    st.caption("Urban stations: Aotizhongxin, Dongsi, Guanyuan, Gucheng, Nongzhanguan, Tiantan, Wanliu, Wanshouxigong. "
               "Suburban: Changping, Dingling, Huairou, Shunyi.")
period_end = end + pd.offsets.MonthEnd(1) + pd.Timedelta(hours=23)

# The headline uses the whole network and period, so the main finding does not change with the filters.
daily_all = hourly.groupby(["station", hourly["datetime"].dt.date], observed=True)["PM2.5"].mean()
share_over_all = (daily_all > LIMIT).mean() * 100
city_daily = hourly.groupby(hourly["datetime"].dt.normalize())["PM2.5"].mean()

st.title(f"Beijing's PM2.5 went over China's daily limit on {share_over_all:.0f}% of days with winter as the worst season")
st.markdown('<p class="dek">For Beijing\'s environmental health officer: hourly readings from 12 monitoring stations, '
            'March 2013 to February 2017.</p>', unsafe_allow_html=True)
day_strip(city_daily.loc[start:period_end])
span = f"in {start:%b %Y}" if start == end else f"from {start:%b %Y} to {end:%b %Y}"
st.caption(f"Each stripe is one day {span}, using the average of all 12 stations. "
           "The colour shows that day's air quality band under China's HJ 633-2012 scale. Use the Period slider to zoom in.")

past, future = st.tabs(["What happened (2013 to 2017)", "What to expect (projection)"])

# ---------- Descriptive view ----------
with past:
    sel =hourly[hourly["station"].isin(picked) & hourly["datetime"].between(start, period_end)]
    if sel.empty:
        st.info("No readings match these filters. Pick at least one station in the sidebar.")
    else:
        daily = sel.groupby(["station", sel["datetime"].dt.date], observed=True)["PM2.5"].mean()
        by_month = sel.groupby("month")["PM2.5"].mean()
        by_station = sel.groupby("station", observed=True)["PM2.5"].mean().sort_values()

        kpi_row([
            ("Mean PM2.5", f"{sel['PM2.5'].mean():.0f} µg/m³", "Average across every hourly reading you selected"),
            ("Days over the limit", f"{(daily > LIMIT).mean() * 100:.0f}%", "Days when PM2.5 was over the 75 µg/m³ daily limit"),
            ("Worst month", MONTHS[by_month.idxmax() - 1], f"Averages {by_month.max():.0f} µg/m³"),
            ("Most polluted station", by_station.index[-1], f"Averages {by_station.iloc[-1]:.0f} µg/m³"),
        ])

        left, right = st.columns(2, gap="large")
        with left:
            st.subheader("PM2.5 peaks every winter")
            trend = sel.set_index("datetime")["PM2.5"].resample("MS").mean().dropna()
            fig = go.Figure(go.Scatter(x=trend.index, y=trend.values, mode="lines+markers", line=dict(color=INK, width=1.5),
                                       marker=dict(size=8, color=band_color(trend.values), line=dict(color=INK, width=1)),
                                       hovertemplate="%{x|%b %Y}: %{y:.0f} µg/m³<extra></extra>"))
            limit_line(fig)
            fig.add_annotation(x=trend.idxmax(), y=trend.max(), text=f"Peak {trend.max():.0f}, {trend.idxmax():%b %Y}",
                               showarrow=False, yanchor="bottom", yshift=8, font=dict(color=INK, size=12))
            base_layout(fig, yaxis_title="Monthly mean PM2.5 (µg/m³)", yaxis_rangemode="tozero",
                        yaxis_range=[0, trend.max() * 1.15])
            show(fig)
            st.caption("A line chart shows change over time. Each dot is one month's average, coloured by its air quality band.")

        with right:
            st.subheader("Urban stations run higher")
            # Rank every station in the chosen period so a single pick still has context; unpicked ones fade.
            ranking = hourly[hourly["datetime"].between(start, period_end)].groupby("station", observed=True)["PM2.5"].mean().sort_values()
            types = hourly.drop_duplicates("station").set_index("station")["station_type"]
            # Direct labels: the highest bar of each type names its type, so no legend is needed.
            first_of = {t: ranking[types[ranking.index] == t].index[-1] for t in ("Urban", "Suburban")}
            labels = [f"{v:.0f} ({types[s].lower()})" if s in first_of.values() else f"{v:.0f}" for s, v in ranking.items()]
            fig = go.Figure(go.Bar(x=ranking.values, y=ranking.index, orientation="h",
                                   marker=dict(color=[INK if types[s] == "Urban" else SUBURB for s in ranking.index],
                                               opacity=[1 if s in picked else 0.3 for s in ranking.index]),
                                   text=labels, textposition="outside", textfont=dict(color=INK),
                                   hovertemplate="%{y}: %{x:.1f} µg/m³<extra></extra>"))
            fig.add_vline(x=LIMIT, line=dict(color=LIMIT_RED, dash="dash", width=1))
            base_layout(fig, xaxis_title="Mean PM2.5 (µg/m³)", hovermode="closest",
                        xaxis_range=[0, max(ranking.max(), LIMIT) * 1.3])
            fig.update_layout(margin=dict(l=8, r=8, t=26, b=8))
            fig.add_annotation(x=LIMIT, y=1, yref="paper", text="Daily limit 75", showarrow=False, xanchor="center",
                               yanchor="bottom", yshift=2, font=dict(color=LIMIT_RED, size=12))
            show(fig)
            st.caption("Bars sorted from highest to lowest rank the 12 stations for the months you chose. Dark bars are urban "
                       "stations and grey bars are suburban. Faded bars are stations you did not pick. The axis starts at zero "
                       "so you can compare bar lengths fairly.")

        left, right = st.columns(2, gap="large")
        with left:
            st.subheader("Worst at night in winter")
            grid = sel.pivot_table(index="month", columns="hour", values="PM2.5", aggfunc="mean").reindex(range(1, 13))
            fig = go.Figure(go.Heatmap(z=grid.values, x=grid.columns, y=MONTHS, colorscale=BLEND, zmin=0, zmax=300,
                                       showscale=False, xgap=1, ygap=1,
                                       hovertemplate="%{y}, %{x}:00: %{z:.0f} µg/m³<extra></extra>"))
            pm, ph = np.unravel_index(np.nanargmax(grid.values), grid.shape)
            fig.add_annotation(x=grid.columns[ph], y=MONTHS[pm], text=f"Peak {grid.values[pm, ph]:.0f}<br>{MONTHS[pm]}, {grid.columns[ph]}:00",
                               ax=0, ay=-38, arrowcolor=INK, arrowwidth=1, font=dict(color=INK, size=12),
                               bgcolor="rgba(255,255,255,0.9)", bordercolor=INK, borderwidth=1)
            base_layout(fig, xaxis_title="Hour of day", yaxis_autorange="reversed", hovermode="closest")
            fig.update_xaxes(dtick=3)
            show(fig)
            st.caption("A heatmap shows two cycles at once, with months down the side and hours across the bottom. "
                       "Darker cells mean more PM2.5, following the colour key at the top.")

        with right:
            st.subheader("East and south winds bring smog")
            wind = sel.groupby("wd", observed=True)["PM2.5"].mean().reindex(WD_ORDER)
            fig = go.Figure(go.Barpolar(r=wind.values, theta=WD_ORDER, marker_color=band_color(wind.values),
                                        marker_line_color="rgba(29,39,51,0.5)", marker_line_width=1,
                                        hovertemplate="From %{theta}: %{r:.0f} µg/m³<extra></extra>"))
            ends = wind.dropna().agg(["idxmax", "idxmin"])  # label the dirtiest and cleanest directions on the chart
            rmax = max(wind.max(), LIMIT) * 1.05
            fig.add_trace(go.Scatterpolar(r=[wind[d] * 0.62 for d in ends], theta=list(ends), mode="text",  # inside the bar, clear of the compass letters
                                          text=[f"<b>{d} {wind[d]:.0f}</b>" for d in ends], textfont=dict(color=INK, size=12),
                                          hoverinfo="skip"))
            base_layout(fig, hovermode="closest",
                        polar=dict(angularaxis=dict(direction="clockwise", rotation=90, linecolor=RULE),
                                   radialaxis=dict(range=[0, max(wind.max(), LIMIT) * 1.05], gridcolor=RULE, angle=45,
                                                   tickangle=45, tickfont=dict(size=10, color=MUTED))))
            show(fig)
            st.caption("A wind rose puts each wind direction where it sits on a compass. A longer bar means more PM2.5 "
                       "when the wind comes from that side. The colour shows the air quality band.")

# ---------- Predictive view ----------
with future:
    st.caption("This tab forecasts the average of all 12 stations, so the Stations and Period filters do not change it.")
    first = proj.iloc[0]
    kpi_row([
        ("Model error (MAPE)", f"{metrics['hw_mape']:.1f}%",
         f"{metrics['baseline_mape'] - metrics['hw_mape']:.1f} points lower than repeating last year's value ({metrics['baseline_mape']:.1f}%)"),
        ("Average miss (MAE)", f"{metrics['hw_mae']:.1f} µg/m³", f"Repeating last year misses by {metrics['baseline_mae']:.1f} on the same 10 months"),
        (f"Projected for {first['month']:%b %Y}", f"{first['projection']:.0f} µg/m³", "Average for the whole city that month"),
        (f"Likely range, {first['month']:%b %Y}", f"{first['lower']:.0f} to {first['upper']:.0f}", "8 in 10 simulated outcomes fall in this range"),
    ])

    st.subheader("Expect PM2.5 to ease from March into summer")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=list(proj["month"]) + list(proj["month"][::-1]), y=list(proj["upper"]) + list(proj["lower"][::-1]),
                             mode="lines", fill="toself", fillcolor="rgba(43,92,138,0.14)", line=dict(width=0), hoverinfo="skip", name="80% range"))
    fig.add_trace(go.Scatter(x=monthly_all["month"], y=monthly_all["pm25"], mode="lines", line=dict(color=INK, width=2), name="Actual",
                             hovertemplate="%{x|%b %Y}: %{y:.0f} µg/m³<extra>Actual</extra>"))
    bridge = pd.concat([monthly_all.tail(1).rename(columns={"pm25": "projection"}), proj[["month", "projection"]]])
    fig.add_trace(go.Scatter(x=bridge["month"], y=bridge["projection"], mode="lines+markers", line=dict(color=MODEL_BLUE, width=2, dash="dash"),
                             name="Projection", hovertemplate="%{x|%b %Y}: %{y:.0f} µg/m³<extra>Projection</extra>"))
    limit_line(fig)
    peak = monthly_all.loc[monthly_all["pm25"].idxmax()]
    fig.add_annotation(x=peak["month"], y=peak["pm25"], text=f"Actual (peak {peak['pm25']:.0f}, {peak['month']:%b %Y})",
                       showarrow=False, xanchor="left", xshift=6, font=dict(color=INK))
    fig.add_annotation(x=proj["month"].iloc[0], y=proj["upper"].iloc[0], text="Projection with 80% range", showarrow=False,
                       xanchor="right", yanchor="bottom", yshift=6, font=dict(color=MODEL_BLUE), bgcolor="rgba(255,255,255,0.85)")
    base_layout(fig, height=380, yaxis_title="Monthly mean PM2.5 (µg/m³)", yaxis_rangemode="tozero")
    show(fig)
    st.caption("The solid line is what happened. The blue dashed line is the forecast, and the shaded band shows "
               "where 8 in 10 simulated outcomes fall.")

    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("Held-out test: closer than repeating last year")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=test["month"], y=test["actual"], mode="lines+markers", line=dict(color=INK, width=2), name="Actual"))
        fig.add_trace(go.Scatter(x=test["month"], y=test["holt_winters"], mode="lines+markers", line=dict(color=MODEL_BLUE, width=2, dash="dash"), name="Holt-Winters"))
        fig.add_trace(go.Scatter(x=test["month"], y=test["seasonal_naive"], mode="lines+markers", line=dict(color=SUBURB, width=2, dash="dot"), name="Same month last year"))
        for name, col, colour in [("Actual", "actual", INK), ("Holt-Winters", "holt_winters", MODEL_BLUE), ("Last year", "seasonal_naive", MUTED)]:
            fig.add_annotation(x=test["month"].iloc[-1], y=test[col].iloc[-1], text=name, showarrow=False, xanchor="left", xshift=8, font=dict(color=colour, size=12))
        base_layout(fig, yaxis_title="Monthly mean PM2.5 (µg/m³)", yaxis_rangemode="tozero", margin=dict(l=8, r=90, t=8, b=8))
        show(fig)
        st.caption("We hid the last 10 months from the model, then compared its forecast with what happened. "
                   "Each line has its own style as well as its own colour.")
    with right:
        st.subheader("Projection table")
        table = proj.assign(Month=proj["month"].dt.strftime("%b %Y"))[["Month", "projection", "lower", "upper"]]
        table.columns = ["Month", "Projected (µg/m³)", "Low", "High"]
        st.dataframe(table.round(0).astype({"Projected (µg/m³)": int, "Low": int, "High": int}), hide_index=True, width="stretch")
        st.caption(f"Model: {metrics['model']}. A monthly average hides short spikes, so use daily forecasts to decide when to send alerts.")

    # The data story ends with an action. Every number is computed here from the full network, so it matches the report.
    st.subheader("What we recommend")
    worst = (daily_all > LIMIT).groupby(level="station").mean().mul(100)
    calm, windy = hourly.loc[hourly["WSPM"] < 1, "PM2.5"].mean(), hourly.loc[hourly["WSPM"] >= 3, "PM2.5"].mean()
    acts = [("Keep alert teams on duty into spring",
             f"The forecast stays at {proj['projection'].iloc[:5].min():.0f} µg/m³ or more every month until {proj['month'].iloc[4]:%B %Y}."),
            ("Watch the urban stations closely",
             f"{worst.idxmax()} went over the daily limit on {worst.max():.0f}% of days, more than any other station."),
            ("Treat calm air as a smog warning",
             f"When the wind was under 1 m/s, PM2.5 averaged {calm:.0f} µg/m³. In wind of 3 m/s or more, it averaged {windy:.0f}.")]
    st.markdown('<div class="acts">' + "".join(f'<div class="act"><p class="h">{h}</p><p>{t}</p></div>' for h, t in acts)
                + "</div>", unsafe_allow_html=True)

st.caption("Source: UCI Beijing Multi-Site Air Quality (Chen, 2017), cleaned in CCS4600_PA_Notebook.ipynb.")
