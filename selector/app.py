import base64
import io
import os
import re
import streamlit as st
import duckdb
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
PARQUET_FILE = os.path.join(SCRIPT_DIR, "bps_data.parquet").replace(os.sep, "/")
LOGO_WEBP = os.path.join(BASE_DIR, "IVO.webp")
LOGO_PNG = os.path.join(BASE_DIR, "IVO.png")
MAX_TABLE_OPTIONS = 500
MAX_EXPORT_TABLES = 2500

st.set_page_config(
    page_title="Selector & Exporter Data Statistik BPS — SUPEX",
    page_icon=LOGO_PNG if os.path.exists(LOGO_PNG) else None,
    layout="wide",
    initial_sidebar_state="collapsed"
)

if "ui_mode" not in st.session_state:
    st.session_state["ui_mode"] = "ui1"


def toggle_ui_mode():
    st.session_state["ui_mode"] = "ui2" if st.session_state["ui_mode"] == "ui1" else "ui1"


THEMES = {
    "ui1": {
        "name": "Mode 1: Krem & Oranye",
        "next_label": "Switch ke Mode 2 (Teal & Hijau)",
        "surface": "#EDE2C8",
        "card": "#F6EFE0",
        "card_alt": "#E5D7B8",
        "card_hover": "#D9C7A1",
        "input_bg": "#EDE2C8",
        "outline": "#1C1917",
        "outline_subtle": "#C4B492",
        "primary": "#FF6B00",
        "primary_hover": "#FF7817",
        "on_primary": "#1C1917",
        "primary_container": "#FFE4CC",
        "on_primary_container": "#4A1D00",
        "secondary": "#1C1917",
        "secondary_hover": "#292524",
        "on_secondary": "#F6EFE0",
        "on_surface": "#1C1917",
        "on_surface_variant": "#44403C",
        "on_card": "#1C1917",
        "on_card_variant": "#57534E",
        "shadow_lg": "#1C1917",
        "shadow_md": "#1C1917",
        "shadow_sm": "#1C1917",
        "shadow_accent": "#FF6B00",
        "btn_primary_shadow": "#1C1917",
        "btn_secondary_shadow": "#FF6B00",
        "svg_stroke": "#FF6B00",
        "engine_icon": "#1C1917",
        "info_icon": "#FF6B00",
        "success": "#147B3B",
        "tag_bg": "#FF6B00",
        "tag_text": "#FFFFFF",
    },
    "ui2": {
        "name": "Mode 2: Teal & Hijau",
        "next_label": "Switch ke Mode 1 (Krem & Oranye)",
        "surface": "#0E6B73",
        "card": "#FFFFFF",
        "card_alt": "#E6F4EA",
        "card_hover": "#D1FAE5",
        "input_bg": "#FFFFFF",
        "outline": "#062E32",
        "outline_subtle": "#94A3B8",
        "primary": "#10B981",
        "primary_hover": "#34D399",
        "on_primary": "#052E16",
        "primary_container": "#D1FAE5",
        "on_primary_container": "#064E3B",
        "secondary": "#052E16",
        "secondary_hover": "#064E3B",
        "on_secondary": "#FFFFFF",
        "on_surface": "#FFFFFF",
        "on_surface_variant": "#CCFBF1",
        "on_card": "#0F172A",
        "on_card_variant": "#475569",
        "shadow_lg": "#042326",
        "shadow_md": "#042326",
        "shadow_sm": "#062E32",
        "shadow_accent": "#10B981",
        "btn_primary_shadow": "#042326",
        "btn_secondary_shadow": "#10B981",
        "svg_stroke": "#10B981",
        "engine_icon": "#065F46",
        "info_icon": "#5EEAD4",
        "success": "#059669",
        "tag_bg": "#1B4D3E",
        "tag_text": "#FFFFFF",
    },
}

t = THEMES[st.session_state["ui_mode"]]

CUSTOM_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@600;700;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Lato:wght@400;700&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Source+Code+Pro:wght@600&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block');

html, body, .stApp {{
    background-color: {t["surface"]} !important;
    color: {t["on_surface"]} !important;
    font-family: 'Lato', sans-serif !important;
}}

h1, h2, h3, h4, .font-headline, .font-label {{
    font-family: 'Poppins', sans-serif !important;
}}

.font-mono {{
    font-family: 'Source Code Pro', monospace !important;
}}

.material-symbols-outlined {{
    font-family: 'Material Symbols Outlined' !important;
    font-weight: normal;
    font-style: normal;
    display: inline-block;
    line-height: 1;
    vertical-align: middle;
}}

