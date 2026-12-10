from pathlib import Path
import pandas as pd
import altair as alt
import streamlit as st
import qrcode

url = "https://info450-5ks2qgypu9dw8p3xbo7lvw.streamlit.app/"
img = qrcode.make(url)
img.save("streamlit_qr.png")

TEAM = ["Daniel Nguyen", "Ayaan Ali", "Brandon Alvarado", "Leah Ashebir", "Deeksha Reddy Borra"]
AIRPORTS = ["ORD", "DTW", "MSP", "CLE"]
CAUSES = {"CarrierDelay": "Carrier", "WeatherDelay": "Weather", "NASDelay": "National Air System",
          "SecurityDelay": "Security", "LateAircraftDelay": "Late aircraft"}

st.set_page_config(page_title="Great Lakes Flight Reliability", layout="wide")

@st.cache_data
def load():
    df = pd.read_csv(Path(__file__).parent / "data" / "flights_clean.csv", parse_dates=["FlightDate"])
    return df


df = load()

st.title("Cleared for Departure? Great Lakes Flight Reliability")
st.write("INFO 450 · Fall 2026 · Team: " + ", ".join(TEAM))
st.write(
    "Explore how reliably flights leave Chicago O'Hare (ORD), Detroit (DTW), Minneapolis–St. Paul (MSP), "
    "and Cleveland (CLE). Each row in the data is one scheduled departure between August 2025 and July 2026, "
    "from a 60,000-flight random sample of U.S. Bureau of Transportation Statistics data. "
    "A flight is **on time** if it arrived less than 15 minutes late; cancelled and diverted flights are "
    "counted in the cancellation and diversion rates, not in the on-time or delay figures."
)

with st.sidebar:
    st.header("Filters")
    airports = st.multiselect("Origin airport", AIRPORTS, default=AIRPORTS)
    types = st.multiselect("Carrier type", ["Mainline", "Regional", "Low-cost"],
                           default=["Mainline", "Regional", "Low-cost"])
    airline_options = sorted(df.loc[df["CarrierType"].isin(types), "AirlineName"].unique())
    airlines = st.multiselect("Airline", airline_options, default=airline_options)
    dmin, dmax = df["FlightDate"].min().date(), df["FlightDate"].max().date()
    dates = st.slider("Date range", min_value=dmin, max_value=dmax, value=(dmin, dmax), format="MMM D, YYYY")
    hours = st.slider("Scheduled departure hour", 0, 23, (0, 23))

f = df[
    df["Origin"].isin(airports)
    & df["AirlineName"].isin(airlines)
    & df["FlightDate"].dt.date.between(*dates)
    & df["DepHour"].between(*hours)
]
comp = f[f["Completed"] == 1]

if f.empty or comp.empty:
    st.warning("No flights match these filters. Widen the selection in the sidebar.")
    st.stop()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Scheduled flights", f"{len(f):,}")
k2.metric("On-time arrival", f"{100 * (comp['ArrDel15'] == 0).mean():.1f}%")
k3.metric("Cancellation rate", f"{100 * f['Cancelled'].mean():.2f}%")
k4.metric("Median arrival delay", f"{comp['ArrDelay'].median():+.0f} min")
k5.metric("Flights 1+ hour late", f"{100 * (comp['ArrDelay'] >= 60).mean():.1f}%")
if len(comp) < 300:
    st.info(f"Only {len(comp):,} completed flights match — treat the percentages below with caution.")

c1, c2 = st.columns(2)

with c1:
    st.subheader("On-time arrival %, 7-day rolling average")
    daily = (comp.groupby(["FlightDate", "Origin"])["ArrDel15"].apply(lambda s: 100 * (s == 0).mean())
             .unstack())
    daily = daily.asfreq("D").rolling(7, min_periods=3).mean().reset_index()
    daily = daily.melt(id_vars="FlightDate", var_name="Origin", value_name="OnTimePct").dropna()
    chart = (alt.Chart(daily).mark_line(strokeWidth=1.8)
             .encode(x=alt.X("FlightDate:T", title="Date"),
                     y=alt.Y("OnTimePct:Q", title="% on time (7-day avg)", scale=alt.Scale(zero=False)),
                     color=alt.Color("Origin:N", sort=AIRPORTS, title="Airport"),
                     tooltip=[alt.Tooltip("FlightDate:T", title="Date"), "Origin",
                              alt.Tooltip("OnTimePct:Q", format=".1f", title="% on time")])
             .properties(height=320))
    st.altair_chart(chart)

