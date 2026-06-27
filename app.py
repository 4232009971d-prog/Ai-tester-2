import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="SupplyChainAI — AI Powered Logistics Intelligence",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# THEME / COLORS
# ============================================================
BLUE = "#3D8BFF"
CYAN = "#22D3EE"
PURPLE = "#A78BFA"
GREEN = "#34D399"
AMBER = "#FBBF24"
RED = "#FB7185"
TEXT1 = "#E7ECF5"
TEXT2 = "#9AA7BD"
TEXT3 = "#5C6A82"
BG = "#090C12"
PANEL = "#10141D"

STATUS_COLOR = {
    "Delivered": GREEN,
    "Shipped": CYAN,
    "Pending": AMBER,
    "Cancelled": RED,
}

# ============================================================
# CUSTOM CSS — dark / electric-blue theme on top of Streamlit
# ============================================================
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

html, body, [class*="css"]  {{
    font-family: 'Inter', sans-serif;
}}

.stApp {{
    background:
        radial-gradient(circle at 15% 0%, rgba(61,139,255,0.10), transparent 45%),
        radial-gradient(circle at 85% 10%, rgba(167,139,250,0.08), transparent 40%),
        radial-gradient(circle at 50% 100%, rgba(34,211,238,0.06), transparent 50%),
        {BG};
    color: {TEXT1};
}}

section[data-testid="stSidebar"] {{
    background: rgba(10,13,19,0.92);
    border-right: 1px solid rgba(255,255,255,0.07);
}}

h1, h2, h3 {{
    font-weight: 700 !important;
    letter-spacing: -0.01em;
}}

/* KPI metric cards */
div[data-testid="stMetric"] {{
    background: rgba(18, 23, 34, 0.65);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px;
    padding: 16px 18px 12px 18px;
    backdrop-filter: blur(10px);
}}
div[data-testid="stMetricLabel"] {{
    color: {TEXT2} !important;
    font-size: 12.5px !important;
    font-weight: 500 !important;
}}
div[data-testid="stMetricValue"] {{
    font-family: 'JetBrains Mono', monospace !important;
    color: {TEXT1} !important;
    font-size: 24px !important;
}}

/* Brand header */
.scai-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 0 18px 0;
}}
.scai-brand-mark {{
    width: 36px; height: 36px; border-radius: 10px;
    background: linear-gradient(135deg, {BLUE}, {PURPLE} 60%, {CYAN});
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
    box-shadow: 0 6px 18px -4px rgba(61,139,255,0.5);
}}
.scai-brand-name {{
    font-weight: 800; font-size: 17px; color: {TEXT1}; letter-spacing: -0.01em;
}}
.scai-brand-name span {{ color: {CYAN}; }}
.scai-brand-tag {{
    font-size: 10.5px; color: {TEXT3}; margin-top: 1px;
}}

/* AI status chip */
.scai-status-chip {{
    display: inline-flex; align-items: center; gap: 8px;
    padding: 7px 14px; border-radius: 20px;
    background: linear-gradient(90deg, rgba(167,139,250,0.16), rgba(34,211,238,0.10));
    border: 1px solid rgba(167,139,250,0.32);
    font-size: 12.5px; font-weight: 600; color: {TEXT1};
}}
.scai-dot {{
    width: 7px; height: 7px; border-radius: 50%; background: {CYAN};
    box-shadow: 0 0 8px {CYAN};
    display: inline-block;
}}

/* Glass section wrapper */
.scai-glass {{
    background: rgba(18, 23, 34, 0.6);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 18px;
    padding: 18px 20px;
    margin-bottom: 4px;
}}
.scai-glass h4 {{
    margin: 0 0 12px 0;
    font-size: 14px;
    font-weight: 700;
    color: {TEXT1};
}}
.scai-glass .sub {{
    font-size: 11px; color: {TEXT3}; font-weight: 500; margin-top: -10px; margin-bottom: 14px;
}}

/* Status pill in table */
.scai-pill {{
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 11px; font-weight: 600; padding: 3px 9px; border-radius: 20px;
}}

