"""Page-level CSS. Colours and fonts for Streamlit's own widgets live in .streamlit/config.toml;
this file styles what config can't reach (the ribbon, headings, readouts, results, the drop zone)
and adds the small button animations."""

from __future__ import annotations

import streamlit as st

from .palette import BRASS, BRASS_LIGHT, DANGER, LINE, LINEN, MOSS, MUTED, PINE, PLUM, SAGE

FONTS = (
    "https://fonts.googleapis.com/css2?family=Marcellus"
    "&family=Figtree:wght@400;500;600&display=swap"
)
SERIF = "'Marcellus', Georgia, serif"
EASE = "cubic-bezier(.22, .8, .3, 1)"  # soft settle, used by every animation

CSS = f"""
<style>
@import url('{FONTS}');

[data-testid="stHeader"] {{ background: {SAGE}; }}
.block-container {{ padding-top: 3rem; max-width: 1160px; }}

/* ---------- buttons: press, lift and a soft ripple ---------- */
[data-testid^="stBaseButton"] {{
  position: relative; overflow: hidden;
  transition: transform .18s {EASE}, box-shadow .25s {EASE}, background-color .25s {EASE};
}}
[data-testid^="stBaseButton"]:hover:not(:disabled) {{
  transform: translateY(-1px); box-shadow: 0 8px 18px -12px rgba(31, 43, 36, .55);
}}
[data-testid^="stBaseButton"]:active:not(:disabled) {{
  transform: translateY(0) scale(.97); box-shadow: 0 2px 6px -4px rgba(31, 43, 36, .5);
  transition-duration: .06s;
}}
/* the ripple: a circle that blooms from the centre when the button is released */
[data-testid^="stBaseButton"]::after {{
  content: ""; position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(circle, rgba(255, 255, 255, .45) 12%, transparent 12.5%) center / 900% no-repeat;
  opacity: 0; transition: background-size .6s {EASE}, opacity .9s {EASE};
}}
[data-testid^="stBaseButton"]:active:not(:disabled)::after {{ background-size: 0%; opacity: 1; transition: 0s; }}
[data-testid^="stBaseButton-secondary"]::after {{
  background-image: radial-gradient(circle, rgba(47, 74, 58, .18) 12%, transparent 12.5%);
}}
/* sidebar's main button is brass on pine; keep its text dark so it stays readable */
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {{ color: {PINE}; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] p {{ font-weight: 600; }}
[data-testid^="stBaseButton"]:focus-visible {{ outline: 2px solid {BRASS}; outline-offset: 2px; }}

/* expander: rounded and quiet */
[data-testid="stExpander"] details {{ border-color: {LINE}; border-radius: 14px; background: {LINEN}; }}

/* ---------- drop zone on the start screen ---------- */
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] {{
  background: {LINEN}; border: 1.5px dashed {BRASS_LIGHT}; border-radius: 22px; padding: 1.6rem 1.8rem;
  transition: border-color .25s {EASE}, background-color .25s {EASE}, transform .25s {EASE};
}}
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"]:hover {{
  border-color: {MOSS}; background: #FAFBF7; transform: translateY(-1px);
}}
[data-testid="stMain"] [data-testid="stFileUploaderDropzoneInstructions"] span {{ color: {PINE}; }}

/* ---------- wordmark row ---------- */
.m2t-top {{ display: flex; align-items: baseline; gap: 1rem; flex-wrap: wrap; margin-bottom: .9rem; }}
.m2t-mark {{ font-family: {SERIF}; font-size: 1.25rem; color: {MOSS}; }}
.m2t-file {{ color: {MUTED}; font-size: .93rem; }}

/* ---------- empty state ---------- */
.m2t-hero h1 {{ font-family: {SERIF}; font-weight: 400; font-size: clamp(2.2rem, 4.6vw, 3.6rem);
               line-height: 1.08; letter-spacing: -.01em; color: {PINE}; margin: .4rem 0 .9rem; max-width: 17ch; }}
.m2t-hero p {{ color: {MUTED}; font-size: 1.08rem; line-height: 1.65; max-width: 58ch; margin: 0 0 1.6rem; }}
.m2t-or {{ color: {MUTED}; font-size: .92rem; margin: .5rem 0 1.8rem; }}

/* ---------- the ribbon: the one expressive element on the page ---------- */
.m2t-wave-panel {{ background: {LINEN}; border-radius: 22px; padding: 18px 22px 14px;
                   box-shadow: 0 1px 0 rgba(255, 255, 255, .7) inset, 0 24px 48px -36px rgba(31, 43, 36, .45); }}
.m2t-wave {{ display: block; width: 100%; height: 160px; }}
.m2t-wave .m2t-turn {{ transform-box: fill-box; transform-origin: center; animation: m2t-grow .9s {EASE} both;
                       transition: opacity .2s; }}
.m2t-wave .m2t-turn:hover {{ opacity: 1; }}
.m2t-wave .m2t-marker {{ animation: m2t-fade .5s .7s {EASE} both; }}
.m2t-wave .m2t-marker text {{ font-family: {SERIF}; }}
.m2t-legend {{ display: flex; flex-wrap: wrap; gap: .4rem 1.3rem; margin-top: .6rem; font-size: .88rem; color: {MUTED}; }}
.m2t-key {{ display: inline-flex; align-items: center; gap: .45rem; }}
.m2t-key i {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}

/* ---------- figures under the ribbon ---------- */
.m2t-readout {{ display: flex; gap: 3rem; flex-wrap: wrap; margin: 1.4rem 0 .6rem; }}
.m2t-read {{ display: flex; flex-direction: column; }}
.m2t-read-n {{ font-family: {SERIF}; font-size: 2.4rem; line-height: 1; color: {PINE}; }}
.m2t-read-l {{ color: {MUTED}; font-size: .88rem; margin-top: .35rem; }}

/* ---------- how it works (a real sequence, so it reads left to right) ---------- */
.m2t-chain {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.4rem; margin-top: 2rem; position: relative; }}
.m2t-chain::before {{ content: ""; position: absolute; top: 6px; left: 6px; right: 6px; height: 1px; background: {LINE}; }}
.m2t-node {{ position: relative; }}
.m2t-node b {{ display: block; width: 13px; height: 13px; border-radius: 50%; background: {MOSS};
              box-shadow: 0 0 0 5px {SAGE}; margin-bottom: .9rem; }}
.m2t-node:last-child b {{ background: {BRASS}; }}
.m2t-node strong {{ font-family: {SERIF}; font-weight: 400; font-size: 1.2rem; color: {PINE}; display: block; margin-bottom: .2rem; }}
.m2t-node span {{ color: {MUTED}; font-size: .92rem; line-height: 1.55; }}
@media (max-width: 760px) {{
  .m2t-chain {{ grid-template-columns: 1fr 1fr; }}
  .m2t-chain::before {{ display: none; }}
}}

/* ---------- numbered review steps ---------- */
.m2t-step {{ display: flex; align-items: center; gap: .8rem; margin: 2.6rem 0 .25rem; }}
.m2t-step .n {{ font-family: {SERIF}; font-size: 1rem; color: {BRASS}; border: 1px solid {BRASS_LIGHT};
               width: 2rem; height: 2rem; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; }}
.m2t-step h3 {{ font-family: {SERIF}; font-weight: 400; font-size: 1.6rem; margin: 0; padding: 0; color: {PINE}; }}
.m2t-hint {{ color: {MUTED}; font-size: .95rem; margin: 0 0 .9rem; }}

/* ---------- speaker rows ---------- */
.m2t-who {{ display: flex; align-items: center; gap: .55rem; padding-top: .45rem; font-weight: 600; color: {PINE}; }}
.m2t-who i {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
.m2t-why {{ color: {MUTED}; font-size: .9rem; padding-top: .5rem; line-height: 1.5; }}
.m2t-why.needs {{ color: {PLUM}; }}

/* ---------- Jira results: rows settle in one after another ---------- */
.m2t-results {{ background: {LINEN}; border-radius: 18px; overflow: hidden; margin-top: 1rem;
                box-shadow: 0 18px 40px -34px rgba(31, 43, 36, .5); }}
.m2t-row {{ display: flex; gap: 1.2rem; align-items: baseline; padding: .8rem 1.2rem; border-top: 1px solid {LINE};
           animation: m2t-in .5s {EASE} both; }}
.m2t-row:first-child {{ border-top: 0; }}
.m2t-row .k {{ font-family: {SERIF}; min-width: 7rem; color: {PINE}; }}
.m2t-row.ok .k a {{ color: {MOSS}; text-decoration: none; border-bottom: 1px solid {BRASS_LIGHT}; }}
.m2t-row.ok .k a:hover, .m2t-row.ok .k a:focus-visible {{ border-bottom-color: {MOSS}; }}
.m2t-row.fail .k {{ color: {DANGER}; }}
.m2t-row .e {{ color: {DANGER}; font-size: .86rem; }}

/* ---------- preview pop-up ---------- */
[data-testid="stDialog"] [role="dialog"] {{ background: {SAGE}; border-radius: 24px; }}
[data-testid="stDialog"] [role="dialog"] h2 {{ font-family: {SERIF}; font-weight: 400; font-size: 1.7rem; color: {PINE}; }}
.m2t-pv-list {{ display: flex; flex-direction: column; gap: .7rem; margin-bottom: 1rem; }}
.m2t-pv {{ display: flex; gap: 1rem; background: {LINEN}; border-radius: 16px; padding: 1rem 1.2rem;
          animation: m2t-in .45s {EASE} both; }}
.m2t-pv-n {{ flex: none; width: 1.9rem; height: 1.9rem; border-radius: 50%; background: {BRASS}; color: {LINEN};
            font-family: {SERIF}; display: inline-flex; align-items: center; justify-content: center; }}
.m2t-pv-body {{ min-width: 0; }}
.m2t-pv h4 {{ font-family: {SERIF}; font-weight: 400; font-size: 1.15rem; color: {PINE}; margin: .1rem 0 .5rem; padding: 0; }}
.m2t-chips {{ display: flex; flex-wrap: wrap; gap: .4rem; margin-bottom: .55rem; }}
.m2t-chip {{ font-size: .82rem; color: {PINE}; background: {SAGE}; border-radius: 999px; padding: .2rem .7rem; }}
.m2t-chip em {{ font-style: normal; color: {MUTED}; margin-right: .35rem; }}
.m2t-chip.empty {{ color: {MUTED}; }}
.m2t-chip.ok {{ background: #DCE6DB; }}
.m2t-chip.warn {{ color: {PLUM}; background: #EFE3E8; }}
.m2t-pv-desc {{ color: {PINE}; font-size: .92rem; line-height: 1.55; margin: 0; }}
.m2t-pv-quote {{ color: {MUTED}; font-size: .86rem; line-height: 1.5; margin: .45rem 0 0;
                padding-left: .7rem; border-left: 2px solid {BRASS_LIGHT}; }}
.m2t-done {{ color: {MOSS}; font-family: {SERIF}; font-size: 1.15rem; margin: 1.2rem 0 0; }}

@keyframes m2t-grow {{ from {{ transform: scaleY(0); opacity: 0; }} to {{ transform: scaleY(1); opacity: .88; }} }}
@keyframes m2t-fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@keyframes m2t-in {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}

@media (prefers-reduced-motion: reduce) {{
  .m2t-wave .m2t-turn, .m2t-wave .m2t-marker, .m2t-row, .m2t-pv {{ animation: none; }}
  [data-testid^="stBaseButton"], [data-testid^="stBaseButton"]::after,
  [data-testid="stFileUploaderDropzone"] {{ transition: none; }}
  [data-testid^="stBaseButton"]:hover:not(:disabled), [data-testid^="stBaseButton"]:active:not(:disabled) {{ transform: none; }}
}}
</style>
"""


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def step_heading(number: int, title: str, hint: str | None = None) -> None:
    html = f'<div class="m2t-step"><span class="n">{number}</span><h3>{title}</h3></div>'
    if hint:
        html += f'<p class="m2t-hint">{hint}</p>'
    st.markdown(html, unsafe_allow_html=True)