header[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
.stAppDeployButton,
#MainMenu,
footer {{
    display: none !important;
    visibility: hidden !important;
    height: 0 !important;
}}

.block-container {{
    max-width: 1152px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 4rem !important;
}}

/* Header Card */
.brutal-header {{
    background-color: {t["card"]};
    border: 2px solid {t["outline"]};
    border-radius: 12px;
    box-shadow: 6px 6px 0px {t["shadow_lg"]};
    padding: 24px;
    margin-bottom: 28px;
}}

.brutal-badge {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background-color: {t["primary"]};
    color: {t["on_primary"]};
    border: 2px solid {t["outline"]};
    border-radius: 6px;
    box-shadow: 3px 3px 0px {t["shadow_sm"]};
    padding: 4px 12px;
    font-family: 'Poppins', sans-serif !important;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}}

.engine-card {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    width: 100%;
    background-color: {t["card_alt"]};
    border: 2px solid {t["outline"]};
    border-radius: 8px;
    box-shadow: 3px 3px 0px {t["shadow_accent"]};
    padding: 10px 14px;
    box-sizing: border-box;
}}

/* Filter & Header Container Cards */
.st-key-card_header {{
    background-color: {t["card"]} !important;
    border: 2px solid {t["outline"]} !important;
    border-radius: 12px !important;
    box-shadow: 6px 6px 0px {t["shadow_lg"]} !important;
    padding: 24px !important;
    margin-bottom: 24px !important;
}}

.st-key-card_wilayah,
.st-key-card_filter {{
    background-color: {t["card"]} !important;
    border: 2px solid {t["outline"]} !important;
    border-radius: 12px !important;
    box-shadow: 4px 4px 0px {t["shadow_md"]} !important;
    padding: 20px 24px !important;
}}

.card-section-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding-bottom: 12px;
    margin-bottom: 8px;
    border-bottom: 2px solid {t["outline_subtle"]};
}}

.card-section-icon {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background-color: {t["primary_container"]};
    color: {t["on_primary_container"]};
    border: 2px solid {t["outline"]};
    border-radius: 6px;
    padding: 5px;
}}

/* Labels */
[data-testid="stWidgetLabel"] p {{
    font-family: 'Lato', sans-serif !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    color: {t["on_card"]} !important;
}}

/* Inputs & Multiselects */
div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {{
    background-color: {t["input_bg"]} !important;
    border: 2px solid {t["outline"]} !important;
    border-radius: 8px !important;
    box-shadow: 3px 3px 0px {t["shadow_sm"]} !important;
    color: {t["on_card"]} !important;
    min-height: 46px !important;
    transition: box-shadow 0.1s ease-out !important;
}}

div[data-baseweb="select"] > div:focus-within,
div[data-baseweb="input"] > div:focus-within {{
    border-color: {t["outline"]} !important;
    box-shadow: 3px 3px 0px {t["shadow_accent"]} !important;
}}

div[data-baseweb="select"] input,
div[data-baseweb="input"] input,
div[data-baseweb="select"] [data-testid="stMarkdownContainer"],
div[data-baseweb="select"] span {{
    color: {t["on_card"]} !important;
    font-family: 'Lato', sans-serif !important;
    font-size: 14px !important;
}}

div[data-baseweb="select"] input::placeholder,
div[data-baseweb="input"] input::placeholder {{
    color: {t["on_card_variant"]} !important;
    opacity: 1 !important;
}}

div[data-baseweb="select"] svg {{
    fill: {t["on_card"]} !important;
}}

/* Selected Tags */
html body .stApp [data-baseweb="select"] [data-baseweb="tag"],
html body .stApp [data-baseweb="tag"] {{
    background: {t["tag_bg"]} !important;
    background-color: {t["tag_bg"]} !important;
    color: {t["tag_text"]} !important;
    border: 2px solid {t["outline"]} !important;
    border-radius: 6px !important;
    font-family: 'Poppins', sans-serif !important;
    font-size: 12px !important;
    font-weight: 700 !important;
}}

html body .stApp [data-baseweb="select"] [data-baseweb="tag"] *,
html body .stApp [data-baseweb="tag"] * {{
    color: {t["tag_text"]} !important;
    font-family: 'Poppins', sans-serif !important;
    font-size: 12px !important;
    font-weight: 700 !important;
}}

html body .stApp [data-baseweb="select"] [data-baseweb="tag"] svg,
html body .stApp [data-baseweb="tag"] svg {{
    fill: {t["tag_text"]} !important;
    color: {t["tag_text"]} !important;
}}

/* Dropdown Popover */
div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
div[data-baseweb="menu"],
ul[role="listbox"] {{
    background-color: {t["card"]} !important;
}}

ul[role="listbox"] {{
    border: 2px solid {t["outline"]} !important;
    box-shadow: 4px 4px 0px {t["shadow_md"]} !important;
}}

ul[role="listbox"] li {{
    background-color: {t["card"]} !important;
    color: {t["on_card"]} !important;
}}

ul[role="listbox"] li * {{
    color: {t["on_card"]} !important;
}}

ul[role="listbox"] li:hover,
ul[role="listbox"] li:hover * {{
    background-color: {t["primary_container"]} !important;
    color: {t["on_primary_container"]} !important;
}}