/* Chat bubbles */
.scai-chat-user {{
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px; border-top-right-radius: 4px;
    padding: 10px 14px; font-size: 13px; margin: 6px 0; color: {TEXT1};
}}
.scai-chat-ai {{
    background: rgba(167,139,250,0.09);
    border: 1px solid rgba(167,139,250,0.2);
    border-radius: 12px; border-top-left-radius: 4px;
    padding: 10px 14px; font-size: 13px; margin: 6px 0; color: {TEXT1};
}}

/* Hide Streamlit chrome */
#MainMenu {{visibility: hidden;}}
footer {{visibility: hidden;}}
header[data-testid="stHeader"] {{background: transparent;}}
</style>
""", unsafe_allow_html=True)


# ============================================================
# DATA LOADING — supports the bundled file OR any uploaded spreadsheet
# with the same headers
# ============================================================
REQUIRED_COLUMNS = ["Order ID", "Date", "Item", "Quantity", "Status", "Customer", "Region", "Revenue"]


def process_orders(df: pd.DataFrame) -> pd.DataFrame:
    """Validate columns and add derived fields. Raises ValueError if columns don't match."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}")
    df = df[REQUIRED_COLUMNS].copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    return df


@st.cache_data
def load_default_orders():
    path = Path(__file__).parent / "data" / "orders.xlsx"
    return process_orders(pd.read_excel(path))