with c2:
    st.subheader("On-time % by scheduled departure hour")
    by_hour = (comp.groupby("DepHour")
               .agg(OnTimePct=("ArrDel15", lambda s: 100 * (s == 0).mean()), Flights=("ArrDel15", "size"))
               .reset_index())
    by_hour = by_hour[by_hour["Flights"] >= 20]
    chart = (alt.Chart(by_hour).mark_bar()
             .encode(x=alt.X("DepHour:O", title="Scheduled departure hour (0–23)"),
                     y=alt.Y("OnTimePct:Q", title="% on time", scale=alt.Scale(domain=[0, 100])),
                     color=alt.Color("OnTimePct:Q", scale=alt.Scale(scheme="redyellowgreen", domain=[55, 95]),
                                     legend=None),
                     tooltip=["DepHour", alt.Tooltip("OnTimePct:Q", format=".1f"), "Flights"])
             .properties(height=320))
    st.altair_chart(chart)

c3, c4 = st.columns(2)

with c3:
    st.subheader("What causes the delays?")
    late = comp[comp["ArrDel15"] == 1]
    if late.empty:
        st.write("No late flights in this selection.")
    else:
        late = late.assign(Month=late["FlightDate"].dt.to_period("M").dt.to_timestamp())
        cause = late.groupby("Month")[list(CAUSES)].sum().rename(columns=CAUSES)
        cause = cause.div(cause.sum(axis=1), axis=0).mul(100).reset_index().melt(
            id_vars="Month", var_name="Cause", value_name="Share")
        chart = (alt.Chart(cause).mark_bar()
                 .encode(x=alt.X("yearmonth(Month):O", title="Month"),
                         y=alt.Y("Share:Q", title="% of delay-cause minutes", stack="normalize",
                                 axis=alt.Axis(format="%")),
                         color=alt.Color("Cause:N", title="Cause"),
                         tooltip=[alt.Tooltip("yearmonth(Month):O", title="Month"), "Cause",
                                  alt.Tooltip("Share:Q", format=".1f", title="% of minutes")])
                 .properties(height=320))
        st.altair_chart(chart)

with c4:
    st.subheader("Arrival delay distribution")
    capped = comp["ArrDelay"].clip(upper=180)
    hist = (pd.DataFrame({"Bin": (capped // 5) * 5})
            .value_counts().rename("Flights").reset_index())
    hist["Status"] = (hist["Bin"] >= 15).map({True: "15+ min late", False: "On time"})
    chart = (alt.Chart(hist).mark_bar()
             .encode(x=alt.X("Bin:Q", title="Arrival delay, minutes (180+ grouped)"),
                     y=alt.Y("Flights:Q", title="Flights"),
                     color=alt.Color("Status:N", scale=alt.Scale(domain=["On time", "15+ min late"],
                                                                 range=["#4c72b0", "#c44e52"]), title=None),
                     tooltip=[alt.Tooltip("Bin:Q", title="Delay bin start (min)"), "Flights"])
             .properties(height=320))
    st.altair_chart(chart)
    
st.subheader("Reliability by airline")


def summarize(g):
    c = g[g["Completed"] == 1]
    return pd.Series({
        "Carrier type": g["CarrierType"].iloc[0],
        "Scheduled": len(g),
        "On-time %": 100 * (c["ArrDel15"] == 0).mean() if len(c) else float("nan"),
        "Cancelled %": 100 * g["Cancelled"].mean(),
        "Median delay (min)": c["ArrDelay"].median(),
        "Mean delay (min)": c["ArrDelay"].mean(),
        "1+ hr late %": 100 * (c["ArrDelay"] >= 60).mean() if len(c) else float("nan"),
    })


table = f.groupby("AirlineName").apply(summarize, include_groups=False)
table["_small"] = table["Scheduled"] < 30
table = table.sort_values(["_small", "On-time %"], ascending=[True, False]).drop(columns="_small")
table["Scheduled"] = table["Scheduled"].astype(int)
st.dataframe(
    table, width="stretch",
    column_config={
        "On-time %": st.column_config.ProgressColumn("On-time %", format="%.1f%%", min_value=0, max_value=100),
        "Cancelled %": st.column_config.NumberColumn(format="%.2f%%"),
        "Median delay (min)": st.column_config.NumberColumn(format="%.0f"),
        "Mean delay (min)": st.column_config.NumberColumn(format="%.1f"),
        "1+ hr late %": st.column_config.NumberColumn(format="%.1f%%"),
    },
)

with st.expander("Worst routes by total delay minutes"):
    routes = (comp.groupby(["Route", "DestCity", "DestState"])
              .agg(Flights=("DelayMinutes", "size"), DelayMinutes=("DelayMinutes", "sum"),
                   OnTimePct=("ArrDel15", lambda s: 100 * (s == 0).mean()))
              .reset_index().sort_values("DelayMinutes", ascending=False).head(15))
    routes["Share of delay minutes %"] = 100 * routes["DelayMinutes"] / comp["DelayMinutes"].sum()
    st.dataframe(routes, width="stretch", hide_index=True,
                 column_config={"OnTimePct": st.column_config.NumberColumn("On-time %", format="%.1f"),
                                "Share of delay minutes %": st.column_config.NumberColumn(format="%.1f"),
                                "DelayMinutes": st.column_config.NumberColumn("Delay minutes", format="%d")})

