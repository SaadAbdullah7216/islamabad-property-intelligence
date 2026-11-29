"""Editorial visual layer: paper canvas, forest green actions, copper market accent, serif headlines."""
import streamlit as st

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
:root{--paper:#F6F1E7;--ink:#1B1B18;--forest:#1F4D3A;--copper:#B26B2E;--stone:#E6DFD0;--muted:#5E5A50;}
.stApp{background:var(--paper);color:var(--ink);font-family:Inter,system-ui,sans-serif}
.block-container{max-width:1180px;padding-top:2rem}
h1,h2,h3{font-family:Fraunces,Georgia,serif!important;font-weight:600;letter-spacing:-.012em;color:var(--ink)}
h1{font-size:2.9rem!important;line-height:1.05}
[data-testid=stSidebar]{background:var(--stone);border-right:1px solid #cfc6b2}
[data-testid=stMetricValue]{font-family:Fraunces,Georgia,serif;font-variant-numeric:tabular-nums}
[data-testid=stMetricLabel]{text-transform:uppercase;letter-spacing:.08em;font-size:.72rem;color:var(--muted)}
.stButton>button,[data-testid=stFormSubmitButton]>button{background:var(--forest);color:#fff;border:0;border-radius:2px;
  padding:.55rem 1.4rem;font-weight:600;letter-spacing:.04em}
.stButton>button:hover,[data-testid=stFormSubmitButton]>button:hover{background:#163a2b;color:#fff}
:focus-visible{outline:2px solid var(--copper)!important;outline-offset:2px}
hr{border-color:#cfc6b2}
.mast{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid var(--ink);
  padding-bottom:.4rem;margin-bottom:1.6rem;font-size:.72rem;letter-spacing:.16em;text-transform:uppercase}
.mast b{font-weight:600}.mast span{color:var(--muted)}
.kicker{font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:var(--copper);font-weight:600;margin-bottom:.4rem}
.lede{font-size:1.08rem;line-height:1.6;max-width:34rem;color:#2d2b25}
table.snap{width:100%;border-collapse:collapse;font-size:.92rem}
table.snap td{padding:.5rem 0;border-bottom:1px solid #cfc6b2;vertical-align:baseline}
table.snap td.v{text-align:right;font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-weight:500}
table.snap td.n{color:var(--muted);font-size:.78rem}
.sale{color:var(--forest)}.rent{color:var(--copper)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
</style>"""


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def masthead(section: str) -> None:
    st.markdown(f'<div class="mast"><b>Islamabad / Property Intelligence</b><span>{section}</span></div>',
                unsafe_allow_html=True)