# ============================================================
# SIDEBAR — navigation + file uploader
# ============================================================
with st.sidebar:
    st.markdown(f"""
    <div class="scai-brand">
        <div class="scai-brand-mark">📦</div>
        <div>
            <div class="scai-brand-name">Supply<span>Chain</span>AI</div>
            <div class="scai-brand-tag">AI Powered Logistics Intelligence</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigate",
        ["📊 Dashboard", "📦 Orders", "🤖 AI Copilot"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("**Data source**")
    uploaded_file = st.file_uploader(
        "Upload a spreadsheet (.xlsx / .csv) with the same columns",
        type=["xlsx", "csv"],
        help=f"Required columns: {', '.join(REQUIRED_COLUMNS)}",
    )

    if uploaded_file is not None:
        try:
            if uploaded_file.name.lower().endswith(".csv"):
                raw_df = pd.read_csv(uploaded_file)
            else:
                raw_df = pd.read_excel(uploaded_file)
            df = process_orders(raw_df)
            st.success(f"Loaded {len(df):,} rows from {uploaded_file.name}")
        except ValueError as e:
            st.error(f"⚠️ {e}")
            st.caption("Falling back to the default dataset below.")
            df = load_default_orders()
        except Exception as e:
            st.error(f"⚠️ Couldn't read that file: {e}")
            st.caption("Falling back to the default dataset below.")
            df = load_default_orders()
    else:
        df = load_default_orders()
        st.caption("Using bundled sample data — upload your own above anytime.")

    st.markdown("---")
    st.markdown(f"""
    <div style="font-size:11.5px; color:{TEXT2}; display:flex; align-items:center; gap:8px;">
        <span style="width:7px;height:7px;border-radius:50%;background:{GREEN};display:inline-block;"></span>
        Live data: {len(df):,} orders loaded
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**Filters**")
    region_filter = st.multiselect("Region", options=sorted(df["Region"].unique()), default=[])
    status_filter = st.multiselect("Status", options=sorted(df["Status"].unique()), default=[])
    item_filter = st.multiselect("Item", options=sorted(df["Item"].unique()), default=[])

# ============================================================
# COMPUTED AGGREGATES — real group-bys, recomputed for whichever
# dataset is currently active (default or uploaded)
# ============================================================
total_orders = len(df)
total_revenue = df["Revenue"].sum()
total_units = df["Quantity"].sum()
avg_order_value = df["Revenue"].mean()

status_counts = df["Status"].value_counts()
status_revenue = df.groupby("Status")["Revenue"].sum()

delivered = status_counts.get("Delivered", 0)
shipped = status_counts.get("Shipped", 0)
pending = status_counts.get("Pending", 0)
cancelled = status_counts.get("Cancelled", 0)

fulfillment_rate = (delivered + shipped) / total_orders * 100 if total_orders else 0
cancel_rate = cancelled / total_orders * 100 if total_orders else 0

region_revenue = df.groupby("Region")["Revenue"].sum().sort_values(ascending=False)
item_stats = df.groupby("Item").agg(revenue=("Revenue", "sum"), qty=("Quantity", "sum"), count=("Order ID", "count")).sort_values("revenue", ascending=False)
customer_stats = df.groupby("Customer").agg(
    revenue=("Revenue", "sum"),
    count=("Order ID", "count"),
    delivered=("Status", lambda s: (s == "Delivered").sum()),
).sort_values("revenue", ascending=False)

monthly = df.groupby("Month").agg(revenue=("Revenue", "sum"), count=("Order ID", "count")).sort_index()
months = monthly.index.tolist()
if len(months) >= 2:
    mom_change = (monthly["revenue"].iloc[-1] - monthly["revenue"].iloc[-2]) / monthly["revenue"].iloc[-2] * 100
else:
    mom_change = 0.0

# Apply global filters
filtered_df = df.copy()
if region_filter:
    filtered_df = filtered_df[filtered_df["Region"].isin(region_filter)]
if status_filter:
    filtered_df = filtered_df[filtered_df["Status"].isin(status_filter)]
if item_filter:
    filtered_df = filtered_df[filtered_df["Item"].isin(item_filter)]


# ============================================================
# HEADER ROW
# ============================================================
hcol1, hcol2 = st.columns([3, 1])
with hcol1:
    st.markdown("## Operations Dashboard")
    st.caption("Live metrics computed from Sample_Orders_1200.xlsx")
with hcol2:
    st.markdown(
        f'<div style="text-align:right; padding-top:14px;">'
        f'<span class="scai-status-chip"><span class="scai-dot"></span>AI Assistant: Online</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

st.markdown("")

# ============================================================
# PAGE: DASHBOARD
# ============================================================
if page == "📊 Dashboard":

    # --- KPI ROW ---
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Total Orders", f"{total_orders:,}")
    k2.metric("Total Revenue", f"${total_revenue:,.0f}")
    k3.metric("Fulfillment Rate", f"{fulfillment_rate:.1f}%")
    k4.metric("Cancellation Rate", f"{cancel_rate:.1f}%")
    k5.metric("Avg Order Value", f"${avg_order_value:,.0f}")
    k6.metric("Units Shipped", f"{total_units:,}")

    st.markdown("")

    # --- STATUS BREAKDOWN ---
    st.markdown('<div class="scai-glass">', unsafe_allow_html=True)
    st.markdown("#### Order Status Breakdown")
    sc1, sc2, sc3, sc4 = st.columns(4)
    status_icons = {"Delivered": "✅", "Shipped": "🚚", "Pending": "⏳", "Cancelled": "❌"}
    for col, s in zip([sc1, sc2, sc3, sc4], ["Delivered", "Shipped", "Pending", "Cancelled"]):
        with col:
            st.markdown(
                f'<div style="padding:14px; border-radius:14px; background:rgba(255,255,255,0.03); '
                f'border:1px solid rgba(255,255,255,0.07);">'
                f'<div style="font-size:22px;">{status_icons[s]}</div>'
                f'<div style="font-family:\'JetBrains Mono\',monospace; font-size:20px; font-weight:700; margin-top:6px;">'
                f'{status_counts.get(s, 0)}</div>'
                f'<div style="font-size:11px; color:{TEXT3};">{s} · ${status_revenue.get(s, 0):,.0f}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("")

    # --- REVENUE TREND + REGION ---
    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="scai-glass">', unsafe_allow_html=True)
        st.markdown(f"#### Monthly Revenue Trend &nbsp; <span style='font-size:12px; font-family:monospace; color:{GREEN if mom_change >= 0 else RED};'>{'▲' if mom_change >= 0 else '▼'} {abs(mom_change):.1f}% MoM</span>", unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=monthly.index, y=monthly["revenue"],
            marker_color=BLUE, marker_line_width=0,
        ))
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEXT2, family="Inter"),
            margin=dict(l=0, r=0, t=10, b=0), height=260,
            xaxis=dict(showgrid=False, color=TEXT3),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", color=TEXT3, tickprefix="$"),
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="scai-glass">', unsafe_allow_html=True)
        st.markdown("#### Revenue by Region")
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=region_revenue.values, y=region_revenue.index, orientation="h",
            marker_color=CYAN, marker_line_width=0,
        ))
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEXT2, family="Inter"),
            margin=dict(l=0, r=0, t=10, b=0), height=260,
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", color=TEXT3, tickprefix="$"),
            yaxis=dict(showgrid=False, color=TEXT2, autorange="reversed"),
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # --- PRODUCT + CUSTOMERS ---
    col3, col4 = st.columns(2)

    with col3:
        st.markdown('<div class="scai-glass">', unsafe_allow_html=True)
        st.markdown("#### Revenue by Product")
        colors_seq = [CYAN, BLUE, PURPLE, GREEN, AMBER]
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=item_stats.index, y=item_stats["revenue"],
            marker_color=colors_seq[:len(item_stats)], marker_line_width=0,
        ))
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEXT2, family="Inter"),
            margin=dict(l=0, r=0, t=10, b=0), height=260,
            xaxis=dict(showgrid=False, color=TEXT3),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", color=TEXT3, tickprefix="$"),
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col4:
        st.markdown('<div class="scai-glass">', unsafe_allow_html=True)
        st.markdown("#### Top Customers")
        for name, row in customer_stats.head(6).iterrows():
            pct = row["revenue"] / customer_stats["revenue"].max() * 100
            st.markdown(
                f'<div style="display:flex; align-items:center; gap:10px; padding:8px 0;">'
                f'<div style="width:30px;height:30px;border-radius:8px;background:{PURPLE}22;color:{PURPLE};'
                f'display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;flex-shrink:0;">'
                f'{name[:2].upper()}</div>'
                f'<div style="flex:1; min-width:0;">'
                f'<div style="font-size:12.5px; font-weight:600;">{name}</div>'
                f'<div style="font-size:10.5px; color:{TEXT3};">{row["count"]} orders · {row["delivered"]} delivered</div>'
                f'</div>'
                f'<div style="font-family:\'JetBrains Mono\',monospace; font-weight:700; font-size:13px;">${row["revenue"]:,.0f}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    # --- INVENTORY MIX DONUT ---
    st.markdown('<div class="scai-glass">', unsafe_allow_html=True)
    st.markdown("#### Order Mix by Status")
    fig = go.Figure(data=[go.Pie(
        labels=status_counts.index, values=status_counts.values, hole=0.6,
        marker=dict(colors=[STATUS_COLOR.get(s, TEXT3) for s in status_counts.index]),
        textfont=dict(color=TEXT1, family="Inter"),
    )])
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT2, family="Inter"),
        margin=dict(l=0, r=0, t=10, b=0), height=300,
        legend=dict(orientation="h", y=-0.1),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================
