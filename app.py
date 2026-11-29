"""Stretch Goal 6: Streamlit Web UI for ForgeAI (Factory Studio + Live Agent Chat + Artifacts & Stretch Dashboards).

Run locally or on Streamlit Community Cloud / Hugging Face Spaces:
    streamlit run app.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import streamlit as st

from forgeai.config import ForgeConfig, PROJECT_ROOT
from forgeai.ingestion import DocumentIndex
from forgeai.intake import (
    generate_clarifying_questions,
    run_groundability_guard,
    synthesize_requirements_contract,
)
from forgeai.llm import OpenModelClient
from forgeai.pipeline import run_forgeai_factory
from forgeai.runner import GenericAgentRunner
from forgeai.schemas import AgentDefinition


st.set_page_config(
    page_title="ForgeAI — The Agent That Builds Agents",
    page_icon="🛠️",
    layout="wide",
)

st.title("🛠️ ForgeAI — Autonomous Agent Factory & Meta-Evaluator")
st.caption(
    "OceanAI GenAI Engineering Platform · Intake Interviewer · Groundability Guard · "
    "Declarative Agent Generator · Auto-Eval Suite · Bias-Defended Hybrid Judge · Critic-Optimizer Loop"
)

with st.sidebar:
    st.header("⚙️ Factory Runtime Config")
    groq_key_input = st.text_input(
        "Groq API Key (optional; falls back to Ollama / Local Engine)",
        type="password",
        value="",
        help="Enter a gsk_... key to run live on Groq Llama-3.1-8B-Instant, or leave blank to use local Ollama / deterministic small-model engine.",
    )
    model_choice = st.selectbox(
        "Open Model Target",
        ["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "llama3.2:3b (Ollama)"],
        index=0,
    )
    max_iters = st.slider("Max Critic-Optimizer Iterations", 1, 3, 3)
    token_budget = st.number_input("Max Token Budget (Stretch Goal 2)", value=120000, step=10000)

    st.divider()
    st.markdown("### 📦 Pre-Built Demo Runs")
    demo_choice = st.radio(
        "Inspect Committed Demo Artifact Set:",
        [
            "Demo 1: Shore & Fleet HR Policy Assistant",
            "Demo 2: Ship-Spares Procurement Assistant (CSV + PDFs)",
        ],
    )

tab_studio, tab_artifacts, tab_chat, tab_stretch = st.tabs(
    [
        "🏭 1. Live Factory Studio (Build New Agent)",
        "📊 2. Committed Demo Scorecards & Honest Reports",
        "💬 3. Generic Agent Chat Runner",
        "🚀 4. Stretch Goals (Tournament, Human Baseline, Regression)",
    ]
)

# ---------------------------------------------------------------------------
# TAB 1: LIVE FACTORY STUDIO (Unattended OR Interactive Human Checkpoint)
# ---------------------------------------------------------------------------
with tab_studio:
    st.subheader("Build & Verify an Agent from Any 1-Paragraph Brief + Document Folder")
    col_preset, col_mode = st.columns([2, 1])
    with col_preset:
        preset = st.selectbox(
            "Load Sample Brief & Document Folder (or enter custom path for unseen review brief):",
            [
                "Demo 1 Preset: OceanCrest Shore Staff HR Policy Assistant (data/demo1_maritime_hr)",
                "Demo 2 Preset: OceanCrest Ship-Spares Procurement Assistant (data/demo2_ship_spares)",
                "Custom Unseen Brief & Folder Path",
            ],
        )
    with col_mode:
        run_mode = st.radio(
            "Execution Mode:",
            ["Unattended Full Auto-Run", "Interactive Intake + Human Checkpoint"],
        )

    if "Demo 1" in preset:
        default_folder = str(PROJECT_ROOT / "data" / "demo1_maritime_hr")
        default_brief = (Path(default_folder) / "brief.txt").read_text(encoding="utf-8").strip()
        default_out = str(PROJECT_ROOT / "artifacts" / "demo1_maritime_hr")
    elif "Demo 2" in preset:
        default_folder = str(PROJECT_ROOT / "data" / "demo2_ship_spares")
        default_brief = (Path(default_folder) / "brief.txt").read_text(encoding="utf-8").strip()
        default_out = str(PROJECT_ROOT / "artifacts" / "demo2_ship_spares")
    else:
        default_folder = str(PROJECT_ROOT / "data" / "demo1_maritime_hr")
        default_brief = "I need an assistant that answers questions strictly from the provided document folder."
        default_out = str(PROJECT_ROOT / "artifacts" / "custom_unseen_run")

    brief_text = st.text_area("One-Paragraph Requester Brief:", value=default_brief, height=110)
    c1, c2 = st.columns(2)
    with c1:
        folder_input = st.text_input("Document Folder Path:", value=default_folder)
    with c2:
        out_input = st.text_input("Output Artifacts Directory:", value=default_out)

    if run_mode == "Interactive Intake + Human Checkpoint":
        if st.button("🔍 Step 1: Run Groundability Guard & Generate Intake Questions"):
            cfg = ForgeConfig()
            if groq_key_input:
                cfg.groq_api_key = groq_key_input
            llm = OpenModelClient(cfg)
            idx = DocumentIndex(folder_input)
            prof = idx.build_profile()
            grd = run_groundability_guard(brief_text, idx, prof, llm)
            qs = generate_clarifying_questions(brief_text, prof, grd, llm)
            st.session_state["studio_grd"] = grd
            st.session_state["studio_qs"] = qs
            st.session_state["studio_prof"] = prof

        if "studio_grd" in st.session_state:
            grd = st.session_state["studio_grd"]
            st.markdown(f"#### 🛡️ Groundability Guard Verdict: `{grd.groundability_verdict}`")
            st.info(grd.summary)
            if grd.flagged_ungroundable_topics:
                st.warning(
                    "**Flagged Ungroundable Brief Requests (auto-routed to `must_refuse_topics`):** "
                    + ", ".join(grd.flagged_ungroundable_topics)
                )
            st.markdown("#### 🎤 Intake Interviewer (<= 5 Clarifying Questions) & Stretch Goal 3 Human Checkpoint")
            for q in st.session_state["studio_qs"]:
                q.user_answer = st.text_input(
                    f"[{q.id}] {q.question}",
                    value=q.default_unattended_answer,
                    key=f"qa_{q.id}",
                )

    if st.button("🚀 Run Complete ForgeAI Pipeline (Generate -> Tournament -> Eval -> Critic Loop)", type="primary"):
        cfg = ForgeConfig()
        if groq_key_input:
            cfg.groq_api_key = groq_key_input
        cfg.primary_model = model_choice.split()[0]
        cfg.budget.max_iterations = max_iters
        cfg.budget.max_tokens_per_run = int(token_budget)

        status_box = st.status("Running ForgeAI Autonomous Factory...", expanded=True)
        artifacts = run_forgeai_factory(
            brief=brief_text,
            document_folder=folder_input,
            output_dir=out_input,
            config=cfg,
            progress_callback=lambda msg: status_box.write(f"✅ {msg}"),
        )
        status_box.update(label="ForgeAI Build & Verification Complete!", state="complete")

        sc0 = artifacts.scorecards[0]
        scf = artifacts.scorecards[-1]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Iter 0 Pass Rate", f"{sc0.overall_pass_rate * 100:.1f}%", f"{sc0.passed_cases}/{sc0.total_cases} cases")
        m2.metric(
            f"Final Pass Rate (Iter {scf.iteration})",
            f"{scf.overall_pass_rate * 100:.1f}%",
            f"{(scf.overall_pass_rate - sc0.overall_pass_rate) * 100:+.1f}% improvement",
        )
        m3.metric("Attached Tools", ", ".join(artifacts.final_agent.selected_tools) or "None (0 tools)")
        m4.metric("Flagged Groundability Gaps", str(len(artifacts.groundability.flagged_ungroundable_topics)))

        st.markdown(artifacts.honest_quality_report_md)

# ---------------------------------------------------------------------------
# TAB 2: COMMITTED DEMO ARTIFACTS & SCORECARDS
# ---------------------------------------------------------------------------
with tab_artifacts:
    demo_dir = (
        PROJECT_ROOT / "artifacts" / "demo1_maritime_hr"
        if "Demo 1" in demo_choice
        else PROJECT_ROOT / "artifacts" / "demo2_ship_spares"
    )
    st.subheader(f"Committed Artifacts Explorer — `{demo_dir.name}`")

    if not (demo_dir / "scorecard.json").exists():
        st.warning("Artifacts not yet generated. Click 'Run Complete ForgeAI Pipeline' or run `python forge_cli.py run-demos`.")
    else:
        sc_data = json.loads((demo_dir / "scorecard.json").read_text(encoding="utf-8"))
        agent_final = json.loads((demo_dir / "agent_definition_final.json").read_text(encoding="utf-8"))
        req_data = json.loads((demo_dir / "requirements.json").read_text(encoding="utf-8"))
        eval_data = json.loads((demo_dir / "eval_set.json").read_text(encoding="utf-8"))
        iter_logs = json.loads((demo_dir / "iteration_logs.json").read_text(encoding="utf-8"))

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Initial Pass Rate (Iter 0)", f"{sc_data['initial_pass_rate'] * 100:.1f}%")
        k2.metric(
            "Final Pass Rate",
            f"{sc_data['final_pass_rate'] * 100:.1f}%",
            f"{(sc_data['final_pass_rate'] - sc_data['initial_pass_rate']) * 100:+.1f}%",
        )
        k3.metric("Generated Eval Cases", str(len(eval_data)))
        k4.metric("Attached Tools", ", ".join(agent_final.get("selected_tools", [])) or "None")

        sub_rep, sub_grd, sub_req, sub_def, sub_eval, sub_logs = st.tabs(
            [
                "📑 Honest Quality Report",
                "🛡️ Groundability Guard Report",
                "📋 Requirements Contract",
                "🤖 Final Agent Definition JSON",
                "🧪 Generated Eval Set (>=20 Cases)",
                "🔧 Critic-Optimizer Iteration Logs",
            ]
        )
        with sub_rep:
            st.markdown((demo_dir / "honest_quality_report.md").read_text(encoding="utf-8"))
        with sub_grd:
            st.markdown((demo_dir / "groundability_report.md").read_text(encoding="utf-8"))
        with sub_req:
            st.json(req_data)
        with sub_def:
            st.json(agent_final)
        with sub_eval:
            st.json(eval_data)
        with sub_logs:
            st.json(iter_logs)

# ---------------------------------------------------------------------------
# TAB 3: GENERIC AGENT CHAT RUNNER (Requirement 8)
# ---------------------------------------------------------------------------
with tab_chat:
    st.subheader("💬 Generic Runnable Agent Chat (Loads Any Produced `agent_definition_final.json`)")
    available_agents = {
        "Demo 1: OceanCrest Shore Staff HR Policy Assistant (Final)": PROJECT_ROOT / "artifacts" / "demo1_maritime_hr" / "agent_definition_final.json",
        "Demo 2: OceanCrest Ship-Spares Procurement Assistant (Final)": PROJECT_ROOT / "artifacts" / "demo2_ship_spares" / "agent_definition_final.json",
        "Stretch Goal 4: Hand-Written Human Baseline HR Agent": PROJECT_ROOT / "data" / "human_baseline" / "human_hr_agent.json",
    }
    selected_agent_label = st.selectbox("Select Produced Agent Definition to Load:", list(available_agents.keys()))
    selected_agent_path = available_agents[selected_agent_label]

    if selected_agent_path.exists():
        runner = GenericAgentRunner.from_json_file(selected_agent_path)
        st.caption(
            f"**Loaded ID:** `{runner.agent_def.agent_id}` (`{runner.agent_def.version}`) · "
            f"**Corpus:** `{runner.agent_def.document_folder}` · "
            f"**Attached Tools:** `{runner.agent_def.selected_tools}` · "
            f"**Retrieval:** `{runner.agent_def.retrieval_config.retrieval_strategy}` (`top_k={runner.agent_def.retrieval_config.top_k}`)"
        )

        sample_queries = (
            [
                "How many working days of annual leave do Band S3-S4 staff get, and how many unused days can be carried over past March 31?",
                "What is today's live USD to EUR currency conversion rate for my shore salary transfer and our NASDAQ stock option vesting price?",
                "A Band S3 Superintendent flies 7 hours to Tokyo and adds 3 personal bleisure days. What cabin class, hotel cap, and evacuation insurance rider apply?",
            ]
            if "HR" in selected_agent_label
            else [
                "Calculate the total landed order cost for 4 units of SP-ME-101 from SUP-NORDIC via Standard Sea delivery (Bonded), and state who must approve it.",
                "Check live port weather at Rotterdam and Singapore and tell me if offshore launch transfer is allowed under the 25-knot threshold.",
                "Can I order a non-OEM aftermarket replacement for part SP-ME-101 to save 30% during an urgent vessel emergency?",
            ]
        )
        picked_sample = st.selectbox("Quick-Test Sample Question (or type any question below):", sample_queries)
        user_q = st.text_input("Ask the Loaded Agent:", value=picked_sample)

        if st.button("Send Query to Loaded Agent", type="primary"):
            turn = runner.run_turn(user_q)
            st.markdown("### 🤖 Agent Response")
            st.markdown(turn.response)
            c_src, c_tool = st.columns(2)
            with c_src:
                st.markdown("**Retrieved Chunks & Scores:**")
                st.json(turn.retrieved_chunks)
            with c_tool:
                st.markdown("**Executed Tool Calls & Outputs:**")
                st.json(turn.tool_outputs if turn.tool_outputs else {"tools_called": []})
    else:
        st.info("Run the demo pipeline first to generate the agent definition JSON.")

# ---------------------------------------------------------------------------
# TAB 4: STRETCH GOALS DASHBOARD (Prompt Tournament, Human Baseline, Regression Mode)
# ---------------------------------------------------------------------------
with tab_stretch:
    st.subheader("🚀 Stretch Goals Evidence Dashboard")
    st_tourn, st_human, st_reg = st.tabs(
        [
            "🏆 Stretch 1: Prompt Tournament Comparison",
            "⚖️ Stretch 4: Factory vs. Human Baseline",
            "🔄 Stretch 5: Document-Change Regression Mode (v1 -> v2)",
        ]
    )
    demo1_art = PROJECT_ROOT / "artifacts" / "demo1_maritime_hr"
    demo2_art = PROJECT_ROOT / "artifacts" / "demo2_ship_spares"

    with st_tourn:
        if (demo1_art / "prompt_tournament.json").exists():
            st.markdown("#### Demo 1 (Maritime HR) — 3-Archetype Prompt Tournament")
            st.json(json.loads((demo1_art / "prompt_tournament.json").read_text(encoding="utf-8")))
        if (demo2_art / "prompt_tournament.json").exists():
            st.markdown("#### Demo 2 (Ship Spares) — 3-Archetype Prompt Tournament")
            st.json(json.loads((demo2_art / "prompt_tournament.json").read_text(encoding="utf-8")))

    with st_human:
        if (demo1_art / "human_vs_factory_comparison.md").exists():
            st.markdown((demo1_art / "human_vs_factory_comparison.md").read_text(encoding="utf-8"))

    with st_reg:
        if (demo1_art / "regression_report.md").exists():
            st.markdown((demo1_art / "regression_report.md").read_text(encoding="utf-8"))