/* Primary Button */
.stButton > button {{
    background-color: {t["primary"]} !important;
    color: {t["on_primary"]} !important;
    border: 2px solid {t["outline"]} !important;
    border-radius: 8px !important;
    box-shadow: 4px 4px 0px {t["btn_primary_shadow"]} !important;
    font-family: 'Poppins', sans-serif !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    padding: 12px 24px !important;
    transition: transform 0.1s ease-out, box-shadow 0.1s ease-out !important;
}}

.stButton > button:hover {{
    background-color: {t["primary_hover"]} !important;
    transform: translate(-1px, -1px) !important;
    box-shadow: 5px 5px 0px {t["btn_primary_shadow"]} !important;
}}

.stButton > button:active {{
    transform: translate(3px, 3px) !important;
    box-shadow: 1px 1px 0px {t["btn_primary_shadow"]} !important;
}}

/* Download Button */
.stDownloadButton > button {{
    background-color: {t["secondary"]} !important;
    color: {t["on_secondary"]} !important;
    border: 2px solid {t["outline"]} !important;
    border-radius: 8px !important;
    box-shadow: 4px 4px 0px {t["btn_secondary_shadow"]} !important;
    font-family: 'Poppins', sans-serif !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    padding: 14px 24px !important;
    transition: transform 0.1s ease-out, box-shadow 0.1s ease-out !important;
}}

.stDownloadButton > button:hover {{
    background-color: {t["secondary_hover"]} !important;
    transform: translate(-1px, -1px) !important;
    box-shadow: 5px 5px 0px {t["btn_secondary_shadow"]} !important;
}}

.stDownloadButton > button:active {{
    transform: translate(3px, 3px) !important;
    box-shadow: 1px 1px 0px {t["btn_secondary_shadow"]} !important;
}}

/* Dashed Divider */
.brutal-divider {{
    border: 0;
    border-top: 2px dashed {t["outline_subtle"]};
    margin: 24px 0 16px 0;
}}

/* Status Banner */
.brutal-status {{
    background-color: {t["card"]};
    border: 2px solid {t["outline"]};
    border-radius: 12px;
    box-shadow: 3px 3px 0px {t["shadow_accent"]};
    padding: 16px 24px;
    margin: 18px 0;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
}}

/* Expander & Table */
[data-testid="stExpander"] {{
    background-color: {t["card"]} !important;
    border: 2px solid {t["outline"]} !important;
    border-radius: 12px !important;
    box-shadow: 4px 4px 0px {t["shadow_md"]} !important;
    margin-bottom: 16px !important;
    overflow: hidden !important;
}}

[data-testid="stExpander"] summary {{
    background-color: {t["card_alt"]} !important;
    border-bottom: 2px solid {t["outline"]} !important;
    font-family: 'Poppins', sans-serif !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    color: {t["on_card"]} !important;
    padding: 12px 20px !important;
}}

[data-testid="stExpander"] summary:hover {{
    background-color: {t["card_hover"]} !important;
}}

[data-testid="stDataFrame"],
[data-testid="stDataFrame"] > div {{
    border: 2px solid {t["outline"]} !important;
    border-radius: 8px !important;
    background-color: {t["card"]} !important;
}}

[data-testid="stCaptionContainer"] p {{
    color: {t["on_card_variant"]} !important;
}}

/* Compact Rectangular Theme Switcher Button (Matching Logo & Engine Cards) */
div.st-key-btn_switch_ui,
div.st-key-btn_switch_ui > div {{
    width: 100% !important;
    margin: 0 !important;
    padding: 0 !important;
}}

div.st-key-btn_switch_ui button[data-testid="stBaseButton-secondary"],
div.st-key-btn_switch_ui button {{
    width: 100% !important;
    height: 44px !important;
    min-height: 44px !important;
    padding: 0 !important;
    border-radius: 8px !important;
    background-color: {t["primary"]} !important;
    color: {t["on_primary"]} !important;
    border: 2px solid {t["outline"]} !important;
    box-shadow: 3px 3px 0px {t["shadow_sm"]} !important;
    font-family: 'Poppins', sans-serif !important;
    font-size: 18px !important;
    font-weight: 700 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    transition: transform 0.1s ease-out, box-shadow 0.1s ease-out !important;
}}

div.st-key-btn_switch_ui button span[data-testid="stIconMaterial"] {{
    font-size: 20px !important;
    margin: 0 !important;
    color: {t["on_primary"]} !important;
}}

div.st-key-btn_switch_ui button[data-testid="stBaseButton-secondary"]:hover,
div.st-key-btn_switch_ui button:hover {{
    background-color: {t["primary_hover"]} !important;
    transform: translate(-1px, -1px) !important;
    box-shadow: 4px 4px 0px {t["shadow_sm"]} !important;
}}

div.st-key-btn_switch_ui button[data-testid="stBaseButton-secondary"]:active,
div.st-key-btn_switch_ui button:active {{
    transform: translate(2px, 2px) !important;
    box-shadow: 1px 1px 0px {t["shadow_sm"]} !important;
}}