# PAGE: ORDERS TABLE
# ============================================================
elif page == "📦 Orders":
    st.markdown(f"#### Orders <span style='color:{TEXT3}; font-weight:500; font-size:14px;'>({len(filtered_df):,} matching)</span>", unsafe_allow_html=True)

    search = st.text_input("Search order ID, customer, or item", placeholder="e.g. ORD00001, Rasonic, Kettle…")
    if search:
        s = search.lower()
        filtered_df = filtered_df[
            filtered_df["Order ID"].str.lower().str.contains(s)
            | filtered_df["Customer"].str.lower().str.contains(s)
            | filtered_df["Item"].str.lower().str.contains(s)
        ]

    display_df = filtered_df.sort_values("Date", ascending=False).copy()
    display_df["Date"] = display_df["Date"].dt.strftime("%Y-%m-%d")
    display_df["Revenue"] = display_df["Revenue"].map(lambda v: f"${v:,.2f}")

    st.dataframe(
        display_df[["Order ID", "Date", "Item", "Quantity", "Status", "Customer", "Region", "Revenue"]],
        use_container_width=True,
        height=520,
        hide_index=True,
    )

    csv = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇ Export filtered orders as CSV", csv, "orders_export.csv", "text/csv")


# ============================================================
# PAGE: AI COPILOT — powered by the Claude API
# ============================================================
elif page == "🤖 AI Copilot":
    st.markdown("#### AI Logistics Copilot")

    api_key = st.secrets.get("ANTHROPIC_API_KEY", "") if hasattr(st, "secrets") else ""
    ai_ready = ANTHROPIC_AVAILABLE and bool(api_key)

    if ai_ready:
        st.caption("🟢 Online · powered by Claude · reasoning over your live dataset")
    else:
        st.caption("🟡 Running in limited mode — no Anthropic API key configured yet")
        with st.expander("⚙️ How to enable the real AI"):
            st.markdown(
                "1. Get an API key from **console.anthropic.com**\n"
                "2. In Streamlit Cloud: open your app → **Settings → Secrets**\n"
                "3. Add a line:\n"
                "```\nANTHROPIC_API_KEY = \"sk-ant-...\"\n```\n"
                "4. Save — the app restarts automatically and the AI Copilot goes live.\n\n"
                "Running locally? Create a file `.streamlit/secrets.toml` with the same line."
            )

    def build_data_summary() -> str:
        """A compact, numbers-only summary of the current dataset for Claude to reason over.
        We send aggregates, not all raw rows, to keep this fast and cheap."""
        lines = []
        lines.append(f"Total orders: {total_orders}")
        lines.append(f"Total revenue: ${total_revenue:,.2f}")
        lines.append(f"Average order value: ${avg_order_value:,.2f}")
        lines.append(f"Total units sold: {int(total_units)}")
        lines.append(f"Fulfillment rate (Delivered+Shipped): {fulfillment_rate:.1f}%")
        lines.append(f"Cancellation rate: {cancel_rate:.1f}%")
        lines.append("")
        lines.append("Orders by status (count, revenue):")
        for s, cnt in status_counts.items():
            lines.append(f"  {s}: {cnt} orders, ${status_revenue.get(s, 0):,.2f}")
        lines.append("")
        lines.append("Revenue by region (high to low):")
        for r, v in region_revenue.items():
            lines.append(f"  {r}: ${v:,.2f}")
        lines.append("")
        lines.append("Revenue by product:")
        for item, row in item_stats.iterrows():
            lines.append(f"  {item}: ${row['revenue']:,.2f} revenue, {int(row['qty'])} units, {int(row['count'])} orders")
        lines.append("")
        lines.append("Top customers (up to 10, by revenue):")
        for name, row in customer_stats.head(10).iterrows():
            lines.append(f"  {name}: ${row['revenue']:,.2f}, {int(row['count'])} orders, {int(row['delivered'])} delivered")
        lines.append("")
        lines.append("Monthly revenue trend:")
        for m, row in monthly.iterrows():
            lines.append(f"  {m}: ${row['revenue']:,.2f} ({int(row['count'])} orders)")
        return "\n".join(lines)

    SYSTEM_PROMPT = """You are the AI Logistics Copilot embedded in a SupplyChainAI dashboard.
You answer questions about a company's order data using ONLY the summary statistics provided
to you below — never invent numbers that aren't derivable from this summary.

Rules:
- Be concise: 2-5 sentences for most answers, longer only if the question needs a breakdown.
- Use concrete numbers from the data (with $ and % formatting) rather than vague language.
- If the question can't be answered from the summary provided, say so plainly and suggest
  what kind of question you *can* answer (e.g. revenue, status breakdowns, top performers, trends).
- Do not give supply-chain advice beyond what the data supports — you're a data analyst, not a
  consultant inventing strategy.
- Format with markdown (bold for key numbers) since the chat renders markdown.

Current dataset summary:
"""

    def answer_with_claude(question: str, history: list) -> str:
        client = anthropic.Anthropic(api_key=api_key)
        data_summary = build_data_summary()
        messages = []
        for role, text in history[-8:]:  # last few turns for context, keep it cheap
            messages.append({"role": "user" if role == "user" else "assistant", "content": text})
        messages.append({"role": "user", "content": question})
        try:
            resp = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=600,
                system=SYSTEM_PROMPT + data_summary,
                messages=messages,
            )
            return "".join(block.text for block in resp.content if hasattr(block, "text"))
        except Exception as e:
            return f"⚠️ Couldn't reach Claude right now ({e}). Check your API key in Streamlit secrets."

    def answer_fallback(q_raw: str) -> str:
        """Keyword-based fallback used only when no API key is configured."""
        q = q_raw.lower().strip()
        if "pending" in q:
            rev = status_revenue.get("Pending", 0)
            return f"Found **{pending}** pending orders worth **${rev:,.0f}**."
        if "cancel" in q:
            rev = status_revenue.get("Cancelled", 0)
            return f"**{cancelled}** orders ({cancel_rate:.1f}% of total) are cancelled, representing **${rev:,.0f}** in lost revenue."
        if "delivered" in q:
            rev = status_revenue.get("Delivered", 0)
            return f"**{delivered}** orders have been delivered, totaling **${rev:,.0f}**."
        if "shipped" in q or "transit" in q:
            rev = status_revenue.get("Shipped", 0)
            return f"**{shipped}** orders are currently shipped, worth **${rev:,.0f}**."
        if "top region" in q or ("region" in q and "revenue" in q):
            top = region_revenue.index[0]
            ranking = ", ".join(f"{r} (${v:,.0f})" for r, v in region_revenue.items())
            return f"**{top}** leads all regions with **${region_revenue.iloc[0]:,.0f}** in revenue.\n\nFull ranking: {ranking}"
        if "top item" in q or "best sell" in q or "top product" in q:
            top = item_stats.index[0]
            row = item_stats.iloc[0]
            return f"**{top}** is the top performer with **${row['revenue']:,.0f}** across {int(row['count'])} orders ({int(row['qty'])} units)."
        if "top customer" in q or "best customer" in q:
            top = customer_stats.index[0]
            row = customer_stats.iloc[0]
            return f"**{top}** is the top customer by revenue: **${row['revenue']:,.0f}** across {int(row['count'])} orders."
        if "total revenue" in q or "how much revenue" in q:
            return f"Total revenue across all {total_orders:,} orders is **${total_revenue:,.2f}**, averaging **${avg_order_value:,.0f}** per order."
        if "fulfil" in q:
            return f"Fulfillment rate (Delivered + Shipped) is **{fulfillment_rate:.1f}%**. Cancellation rate is **{cancel_rate:.1f}%**."
        if "trend" in q or "month" in q:
            direction = "up" if mom_change >= 0 else "down"
            return f"Revenue is **{direction} {abs(mom_change):.1f}%** month-over-month ({months[-2]} → {months[-1]})."
        return ("I can answer from the live order dataset — try \"show pending orders\", "
                "\"top region by revenue\", \"top customer\", or \"fulfillment rate\".\n\n"
                "💡 *Add an Anthropic API key (see the box above) to ask me anything in plain English.*")

    def answer_query(question: str, history: list) -> str:
        if ai_ready:
            return answer_with_claude(question, history)
        return answer_fallback(question)

    if "chat_log" not in st.session_state:
        opener = (
            "Hi, I'm your Logistics Copilot. I can reason over your live order data — "
            "ask me almost anything about revenue, regions, customers, products, or trends."
            if ai_ready else
            "Hi, I'm your Logistics Copilot, currently running in limited mode (no API key yet). "
            "Try \"show pending orders\", \"top region by revenue\", or add an API key above to unlock full AI."
        )
        st.session_state.chat_log = [("ai", opener)]

    for role, text in st.session_state.chat_log:
        css_class = "scai-chat-ai" if role == "ai" else "scai-chat-user"
        speaker = "🤖 AI" if role == "ai" else "🧑 You"
        st.markdown(f'<div class="{css_class}"><b>{speaker}:</b><br>{text}</div>', unsafe_allow_html=True)

    qcol1, qcol2, qcol3 = st.columns(3)
    quick_questions = ["Show pending orders", "Top region by revenue", "Fulfillment rate"]
    for col, q in zip([qcol1, qcol2, qcol3], quick_questions):
        if col.button(q, use_container_width=True):
            st.session_state.chat_log.append(("user", q))
            with st.spinner("Thinking…"):
                reply = answer_query(q, st.session_state.chat_log[:-1])
            st.session_state.chat_log.append(("ai", reply))
            st.rerun()

    user_input = st.chat_input("Ask anything about your orders…" if ai_ready else "Ask about your orders…")
    if user_input:
        st.session_state.chat_log.append(("user", user_input))
        with st.spinner("Thinking…"):
            reply = answer_query(user_input, st.session_state.chat_log[:-1])
        st.session_state.chat_log.append(("ai", reply))
        st.rerun()
