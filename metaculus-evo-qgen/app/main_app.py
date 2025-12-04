#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json as _json
from typing import Any, Dict

import pandas as pd
import streamlit as st

from config import DEFAULT_MAIN_MODEL, DEFAULT_JUDGE_MODEL
from openrouter import get_openrouter_key
from pipeline import run_evolutionary_pipeline

# ============================================================
# INIT SESSION
# ============================================================

if "evo_result" not in st.session_state:
    st.session_state["evo_result"] = None
if "evo_stats" not in st.session_state:
    st.session_state["evo_stats"] = None

# ============================================================
# STREAMLIT UI
# ============================================================

st.set_page_config(
    page_title="Metaculus – Evolutionary Proto Question Generator",
    page_icon="🧬",
    layout="wide",
)

st.title("Metaculus – Evolutionary Proto Question Generator")

st.markdown(
    """
3-stage pipeline:

1. **Initial generation** of N proto-questions (main model).
2. **Judge light** which evaluates resolvability + information value and retains K questions.
3. **Evolutionary extension**: for each question retained, the main model generates new questions (mutations).

Formatting is strictly controlled (no JSON returned by templates) and the final JSON is built on the Python side only.
"""
)

# ---------------------- Sidebar ----------------------

with st.sidebar:
    st.header("Configuration OpenRouter")

    dry_run = st.checkbox(
        "Dry run (no API calls, mock questions & scores)",
        value=False,
    )

    api_key_input = st.text_input(
        "OpenRouter API key",
        type="password",
        help="Key is only stored in this session.",
    )
    if api_key_input:
        st.session_state["OPENROUTER_API_KEY_OVERRIDE"] = api_key_input.strip()

    main_model_input = st.text_input(
        "Main model (generation + expansion)",
        value=DEFAULT_MAIN_MODEL,
        help="Ex: openai/gpt-5.1, anthropic/claude-3.5-sonnet, etc.",
    )

    judge_model_input = st.text_input(
        "Judge model (light, keep K)",
        value=DEFAULT_JUDGE_MODEL,
        help="Ex: openai/gpt-4o-mini (fast, not costly).",
    )

    st.markdown("---")

    n_initial = st.slider(
        "N initial proto-questions",
        min_value=5,
        max_value=40,
        value=20,
        step=1,
    )

    k_keep = st.slider(
        "K questions kept by judge",
        min_value=1,
        max_value=n_initial,
        value=min(10, n_initial),
        step=1,
    )

    expansion_factor = st.slider(
        "Expansion factor (children per kept question)",
        min_value=1,
        max_value=10,
        value=3,
        step=1,
        help="Number of new questions generated per question kept.",
    )

current_key = get_openrouter_key()
if not current_key and not dry_run:
    st.warning(
        "No OPENROUTER_API_KEY detected. Enter it in the sidebar, "
        "or enable dry_run mode for local testing."
    )

# ---------------------- Main inputs ----------------------

st.subheader("Seed prompt")

seed = st.text_area(
    "Seed prompt (1–12 sentences, central theme)",
    height=180,
    placeholder=(
        "Describe the main uncertainty / topic.\n"
        "Example: 'I want questions about global diffusion of frontier AI systems in education and public administration "
        "by 2040, including inequalities, safety, and regulation.'"
    ),
)

tags_str = st.text_input(
    "Domain tags (comma-separated)",
    value="ai,policy,macro",
)

horizon = st.text_input(
    "Horizon / rough timeline",
    value="resolve by 2040-12-31 UTC",
)

run_button = st.button("Run full evolutionary pipeline (N → K → K×factor)")

# ---------------------- Run pipeline ----------------------