.ivo-logo-box {{
    background: #FFFFFF;
    border: 2px solid {t["outline"]};
    border-radius: 8px;
    box-shadow: 3px 3px 0px {t["shadow_sm"]};
    height: 44px;
    padding: 0 12px;
    width: 100%;
    box-sizing: border-box;
    display: flex;
    align-items: center;
    justify-content: center;
}}

.ivo-logo-img {{
    height: 22px !important;
    max-height: 24px !important;
    max-width: 100% !important;
    width: auto !important;
    object-fit: contain !important;
    display: block !important;
}}

.st-key-card_header h1 {{
    padding: 0 !important;
    margin: 0 !important;
}}

/* Keep logo + switcher row properly proportioned on all screens */
.st-key-hdr_top_row [data-testid="stHorizontalBlock"] {{
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    gap: 8px !important;
}}

.st-key-hdr_top_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{
    flex: 1 1 0% !important;
    width: auto !important;
    min-width: 0 !important;
    max-width: none !important;
}}

.st-key-hdr_top_row [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {{
    flex: 0 0 46px !important;
    width: 46px !important;
    min-width: 46px !important;
    max-width: 46px !important;
}}

/* Mobile Responsive Adjustments */
@media (max-width: 640px) {{
    .block-container {{
        padding-top: 0.85rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }}

    .st-key-card_header,
    .st-key-card_wilayah,
    .st-key-card_filter {{
        padding: 14px !important;
        margin-bottom: 14px !important;
    }}

    .st-key-card_header h1 {{
        font-size: 18px !important;
        line-height: 1.25 !important;
    }}

    .st-key-card_header svg {{
        max-width: 180px !important;
    }}

    .ivo-logo-box {{
        height: 40px !important;
        padding: 0 10px !important;
    }}

    .ivo-logo-img {{
        height: 18px !important;
        max-height: 20px !important;
    }}

    div.st-key-btn_switch_ui button[data-testid="stBaseButton-secondary"],
    div.st-key-btn_switch_ui button {{
        height: 40px !important;
        min-height: 40px !important;
    }}

    .engine-card {{
        padding: 8px 12px !important;
    }}

    .brutal-status {{
        padding: 12px 14px !important;
        gap: 10px !important;
    }}

    [data-testid="stExpander"] summary {{
        padding: 10px 14px !important;
        font-size: 13px !important;
    }}

    .stButton > button,
    .stDownloadButton > button {{
        font-size: 13px !important;
        padding: 11px 16px !important;
    }}
}}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

logo_html = ""
if os.path.exists(LOGO_WEBP):
    with open(LOGO_WEBP, "rb") as _lf:
        _b64 = base64.b64encode(_lf.read()).decode("utf-8")
    logo_html = (
        '<div class="ivo-logo-box">'
        f'<img src="data:image/webp;base64,{_b64}" alt="ivosights" class="ivo-logo-img">'
        '</div>'
    )

with st.container(border=True, key="card_header"):
    hdr_left, hdr_right = st.columns([7, 3], vertical_alignment="top")
    with hdr_left:
        st.markdown(f"""
        <div style="display: flex; flex-direction: column; align-items: flex-start; gap: 8px;">
            <span class="brutal-badge">
                <span class="material-symbols-outlined" style="font-size: 15px;">analytics</span>
                <span>SUPEX // BPS DATA SELECTOR</span>
            </span>
            <div>
                <h1 class="font-headline" style="font-size: 24px; font-weight: 700; margin: 0; color: {t["on_card"]}; line-height: 1.3;">
                    Selector &amp; Exporter Data Statistik BPS
                </h1>
                <svg width="240" height="10" viewBox="0 0 240 10" fill="none" xmlns="http://www.w3.org/2000/svg" style="margin-top: 4px;">
                    <path d="M2 7C52 2 135 9 238 4" stroke="{t["svg_stroke"]}" stroke-width="4" stroke-linecap="round"/>
                </svg>
            </div>
            <p style="font-size: 14px; color: {t["on_card_variant"]}; margin: 0; max-width: 640px; line-height: 1.6;">
                Pilih wilayah hingga tingkat kecamatan, tahun, dan tabel yang dibutuhkan, lalu unduh hasilnya dalam format Excel 2D yang siap olah.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with hdr_right:
        with st.container(key="hdr_top_row"):
            top_logo, top_sw = st.columns([3, 1], vertical_alignment="top", gap="small")
            with top_logo:
                if logo_html:
                    st.markdown(f'<div style="margin: 0; padding: 0; line-height: 0;">{logo_html}</div>', unsafe_allow_html=True)
            with top_sw:
                btn_icon = ":material/light_mode:" if st.session_state["ui_mode"] == "ui1" else ":material/dark_mode:"
                st.button("", icon=btn_icon, key="btn_switch_ui", on_click=toggle_ui_mode, help=t["next_label"], width="stretch")

        st.markdown(f"""
        <div style="margin-top: 10px;">
            <div class="engine-card">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span class="material-symbols-outlined" style="font-size: 22px; color: {t["engine_icon"]};">database</span>
                    <div>
                        <span style="display: block; font-size: 11px; color: {t["on_card_variant"]};">Engine</span>
                        <span class="font-mono" style="display: block; font-size: 12px; font-weight: 600; color: {t["on_card"]};">DuckDB Parquet</span>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

if not os.path.exists(PARQUET_FILE):
    st.error(f"File database belum ditemukan: {PARQUET_FILE}. Jalankan 'python selector/build_parquet.py' terlebih dahulu.")
    st.stop()


@st.cache_resource
def get_db():
    con = duckdb.connect()
    con.execute(f"CREATE VIEW IF NOT EXISTS data AS SELECT * FROM read_parquet('{PARQUET_FILE}')")
    return con


con = get_db()


def sync_state(key: str, valid_options: list):
    if key in st.session_state:
        valid_set = set(valid_options)
        st.session_state[key] = [v for v in st.session_state[key] if v in valid_set]


def sanitize_filename_part(text: str, max_len: int = 30) -> str:
    cleaned = re.sub(r'[\\/*?:"<>|\s.]+', '_', str(text).strip())
    cleaned = re.sub(r'_+', '_', cleaned).strip('_')
    return cleaned[:max_len].strip('_')


def build_export_filename(prov, kab, kec_pairs, tahun, sektor, keyword, tabel) -> str:
    parts = []

    if kec_pairs:
        if len(kec_pairs) == 1:
            parts.append(f"Kec_{sanitize_filename_part(kec_pairs[0][0], 25)}")
        else:
            kabs_in_kec = {k for _, k in kec_pairs}
            if len(kabs_in_kec) == 1:
                parts.append(f"{len(kec_pairs)}Kec_{sanitize_filename_part(next(iter(kabs_in_kec)), 20)}")
            else:
                parts.append(f"{len(kec_pairs)}Kecamatan")
    elif kab:
        if len(kab) == 1:
            parts.append(sanitize_filename_part(kab[0], 28))
        else:
            parts.append(f"{len(kab)}Kabupaten")
    elif prov:
        if len(prov) == 1:
            parts.append(f"Prov_{sanitize_filename_part(prov[0], 22)}")
        else:
            parts.append(f"{len(prov)}Provinsi")
    else:
        parts.append("BPS_Data")

    if sektor:
        if len(sektor) == 1:
            parts.append(sanitize_filename_part(sektor[0], 22))
        else:
            parts.append(f"{len(sektor)}Sektor")

    if tabel:
        if len(tabel) == 1:
            parts.append(sanitize_filename_part(tabel[0], 25))
        else:
            parts.append(f"{len(tabel)}Tabel")
    elif keyword and keyword.strip():
        parts.append(sanitize_filename_part(keyword, 20))

    if tahun:
        if len(tahun) == 1:
            parts.append(str(tahun[0]))
        else:
            sorted_yrs = sorted(str(y) for y in tahun)
            parts.append(f"{sorted_yrs[0]}-{sorted_yrs[-1]}")

    filename = "_".join(p for p in parts if p)
    return f"{(filename or 'BPS_Export')[:95]}.xlsx"


def build_filter_clause(prov=None, kab=None, kec_pairs=None, tahun=None, sektor=None, keyword=None):
    clauses = []
    params = []
    if prov:
        clauses.append(f"Provinsi IN ({','.join(['?'] * len(prov))})")
        params.extend(prov)
    if kab:
        clauses.append(f"Kabupaten IN ({','.join(['?'] * len(kab))})")
        params.extend(kab)
    if kec_pairs:
        pair_sql = " OR ".join(["(Kecamatan = ? AND Kabupaten = ?)"] * len(kec_pairs))
        clauses.append(f"({pair_sql})")
        for kec_name, kab_name in kec_pairs:
            params.extend([kec_name, kab_name])
    if tahun:
        clauses.append(f"Tahun IN ({','.join(['?'] * len(tahun))})")
        params.extend(tahun)
    if sektor:
        clauses.append(f"Sektor IN ({','.join(['?'] * len(sektor))})")
        params.extend(sektor)
    if keyword and keyword.strip():
        clauses.append("Judul_Tabel ILIKE ?")
        params.append(f"%{keyword.strip()}%")
    where_sql = (" AND " + " AND ".join(clauses)) if clauses else ""
    return where_sql, params


col1, col2 = st.columns(2, gap="large")

with col1:
    with st.container(border=True, key="card_wilayah"):
        st.markdown(f"""
        <div class="card-section-header">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span class="card-section-icon">
                    <span class="material-symbols-outlined" style="font-size: 18px;">map</span>
                </span>
                <span class="font-headline" style="font-size: 16px; font-weight: 700; color: {t["on_card"]};">1. Filter Wilayah (Berjenjang)</span>
            </div>
            <span class="font-mono" style="font-size: 12px; color: {t["on_card_variant"]};">Berjenjang</span>
        </div>
        """, unsafe_allow_html=True)

        prov_all = [r[0] for r in con.execute("SELECT DISTINCT Provinsi FROM data WHERE Provinsi IS NOT NULL ORDER BY Provinsi").fetchall()]
        sel_prov = st.multiselect("Provinsi", prov_all, key="f_prov", placeholder="Pilih satu atau banyak provinsi...")

        w_kab, p_kab = build_filter_clause(prov=sel_prov)
        kab_all = [r[0] for r in con.execute(f"SELECT DISTINCT Kabupaten FROM data WHERE Kabupaten IS NOT NULL{w_kab} ORDER BY Kabupaten", p_kab).fetchall()]
        sync_state("f_kab", kab_all)
        sel_kab = st.multiselect("Kabupaten / Kota", kab_all, key="f_kab", placeholder="Pilih kabupaten/kota...")

        has_region = bool(sel_prov or sel_kab)
        if has_region:
            w_kec, p_kec = build_filter_clause(prov=sel_prov, kab=sel_kab)
            kec_rows = con.execute(
                f"SELECT DISTINCT Kecamatan, Kabupaten FROM data WHERE Kecamatan IS NOT NULL AND Kabupaten IS NOT NULL{w_kec} ORDER BY Kecamatan, Kabupaten",
                p_kec
            ).fetchall()
            kec_map = {f"{kec} ({kab})": (kec, kab) for kec, kab in kec_rows}
            kec_options = list(kec_map.keys())
        else:
            kec_map = {}
            kec_options = []

        sync_state("f_kec", kec_options)
        sel_kec_labels = st.multiselect(
            "Kecamatan",
            kec_options,
            key="f_kec",
            disabled=not has_region,
            placeholder="Pilih Provinsi atau Kabupaten dulu..." if not has_region else "Pilih kecamatan..."
        )
        sel_kec_pairs = [kec_map[lbl] for lbl in sel_kec_labels]

with col2:
    with st.container(border=True, key="card_filter"):
        st.markdown(f"""
        <div class="card-section-header">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span class="card-section-icon">
                    <span class="material-symbols-outlined" style="font-size: 18px;">tune</span>
                </span>
                <span class="font-headline" style="font-size: 16px; font-weight: 700; color: {t["on_card"]};">2. Filter Waktu, Sektor &amp; Tabel</span>
            </div>
            <span class="font-mono" style="font-size: 12px; color: {t["on_card_variant"]};">Opsional</span>
        </div>
        """, unsafe_allow_html=True)

        w_meta, p_meta = build_filter_clause(prov=sel_prov, kab=sel_kab, kec_pairs=sel_kec_pairs)
        sub_c1, sub_c2 = st.columns(2)

        with sub_c1:
            thn_all = [str(r[0]) for r in con.execute(f"SELECT DISTINCT Tahun FROM data WHERE Tahun IS NOT NULL{w_meta} ORDER BY Tahun", p_meta).fetchall()]
            sync_state("f_tahun", thn_all)
            sel_tahun = st.multiselect("Tahun", thn_all, key="f_tahun", placeholder="Pilih tahun...")

        with sub_c2:
            sec_all = [r[0] for r in con.execute(f"SELECT DISTINCT Sektor FROM data WHERE Sektor IS NOT NULL{w_meta} ORDER BY Sektor", p_meta).fetchall()]
            sync_state("f_sektor", sec_all)
            sel_sektor = st.multiselect("Sektor", sec_all, key="f_sektor", placeholder="Pilih sektor...")

        search_tbl = st.text_input("Cari Kata Kunci Judul Tabel (opsional)", placeholder="Misal: Curah Hujan, Penduduk, Sekolah...")

        w_tbl, p_tbl = build_filter_clause(
            prov=sel_prov,
            kab=sel_kab,
            kec_pairs=sel_kec_pairs,
            tahun=sel_tahun,
            sektor=sel_sektor,
            keyword=search_tbl
        )
        total_tbl_match = con.execute(f"SELECT COUNT(DISTINCT Judul_Tabel) FROM data WHERE Judul_Tabel IS NOT NULL{w_tbl}", p_tbl).fetchone()[0]
        tbl_all = [
            r[0]
            for r in con.execute(
                f"SELECT DISTINCT Judul_Tabel FROM data WHERE Judul_Tabel IS NOT NULL{w_tbl} ORDER BY Judul_Tabel LIMIT {MAX_TABLE_OPTIONS}",
                p_tbl
            ).fetchall()
        ]
        sync_state("f_tabel", tbl_all)
        sel_tabel = st.multiselect(
            "Judul Tabel Spesifik (opsional)",
            tbl_all,
            key="f_tabel",
            placeholder="Kosongkan untuk semua tabel yang cocok..."
        )
        if total_tbl_match > MAX_TABLE_OPTIONS:
            st.caption(f"Menampilkan {MAX_TABLE_OPTIONS} dari {total_tbl_match:,} judul tabel. Persempit dengan wilayah, sektor, atau kata kunci.")

st.markdown('<hr class="brutal-divider">', unsafe_allow_html=True)

has_any_filter = bool(sel_prov or sel_kab or sel_kec_pairs or sel_tahun or sel_sektor or sel_tabel or search_tbl.strip())
estimated_tables = 0
if has_any_filter:
    w_est, p_est = build_filter_clause(
        prov=sel_prov,
        kab=sel_kab,
        kec_pairs=sel_kec_pairs,
        tahun=sel_tahun,
        sektor=sel_sektor,
        keyword=search_tbl if not sel_tabel else None
    )
    if sel_tabel:
        w_est += f" AND Judul_Tabel IN ({','.join(['?'] * len(sel_tabel))})"
        p_est.extend(sel_tabel)
    estimated_tables = con.execute(
        f"SELECT COUNT(*) FROM (SELECT DISTINCT Provinsi, Kabupaten, Kecamatan, Tahun, Nomor_Tabel, Judul_Tabel FROM data WHERE 1=1{w_est})",
        p_est
    ).fetchone()[0]

act_left, act_right = st.columns([3, 2], vertical_alignment="center")
with act_left:
    if has_any_filter:
        st.markdown(f"""
        <p style="display: inline-flex; align-items: center; gap: 8px; font-size: 13px; color: {t["on_surface_variant"]}; margin: 0;">
            <span class="material-symbols-outlined" style="font-size: 18px; color: {t["info_icon"]};">info</span>
            <span>Estimasi hasil saat ini: <strong class="font-mono" style="color: {t["on_surface"]};">{estimated_tables:,}</strong> tabel unik siap disusun.</span>
        </p>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <p style="display: inline-flex; align-items: center; gap: 8px; font-size: 13px; color: {t["on_surface_variant"]}; margin: 0;">
            <span class="material-symbols-outlined" style="font-size: 18px; color: {t["info_icon"]};">info</span>
            <span>Pilih filter wilayah, waktu, sektor, atau kata kunci untuk memulai.</span>
        </p>
        """, unsafe_allow_html=True)

with act_right:
    execute_btn = st.button("Tampilkan & Siapkan File Excel", width="stretch")

if execute_btn:
    if not has_any_filter:
        st.warning("Pilih minimal satu filter wilayah, tahun, sektor, atau kata kunci terlebih dahulu.")
        st.stop()

    if estimated_tables == 0:
        st.warning("Tidak ada data yang cocok dengan filter yang dipilih.")
        st.stop()

    if estimated_tables > MAX_EXPORT_TABLES:
        st.warning(f"Hasil terlalu besar ({estimated_tables:,} tabel). Maksimal ekspor {MAX_EXPORT_TABLES} tabel sekaligus agar Excel tetap cepat. Persempit filter.")
        st.stop()

    with st.spinner("Mengambil dan menyusun tabel 2D..."):
        w_base, params = build_filter_clause(
            prov=sel_prov,
            kab=sel_kab,
            kec_pairs=sel_kec_pairs,
            tahun=sel_tahun,
            sektor=sel_sektor,
            keyword=search_tbl if not sel_tabel else None
        )
        if sel_tabel:
            w_base += f" AND Judul_Tabel IN ({','.join(['?'] * len(sel_tabel))})"
            params.extend(sel_tabel)

        base_query = f"""
            SELECT Provinsi, Kabupaten, Kecamatan, Tahun, Sektor, Nomor_Tabel, Judul_Tabel,
                   Uraian_Indikator, Variabel_Kolom, Nilai_Statistik
            FROM data
            WHERE 1=1{w_base}
        """
        raw_df = con.execute(base_query, params).df()

    if raw_df.empty:
        st.warning("Tidak ada data yang cocok dengan filter yang dipilih.")
    else:
        table_groups = raw_df.groupby(
            ["Provinsi", "Kabupaten", "Kecamatan", "Tahun", "Nomor_Tabel", "Judul_Tabel"],
            sort=False,
            dropna=False
        )
        total_tables = len(table_groups)

        st.markdown(f"""
        <div class="brutal-status">
            <div style="display: flex; align-items: center; gap: 12px;">
                <span class="material-symbols-outlined" style="font-size: 26px; color: {t["success"]};">check_circle</span>
                <div>
                    <div class="font-headline" style="font-weight: 700; color: {t["on_card"]}; font-size: 14px;">
                        Ditemukan {total_tables:,} tabel unik dari filter yang dipilih.
                    </div>
                    <div style="font-size: 13px; color: {t["on_card_variant"]};">
                        Pratinjau tabel 2D telah disusun dan siap diunduh ke Excel.
                    </div>
                </div>
            </div>
            <span class="brutal-badge">
                <span class="material-symbols-outlined" style="font-size: 14px;">verified</span>
                <span>SIAP EKSPOR</span>
            </span>
        </div>
        """, unsafe_allow_html=True)

        wb = openpyxl.Workbook()
        ws_catalog = wb.active
        ws_catalog.title = "Daftar_Tabel"

        font_banner = Font(name="Calibri", size=11, bold=True, color="1C1917")
        font_header = Font(name="Calibri", size=10, bold=True, color="F6EFE0")
        fill_header = PatternFill(start_color="1C1917", end_color="1C1917", fill_type="solid")
        font_data = Font(name="Calibri", size=10, color="1C1917")
        border_thin = Border(
            left=Side(style='thin', color='1C1917'),
            right=Side(style='thin', color='1C1917'),
            top=Side(style='thin', color='1C1917'),
            bottom=Side(style='thin', color='1C1917')
        )

        ws_catalog.append(["No", "Provinsi", "Kabupaten", "Kecamatan", "Tahun", "Nomor Tabel", "Judul Tabel", "Nama Sheet"])
        for col_i in range(1, 9):
            c = ws_catalog.cell(row=1, column=col_i)
            c.font = font_header
            c.fill = fill_header

        preview_count = 0
        cat_no = 1
        sheet_map = {}

        for (prov, kab, kec, thn, no_t, title), group in table_groups:
            g = group.copy()
            g["Uraian_Indikator"] = g["Uraian_Indikator"].fillna("(Tanpa Uraian)")
            g["Variabel_Kolom"] = g["Variabel_Kolom"].fillna("Nilai")
            g["Nilai_Statistik"] = g["Nilai_Statistik"].fillna("-")
            pivoted = g.pivot_table(
                index="Uraian_Indikator",
                columns="Variabel_Kolom",
                values="Nilai_Statistik",
                aggfunc=lambda s: " / ".join(dict.fromkeys(str(v) for v in s if pd.notna(v) and str(v).strip())) or "-",
                sort=False
            ).reset_index()
            pivoted.rename(columns={"Uraian_Indikator": "Uraian / Wilayah"}, inplace=True)
            pivoted.fillna("-", inplace=True)

            sheet_key = (kab, kec, thn)
            if sheet_key not in sheet_map:
                base_name = re.sub(r'[\\/*?:"<>|]', '_', f"{kec}_{thn}")[:31]
                candidate = base_name
                if candidate in wb.sheetnames:
                    candidate = re.sub(r'[\\/*?:"<>|]', '_', f"{kec[:16]}_{kab[:8]}_{thn}")[:31]
                if candidate in wb.sheetnames:
                    candidate = f"{base_name[:27]}_{len(sheet_map) + 1}"[:31]
                sheet_map[sheet_key] = candidate

            clean_sheet_name = sheet_map[sheet_key]
            if clean_sheet_name not in wb.sheetnames:
                ws = wb.create_sheet(title=clean_sheet_name)
            else:
                ws = wb[clean_sheet_name]

            ws_catalog.append([cat_no, prov, kab, kec, thn, no_t or "-", title, clean_sheet_name])
            cat_no += 1

            t_banner = f"[{kec} - {thn}] {('Tabel ' + str(no_t) + ': ') if no_t and no_t != '-' else ''}{title}"
            ws.append([t_banner])
            ws.cell(row=ws.max_row, column=1).font = font_banner

            headers = list(pivoted.columns)
            ws.append(headers)
            h_row = ws.max_row
            for col_i in range(1, len(headers) + 1):
                c = ws.cell(row=h_row, column=col_i)
                c.font = font_header
                c.fill = fill_header
                c.alignment = Alignment(horizontal="center", vertical="center")
                c.border = border_thin

            apply_cell_style = total_tables <= 500
            for r in pivoted.itertuples(index=False, name=None):
                ws.append(list(r))
                if apply_cell_style:
                    d_row = ws.max_row
                    for col_i in range(1, len(headers) + 1):
                        c = ws.cell(row=d_row, column=col_i)
                        c.font = font_data
                        c.border = border_thin

            ws.append([])
            ws.append([])

            if preview_count < 5:
                with st.expander(f"Preview {preview_count + 1} dari {total_tables}: {t_banner} ({len(pivoted)} baris x {len(pivoted.columns)} kolom)", expanded=(preview_count == 0)):
                    st.dataframe(pivoted, width="stretch")
                preview_count += 1

        if total_tables > 5:
            st.caption(f"...dan {total_tables - 5} tabel lainnya sudah dimasukkan ke file Excel.")

        for sheet in wb.worksheets:
            for col in sheet.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col[:60]:
                    if cell.value:
                        lines = str(cell.value).split('\n')
                        max_len = max(max_len, len(lines[0]))
                sheet.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 50)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        export_filename = build_export_filename(
            sel_prov, sel_kab, sel_kec_pairs, sel_tahun, sel_sektor, search_tbl, sel_tabel
        )
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        st.download_button(
            label=f"Download {export_filename} ({total_tables:,} Tabel)",
            data=output,
            file_name=export_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch"
        )