if run_button:
    if not seed.strip():
        st.warning("Please provide a seed prompt.")
    elif not dry_run and not current_key:
        st.error("No OPENROUTER_API_KEY set and dry_run is disabled.")
    else:
        tags = [t.strip() for t in tags_str.split(",") if t.strip()]
        main_model = (main_model_input or "").strip() or DEFAULT_MAIN_MODEL
        judge_model = (judge_model_input or "").strip() or DEFAULT_JUDGE_MODEL

        st.info(
            f"Using main model (generation + expansion): `{main_model}`\n\n"
            f"Using judge model (keep K): `{judge_model}`"
        )

        with st.spinner("Running evolutionary pipeline (N → K → K×factor)..."):
            try:
                evo_result, stats = run_evolutionary_pipeline(
                    seed=seed,
                    tags=tags,
                    horizon=horizon,
                    n_initial=n_initial,
                    k_keep=k_keep,
                    expansion_factor=expansion_factor,
                    main_model=main_model,
                    judge_model=judge_model,
                    dry_run=dry_run,
                )
                st.session_state["evo_result"] = evo_result
                st.session_state["evo_stats"] = stats
            except Exception as e:
                st.error(f"Pipeline error: {e}")
                st.session_state["evo_result"] = None
                st.session_state["evo_stats"] = None

        # Affichage des warnings liés aux stats
        stats = st.session_state.get("evo_stats") or {}
        gen_stats = stats.get("gen", {})
        if gen_stats.get("n_parsed", 0) < gen_stats.get("n_requested", 0):
            st.warning(
                f"Generator returned only {gen_stats.get('n_parsed')} proto-questions out of requested "
                f"{gen_stats.get('n_requested')} after {gen_stats.get('attempts')} attempt(s)."
            )

        expansion_stats = stats.get("expansion", {})
        if (
            expansion_stats.get("expected_children") is not None
            and expansion_stats.get("actual_children") is not None
            and expansion_stats.get("expected_children") != expansion_stats.get("actual_children")
        ):
            st.warning(
                f"Expansion returned {expansion_stats.get('actual_children')} children, "
                f"expected {expansion_stats.get('expected_children')} "
                f"(K×factor = {stats.get('selection', {}).get('n_selected_final', 0)}×{expansion_factor})."
            )

# ---------------------- Display results ----------------------

res: Dict[str, Any] = st.session_state.get("evo_result")

if res is not None:
    main_model = res["models"]["main"]
    judge_model = res["models"]["judge"]
    seed_preview = res["seed"]
    tags = res["tags"]
    horizon = res["horizon"]
    initial_entries = res["initial"]
    expanded_entries = res["expanded"]

    st.subheader("Run summary")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"**Main model (generation + expansion):** `{main_model}`")
        st.markdown(f"**Judge model (keep K):** `{judge_model}`")
    with col2:
        st.markdown(f"**N initial proto-questions:** {res['params']['n_initial']}")
        st.markdown(f"**K target kept:** {res['params']['k_keep']}")
    with col3:
        st.markdown(f"**Expansion factor:** {res['params']['expansion_factor']}")
        st.markdown(f"**Horizon:** {horizon}")

    st.markdown("**Seed preview:**")
    st.caption(seed_preview[:250] + ("..." if len(seed_preview) > 250 else ""))

    # Table initiale
    st.subheader("Initial proto-questions (generation 0)")

    df_init = pd.DataFrame(initial_entries)

    if not df_init.empty:
        df_init_view = df_init[
            [
                "id",
                "keep_final",
                "judge_keep",
                "judge_resolvability",
                "judge_info",
                "title",
                "question",
                "candidate_source",
                "angle",
                "judge_rationale",
            ]
        ].copy()

        st.caption(
            "All generation-0 proto-questions with judge scores (resolvability, info) "
            "and final selection flag (keep_final)."
        )
        st.dataframe(df_init_view, use_container_width=True)
    else:
        st.info("No initial entries.")

    # Table expanded
    st.subheader("Expanded questions (generation 1)")

    df_exp = pd.DataFrame(expanded_entries)

    if not df_exp.empty:
        df_exp_view = df_exp[
            [
                "id",
                "parent_id",
                "role",
                "title",
                "question",
                "candidate_source",
                "angle",
            ]
        ].copy()

        st.caption(
            "Generation-1 questions (mutations), with parent_id referencing generation-0 questions."
        )
        st.dataframe(df_exp_view, use_container_width=True)
    else:
        st.info("No expanded entries (either expansion failed or factor=0).")

    # Debug / raw outputs
    with st.expander("Debug: raw model outputs"):
        st.markdown("**Raw generation output (initial cluster):**")
        raw_gen = res.get("raw_generation_output") or ""
        if raw_gen:
            st.code(raw_gen, language="text")
        else:
            st.caption("No stored raw generation output (dry_run or mock).")

        st.markdown("**Raw expansion output (mutations):**")
        raw_exp = res.get("raw_expansion_output") or ""
        if raw_exp:
            st.code(raw_exp, language="text")
        else:
            st.caption("No stored raw expansion output (dry_run or mock).")

        st.markdown("**Judge raw lines (keep=...; ...):**")
        if not df_init.empty:
            lines = df_init[["id", "judge_raw_line"]].to_dict(orient="records")
            for row in lines:
                st.code(f"{row['id']}: {row['judge_raw_line']}", language="text")
        else:
            st.caption("No judge lines available.")

    # Download JSON
    st.subheader("Download JSON")

    json_bytes = _json.dumps(
        res,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")

    st.download_button(
        "Download evolutionary run (JSON)",
        data=json_bytes,
        file_name="metaculus_evolutionary_proto_questions.json",
        mime="application/json",
    )
else:
    st.info(
        "Configure N, K, factor and the seed, then click the button to run the evolutionary pipeline."
    )
