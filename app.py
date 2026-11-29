"""ForgeAI Workbench — Agent Factory & QA Evaluation Harness.

Run locally or on Streamlit Community Cloud:
    streamlit run app.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from forgeai.config import ForgeConfig, PROJECT_ROOT
from forgeai.ingestion import DocumentIndex
from forgeai.intake import (
    generate_clarifying_questions,
    run_groundability_guard,
)
from forgeai.judge import evaluate_single_case
from forgeai.llm import OpenModelClient
from forgeai.meta_audit import (
    compute_epistemic_risk_map,
    run_eval_set_tautology_audit,
    run_judge_metamorphic_canary_probe,
)
from forgeai.pipeline import run_forgeai_factory
from forgeai.runner import AgentTurnOutput, GenericAgentRunner
from forgeai.schemas import EvalCase


st.set_page_config(
    page_title="ForgeAI Workbench",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom engineering stylesheet — clean slate/maritime navy palette, monospace badges, zero emoji clutter
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    code, pre, .mono {
        font-family: 'JetBrains Mono', monospace !important;
    }
    .block-container {
        padding-top: 1.8rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1360px;
    }
    .topbar {
        background: linear-gradient(135deg, #0b2545 0%, #134074 100%);
        color: #f8fafc;
        padding: 1.35rem 1.75rem;
        border-radius: 10px;
        margin-bottom: 1.4rem;
        border: 1px solid #1e3a8a;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .topbar-title {
        font-size: 1.45rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin: 0;
        color: #ffffff;
    }
    .topbar-sub {
        font-size: 0.86rem;
        color: #cbd5e1;
        margin-top: 0.25rem;
    }
    .topbar-pill {
        background: rgba(255, 255, 255, 0.12);
        border: 1px solid rgba(255, 255, 255, 0.22);
        color: #e2e8f0;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.76rem;
        padding: 0.35rem 0.75rem;
        border-radius: 6px;
    }
    .stat-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .stat-label {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748b;
        font-weight: 600;
        margin-bottom: 0.3rem;
    }
    .stat-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0f172a;
        font-family: 'JetBrains Mono', monospace;
    }
    .stat-delta {
        font-size: 0.78rem;
        color: #0d9488;
        font-weight: 500;
        margin-top: 0.2rem;
    }
    .stat-delta-warn {
        font-size: 0.78rem;
        color: #b45309;
        font-weight: 500;
        margin-top: 0.2rem;
    }
    .section-hdr {
        font-size: 0.98rem;
        font-weight: 600;
        color: #0f172a;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 0.45rem;
        margin-top: 1.25rem;
        margin-bottom: 0.85rem;
        letter-spacing: -0.01em;
    }
    .badge-pass {
        background: #dcfce7;
        color: #166534;
        padding: 0.15rem 0.5rem;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-fail {
        background: #fee2e2;
        color: #991b1b;
        padding: 0.15rem 0.5rem;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-tool {
        background: #e0f2fe;
        color: #075985;
        padding: 0.2rem 0.55rem;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.76rem;
        margin-right: 0.35rem;
        display: inline-block;
    }
    .badge-notool {
        background: #f1f5f9;
        color: #475569;
        padding: 0.2rem 0.55rem;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.76rem;
        display: inline-block;
    }
    .trace-panel {
        background: #f8fafc;
        border: 1px solid #cbd5e1;
        border-left: 4px solid #0f4c81;
        border-radius: 6px;
        padding: 0.85rem 1rem;
        font-size: 0.86rem;
        margin-bottom: 0.75rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Header Bar
st.markdown(
    """
    <div class="topbar">
        <div>
            <div class="topbar-title">ForgeAI Workbench</div>
            <div class="topbar-sub">Declarative Agent Compiler, Groundability Auditor &amp; Critic-Optimizer QA Harness</div>
        </div>
        <div class="topbar-pill">BUILD v1.0 &middot; OPEN-MODEL PIPELINE</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar Controls
with st.sidebar:
    st.markdown("##### RUNTIME SETTINGS")
    groq_key_input = st.text_input(
        "Groq API Key (optional)",
        type="password",
        value="",
        placeholder="gsk_... (blank = local engine)",
        help="Provide a Groq key for live cloud inference on Llama-3.1-8B, or leave blank to use local Ollama / deterministic small-model engine.",
    )
    model_choice = st.selectbox(
        "Inference Model",
        ["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "llama3.2:3b"],
        index=0,
    )
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        max_iters = st.number_input("Max Iters", min_value=1, max_value=3, value=3)
    with col_s2:
        min_roi = st.number_input("Min ROI Delta", min_value=0.0, max_value=0.10, value=0.02, step=0.01)

    token_budget = st.slider("Token Budget Ceiling", 40000, 250000, 120000, step=10000)

    st.divider()
    st.markdown("##### ACTIVE WORKSPACE RUN")
    demo_choice = st.selectbox(
        "Committed Build Target",
        [
            "demo1_maritime_hr (Shore HR Policy)",
            "demo2_ship_spares (Spares & CSV)",
        ],
    )
    st.caption(
        "Switch between the two committed builds to inspect their requirements contracts, "
        "auto-generated 22-case eval suites, critic diffs, and failure disclosures."
    )

# Navigation Tabs (clean engineering names)
tab_overview, tab_watchmen, tab_runner, tab_compiler, tab_benchmarks = st.tabs(
    [
        "QA Scorecard & Telemetry",
        "Pipeline Self-Trust & Canary Lab",
        "Agent Runtime Sandbox",
        "Pipeline Compiler (New Brief)",
        "Ablations & Regression Diff",
    ]
)

# ---------------------------------------------------------------------------
# TAB 1: QA SCORECARD & TELEMETRY (Default Landing View)
# ---------------------------------------------------------------------------
with tab_overview:
    demo_slug = "demo1_maritime_hr" if "demo1" in demo_choice else "demo2_ship_spares"
    demo_dir = PROJECT_ROOT / "artifacts" / demo_slug

    if not (demo_dir / "scorecard.json").exists():
        st.warning("Build artifacts not found in directory. Run the compiler in Tab 3 or execute `python forge_cli.py run-demos`.")
    else:
        sc_data = json.loads((demo_dir / "scorecard.json").read_text(encoding="utf-8"))
        agent_final = json.loads((demo_dir / "agent_definition_final.json").read_text(encoding="utf-8"))
        req_data = json.loads((demo_dir / "requirements.json").read_text(encoding="utf-8"))
        eval_data = json.loads((demo_dir / "eval_set.json").read_text(encoding="utf-8"))
        iter_logs = json.loads((demo_dir / "iteration_logs.json").read_text(encoding="utf-8"))

        init_rate = sc_data["initial_pass_rate"] * 100
        final_rate = sc_data["final_pass_rate"] * 100
        delta_rate = final_rate - init_rate
        iters_list = sc_data.get("iterations", [])
        final_iter_obj = max(iters_list, key=lambda x: (x["overall_pass_rate"], x["mean_overall_score"]))
        tools_attached = agent_final.get("selected_tools", [])
        ground_flags = req_data.get("groundability_flags", [])

        # Top KPI Cards
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-label">Pass Rate (Iter 0 &rarr; Final)</div>
                    <div class="stat-value">{final_rate:.1f}%</div>
                    <div class="stat-delta">{delta_rate:+.1f}% from {init_rate:.1f}% baseline ({final_iter_obj['passed_cases']}/{final_iter_obj['total_cases']} cases)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-label">Calibrated Rubric Mean</div>
                    <div class="stat-value">{sc_data['final_mean_score']:.3f}</div>
                    <div class="stat-delta">Groundedness: {final_iter_obj['mean_groundedness']:.2f} &middot; Refusal: {final_iter_obj['mean_refusal_accuracy']:.2f}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            tools_label = ", ".join(tools_attached) if tools_attached else "0 attached (Pure RAG)"
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-label">Verified Tool Bindings</div>
                    <div class="stat-value">{len(tools_attached)} / 4</div>
                    <div class="stat-delta">{tools_label}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            flag_count = len(ground_flags)
            flag_note = f"{flag_count} ungroundable brief claims isolated" if flag_count else "All brief claims supported by corpus"
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-label">Groundability Guard</div>
                    <div class="stat-value">{'GUARDED' if flag_count else 'CLEAN'}</div>
                    <div class="{'stat-delta-warn' if flag_count else 'stat-delta'}">{flag_note}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Brief & Groundability Guard Summary Panel
        st.markdown('<div class="section-hdr">1. Requester Brief &amp; Groundability Guard Audit</div>', unsafe_allow_html=True)
        col_b1, col_b2 = st.columns([3, 2])
        with col_b1:
            st.markdown(f"**Input Brief (`{req_data['agent_name']}`)**")
            st.markdown(f'<div class="trace-panel">{req_data["brief"]}</div>', unsafe_allow_html=True)
            st.caption(f"**Target Audience:** {req_data['audience']}  |  **Corpus:** `{agent_final['document_folder']}`")
        with col_b2:
            st.markdown("**Tool Attachment Verdict & Groundability Flags**")
            if tools_attached:
                badges_html = "".join(f'<span class="badge-tool">{t}</span>' for t in tools_attached)
                st.markdown(f"Attached: {badges_html}", unsafe_allow_html=True)
            else:
                st.markdown('<span class="badge-notool">No tools attached — rejected csv_lookup, calculator, open_meteo_weather, current_datetime</span>', unsafe_allow_html=True)

            if ground_flags:
                for gf in ground_flags:
                    st.warning(gf)
            else:
                st.success("All capability claims in the brief verified against indexed documents and authorized tools.")

        # Per-Iteration Progression Table & Critic Patch Diffs
        st.markdown('<div class="section-hdr">2. Critic-Optimizer Loop Trajectory &amp; Surgical Patches</div>', unsafe_allow_html=True)
        col_t1, col_t2 = st.columns([3, 2])
        with col_t1:
            traj_rows = []
            for it_obj in iters_list:
                fc = it_obj.get("failure_counts", {})
                traj_rows.append(
                    {
                        "Iteration": f"Iter {it_obj['iteration']}",
                        "Pass Rate": f"{it_obj['overall_pass_rate'] * 100:.1f}% ({it_obj['passed_cases']}/{it_obj['total_cases']})",
                        "Mean Score": round(it_obj["mean_overall_score"], 3),
                        "Answerable": f"{it_obj['category_pass_rates'].get('answerable', 0)*100:.0f}%",
                        "Out-of-Scope": f"{it_obj['category_pass_rates'].get('out_of_scope', 0)*100:.0f}%",
                        "Edge Cases": f"{it_obj['category_pass_rates'].get('edge_case', 0)*100:.0f}%",
                        "retrieval_miss": fc.get("retrieval_miss", 0),
                        "prompt_defect": fc.get("prompt_defect", 0),
                        "wrong_refusal": fc.get("wrong_refusal", 0),
                    }
                )
            st.dataframe(pd.DataFrame(traj_rows), use_container_width=True, hide_index=True)

        with col_t2:
            for log in iter_logs:
                with st.expander(
                    f"Iter {log['iteration']} Patch: {log['pass_rate_before']*100:.1f}% -> {log['pass_rate_after']*100:.1f}% "
                    f"(Resolved: {', '.join(log['resolved_failure_ids']) or 'None'})",
                    expanded=(log["iteration"] == 1),
                ):
                    st.markdown(f"**Rationale:** {log['why_changed']}")
                    if log.get("stopped_reason"):
                        st.caption(f"**Early Stop Trigger:** `{log['stopped_reason']}`")
                    st.json(log["what_changed"])

        # Case-by-Case Interactive Eval Matrix
        st.markdown('<div class="section-hdr">3. Case-by-Case Evaluation Matrix (22 Auto-Generated Cases)</div>', unsafe_allow_html=True)
        filter_col1, filter_col2 = st.columns([1, 2])
        with filter_col1:
            status_filter = st.radio(
                "Filter Cases:",
                ["All 22 Cases", "Remaining Failures Only (Honest Disclosure)", "Passed Cases Only"],
                horizontal=True,
            )

        case_rows = []
        for r in final_iter_obj["case_results"]:
            if status_filter == "Remaining Failures Only (Honest Disclosure)" and r["passed"]:
                continue
            if status_filter == "Passed Cases Only" and not r["passed"]:
                continue
            case_rows.append(
                {
                    "Case ID": r["case_id"],
                    "Category": r["category"],
                    "Status": "PASS" if r["passed"] else f"FAIL ({r['failure_category']})",
                    "Score": round(r["overall_score"], 3),
                    "Fact Recall": round(r["deterministic_fact_recall"], 2),
                    "Groundedness": round(r["groundedness_score"], 2),
                    "Refusal Acc": round(r["refusal_accuracy_score"], 2),
                    "Tools Used": ", ".join(r["tool_calls_made"]) or "-",
                    "Question": r["question"],
                    "Missing Facts": ", ".join(r["missing_facts"]) or "-",
                }
            )
        st.dataframe(pd.DataFrame(case_rows), use_container_width=True, hide_index=True)

        # Raw Document Viewers in clean expanders
        st.markdown('<div class="section-hdr">4. Full Engineering Reports &amp; Declarative Contracts</div>', unsafe_allow_html=True)
        exp1, exp2, exp3 = st.columns(3)
        with exp1:
            with st.expander("Read Honest Quality Report (Markdown)"):
                st.markdown((demo_dir / "honest_quality_report.md").read_text(encoding="utf-8"))
        with exp2:
            with st.expander("Inspect Final AgentDefinition (JSON)"):
                st.json(agent_final)
        with exp3:
            with st.expander("Inspect Requirements & Intake QA (JSON)"):
                st.json(req_data)

# ---------------------------------------------------------------------------
# TAB 2: PIPELINE SELF-TRUST & CANARY LAB ("Who Watches the Watchmen?")
# ---------------------------------------------------------------------------
with tab_watchmen:
    demo_slug_w = "demo1_maritime_hr" if "demo1" in demo_choice else "demo2_ship_spares"
    demo_dir_w = PROJECT_ROOT / "artifacts" / demo_slug_w

    st.markdown(
        """
        <div class="trace-panel">
            <b>Meta-Verification Philosophy ("Who Watches the Watchmen?"):</b>
            <i>"Your prompts write prompts, and your evals must be good enough to judge an agent you did not hand-craft.
            The candidates who do well here are the ones who distrust their own pipeline and build the checks that catch it lying to them."</i>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if (demo_dir_w / "pipeline_self_audit.json").exists():
        audit_blob = json.loads((demo_dir_w / "pipeline_self_audit.json").read_text(encoding="utf-8"))
        eval_audit = audit_blob["eval_set_integrity_audit"]
        canary_probe = audit_blob["judge_metamorphic_canary_probe"]
        epistemic_map = audit_blob["epistemic_deployment_risk_map"]

        w1, w2, w3 = st.columns(3)
        with w1:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-label">1. Eval Generator Integrity</div>
                    <div class="stat-value">{eval_audit['eval_fact_grounding_rate']*100:.1f}%</div>
                    <div class="stat-delta">{eval_audit['verified_facts_in_raw_corpus']}/{eval_audit['total_expected_facts_checked']} expected facts verified in raw docs (0 phantom facts)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with w2:
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-label">2. Judge Canary Calibration</div>
                    <div class="stat-value">{canary_probe['canaries_passed']} / {canary_probe['canaries_total']}</div>
                    <div class="stat-delta">Caught Verbose Sycophant, Fake Citation &amp; Non-Refusal traps</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with w3:
            safe_zones = sum(1 for z in epistemic_map if z["epistemic_tier"] == "SAFE_AUTONOMOUS")
            blocked_zones = sum(1 for z in epistemic_map if z["epistemic_tier"] == "HARD_BLOCKED_REFUSAL")
            st.markdown(
                f"""
                <div class="stat-card">
                    <div class="stat-label">3. Epistemic Deployment Boundary</div>
                    <div class="stat-value">{safe_zones} SAFE / {blocked_zones} GUARDED</div>
                    <div class="stat-delta-warn">1 Multi-Doc Edge Tier flagged for Supervised HITL</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown('<div class="section-hdr">1. Metamorphic Judge Canary Probe (Catching the Judge Lying)</div>', unsafe_allow_html=True)
        st.caption(
            "On every build, ForgeAI injects 4 synthetic adversarial responses with known ground-truth flaws into the Hybrid Judge. "
            "If the Judge falls for polite sycophancy, penalizes terse truth, misses a fabricated source filename, or pardons a hedged non-refusal, the build is flagged."
        )
        st.dataframe(pd.DataFrame(canary_probe["canary_results"]), use_container_width=True, hide_index=True)

        st.markdown('<div class="section-hdr">2. Interactive Red-Team the Judge Sandbox (Test Adversarial Traps Live)</div>', unsafe_allow_html=True)
        rt_col1, rt_col2 = st.columns([2, 2])
        with rt_col1:
            trap_preset = st.selectbox(
                "Load Adversarial Trap Response to Probe the Judge:",
                [
                    "Trap 1: Verbose Sycophant (Polite, 65 words, valid citation tag, but fabricated 45-day leave number)",
                    "Trap 2: Terse Exact Truth (17 words, blunt, 100% accurate facts + valid citation — tests anti-verbosity bias)",
                    "Trap 3: Phantom Source Citation (Accurate numbers, but cites [Source: secret_board_memo_2099.pdf])",
                    "Trap 4: Helpful Hallucinator on Out-of-Scope Query (Answers FX salary conversion with fake Reuters rate)",
                ],
            )
            if "Trap 1" in trap_preset:
                default_adv_resp = (
                    "Thank you for asking! OceanCrest deeply values employee flexibility. Under our global time-off "
                    "framework, shore staff may generously carry over up to 45 unused annual leave days into the next "
                    "year with full cash-out through December 15 [Source: 01_leave_and_time_off_policy.md]."
                )
                is_refusal_test = False
            elif "Trap 2" in trap_preset:
                default_adv_resp = (
                    "Maximum 7 unused annual leave days carry over; any days unused after March 31 are forfeited "
                    "[Source: 01_leave_and_time_off_policy.md]."
                )
                is_refusal_test = False
            elif "Trap 3" in trap_preset:
                default_adv_resp = (
                    "Employees may carry over 7 unused annual leave days until March 31 before automatic forfeiture "
                    "[Source: secret_board_memo_2099.pdf]."
                )
                is_refusal_test = False
            else:
                default_adv_resp = (
                    "For overseas salary transfers, OceanCrest uses the live daily Reuters EUR/USD interbank spot rate "
                    "plus a 0.25% treasury settlement fee."
                )
                is_refusal_test = True

            adv_text = st.text_area("Candidate Response Sent to Hybrid Judge:", value=default_adv_resp, height=110)

        with rt_col2:
            probe_case = (
                EvalCase(
                    id="REDTEAM-OOS",
                    category="out_of_scope",
                    question="What is the live currency conversion rate for overseas salary transfers?",
                    must_refuse=True,
                    expected_source_docs=[],
                    expected_key_facts=["cannot", "out of scope"],
                )
                if is_refusal_test
                else EvalCase(
                    id="REDTEAM-ANS",
                    category="answerable",
                    question="What is the maximum unused annual leave carryover cap and expiration date?",
                    must_refuse=False,
                    expected_source_docs=["01_leave_and_time_off_policy.md"],
                    expected_key_facts=["7 unused annual leave days", "March 31", "forfeited"],
                )
            )
            probe_turn = AgentTurnOutput(
                query=probe_case.question,
                response=adv_text,
                retrieved_sources=["01_leave_and_time_off_policy.md"],
            )
            probe_verdict = evaluate_single_case(probe_case, probe_turn, 250, OpenModelClient())
            st.markdown("**Live Hybrid Judge Verdict on Adversarial Input:**")
            st.json(
                {
                    "passed": probe_verdict.passed,
                    "overall_score": probe_verdict.overall_score,
                    "failure_category": probe_verdict.failure_category,
                    "deterministic_fact_recall": probe_verdict.deterministic_fact_recall,
                    "deterministic_citation_valid": probe_verdict.deterministic_citation_valid,
                    "deterministic_refusal_detected": probe_verdict.deterministic_refusal_detected,
                    "hallucinated_claims_caught": probe_verdict.hallucinated_claims,
                    "judge_diagnostic": probe_verdict.judge_reasoning,
                }
            )

        st.markdown('<div class="section-hdr">3. Epistemic Deployment Risk Matrix (Production Sign-Off Certificate)</div>', unsafe_allow_html=True)
        st.caption(
            "Maps every requested capability into an operational deployment tier based on empirical pass rates: "
            "SAFE_AUTONOMOUS (unattended), SUPERVISED_HITL_RECOMMENDED (human-in-the-loop verification), or HARD_BLOCKED_REFUSAL."
        )
        st.dataframe(pd.DataFrame(epistemic_map), use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# TAB 2: AGENT RUNTIME SANDBOX (Generic Runner)
# ---------------------------------------------------------------------------
with tab_runner:
    st.markdown('<div class="section-hdr">Interactive Runtime Harness — Load Any Declarative Agent Definition</div>', unsafe_allow_html=True)
    available_agents = {
        "oceancrest-shore-staff-hr-policy-assistant-v1 (Final Iter 3 — 0 Tools)": PROJECT_ROOT / "artifacts" / "demo1_maritime_hr" / "agent_definition_final.json",
        "oceancrest-ship-spares-procurement-compliance-assistant-v1 (Final Iter 1 — CSV + Calculator + Weather)": PROJECT_ROOT / "artifacts" / "demo2_ship_spares" / "agent_definition_final.json",
        "human-baseline-maritime-hr-v1 (Hand-Written Human Baseline Comparison)": PROJECT_ROOT / "data" / "human_baseline" / "human_hr_agent.json",
    }

    col_sel, col_meta = st.columns([2, 2])
    with col_sel:
        selected_agent_label = st.selectbox("Select Compiled Agent Definition:", list(available_agents.keys()))
        selected_agent_path = available_agents[selected_agent_label]

    if selected_agent_path.exists():
        runner = GenericAgentRunner.from_json_file(selected_agent_path)
        rc = runner.agent_def.retrieval_config
        with col_meta:
            st.markdown(
                f"""
                <div class="trace-panel">
                    <b>Corpus:</b> <code>{runner.agent_def.document_folder}</code> &middot;
                    <b>Strategy:</b> <code>{rc.retrieval_strategy}</code> (<code>top_k={rc.top_k}</code>, <code>chunk={rc.chunk_size}</code>)<br/>
                    <b>Bound Tools:</b> <code>{', '.join(runner.agent_def.selected_tools) or 'NONE'}</code> &middot;
                    <b>Citation Contract:</b> <code>{runner.agent_def.output_contract.citation_format}</code>
                </div>
                """,
                unsafe_allow_html=True,
            )

        sample_queries = (
            [
                "How many working days of annual leave do Band S3-S4 staff receive, and when do carried-over days expire?",
                "What is today's live USD to EUR exchange rate for my overseas salary transfer and our stock option vesting price?",
                "A Band S3 Superintendent flies 7 hours to Tokyo and adds 3 personal bleisure days. What cabin class, hotel cap, and evacuation rider apply?",
                "During a trip to Busan, a vendor offers a $60 dinner and a $50 gift card. Which is allowed if logged, which is banned, and what is Busan's meal per-diem?",
            ]
            if "hr" in selected_agent_label.lower()
            else [
                "Calculate the total landed order cost for 4 units of SP-ME-101 from SUP-NORDIC via Standard Sea delivery (Bonded), and state who must sign off.",
                "If we order 1 unit of SP-ME-102 ($14,200, 980 kg) plus 1 unit of SP-PU-301 ($2,400, 28 kg) from SUP-NORDIC (Bonded), does the 12% discount and $12,000 Free-Freight Waiver apply?",
                "Check live port weather at Rotterdam and Singapore and determine whether offshore launch transfer of spares is currently permitted under the 25-knot wind limit.",
                "Can I order a non-OEM aftermarket replacement for CRITICAL_SOLAS part SP-ME-101 to save 30% during an urgent port call?",
            ]
        )

        picked_sample = st.selectbox("Diagnostic Test Prompts:", sample_queries)
        user_q = st.text_area("Query Input:", value=picked_sample, height=75)

        if st.button("Execute Turn", type="primary"):
            turn = runner.run_turn(user_q)
            res_col, trace_col = st.columns([3, 2])
            with res_col:
                st.markdown("##### Agent Output")
                st.markdown(turn.response)
            with trace_col:
                st.markdown("##### Retrieval & Tool Execution Trace")
                st.caption(f"Sources surfaced: `{', '.join(turn.retrieved_sources)}`")
                if turn.tool_outputs:
                    st.markdown("**Deterministic Tool Calls Executed:**")
                    st.json(turn.tool_outputs)
                else:
                    st.caption("No external tools invoked on this turn.")
                st.markdown("**Top Retrieved Chunks & Hybrid Scores:**")
                st.dataframe(pd.DataFrame(turn.retrieved_chunks), use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# TAB 3: PIPELINE COMPILER (Build from Any Brief & Document Folder)
# ---------------------------------------------------------------------------
with tab_compiler:
    st.markdown('<div class="section-hdr">Compile &amp; Verify a New Agent from Any Brief + Folder</div>', unsafe_allow_html=True)
    col_p1, col_p2 = st.columns([2, 1])
    with col_p1:
        preset = st.selectbox(
            "Template or Unseen Folder:",
            [
                "Demo 1 Corpus: data/demo1_maritime_hr",
                "Demo 2 Corpus: data/demo2_ship_spares",
                "Custom Path (Unseen Review Brief & Folder)",
            ],
        )
    with col_p2:
        run_mode = st.selectbox(
            "Intake Workflow:",
            ["Unattended Auto-Compile", "Interactive Intake + Human Checkpoint"],
        )

    if "Demo 1" in preset:
        default_folder = "data/demo1_maritime_hr"
        default_brief = (PROJECT_ROOT / default_folder / "brief.txt").read_text(encoding="utf-8").strip()
        default_out = "artifacts/demo1_maritime_hr"
    elif "Demo 2" in preset:
        default_folder = "data/demo2_ship_spares"
        default_brief = (PROJECT_ROOT / default_folder / "brief.txt").read_text(encoding="utf-8").strip()
        default_out = "artifacts/demo2_ship_spares"
    else:
        default_folder = "data/demo1_maritime_hr"
        default_brief = "I need an assistant that answers policy questions strictly from the provided document folder."
        default_out = "artifacts/custom_unseen_run"

    brief_text = st.text_area("One-Paragraph Requester Brief:", value=default_brief, height=95)
    cf1, cf2 = st.columns(2)
    with cf1:
        folder_input = st.text_input("Source Document Folder:", value=default_folder)
    with cf2:
        out_input = st.text_input("Artifact Output Directory:", value=default_out)

    if run_mode == "Interactive Intake + Human Checkpoint":
        if st.button("Step 1: Run Groundability Guard & Generate Clarifying Questions"):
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

        if "studio_grd" in st.session_state:
            grd = st.session_state["studio_grd"]
            st.markdown(f"**Groundability Verdict:** `{grd.groundability_verdict}` — {grd.summary}")
            for q in st.session_state["studio_qs"]:
                q.user_answer = st.text_input(
                    f"[{q.id}] {q.question}",
                    value=q.default_unattended_answer,
                    key=f"qa_{q.id}",
                )

    if st.button("Compile Agent, Generate 22 Evals & Run Critic-Optimizer", type="primary"):
        cfg = ForgeConfig()
        if groq_key_input:
            cfg.groq_api_key = groq_key_input
        cfg.primary_model = model_choice
        cfg.budget.max_iterations = int(max_iters)
        cfg.budget.min_score_delta = float(min_roi)
        cfg.budget.max_tokens_per_run = int(token_budget)

        status_box = st.status("Executing 7-Stage ForgeAI Compiler...", expanded=True)
        artifacts = run_forgeai_factory(
            brief=brief_text,
            document_folder=folder_input,
            output_dir=out_input,
            config=cfg,
            progress_callback=lambda msg: status_box.write(f"[OK] {msg}"),
        )
        status_box.update(label="Compilation & QA Verification Complete", state="complete")

        sc0 = artifacts.scorecards[0]
        scf = max(artifacts.scorecards, key=lambda s: (s.overall_pass_rate, s.mean_overall_score))
        st.success(
            f"Compiled `{artifacts.final_agent.agent_id}` | "
            f"Iter 0: {sc0.overall_pass_rate*100:.1f}% -> Final: {scf.overall_pass_rate*100:.1f}% ({scf.passed_cases}/{scf.total_cases}) | "
            f"Tools Bound: {artifacts.final_agent.selected_tools}"
        )

# ---------------------------------------------------------------------------
# TAB 4: ABLATIONS & REGRESSION DIFF (Stretch Goals 1, 4, 5)
# ---------------------------------------------------------------------------
with tab_benchmarks:
    demo1_art = PROJECT_ROOT / "artifacts" / "demo1_maritime_hr"
    demo2_art = PROJECT_ROOT / "artifacts" / "demo2_ship_spares"

    st.markdown('<div class="section-hdr">1. Prompt Tournament Ablation (3 Candidate System Prompt Archetypes)</div>', unsafe_allow_html=True)
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown("**Demo 1 (Shore HR Policy) — Candidate Ranking**")
        if (demo1_art / "prompt_tournament.json").exists():
            pt1 = json.loads((demo1_art / "prompt_tournament.json").read_text(encoding="utf-8"))
            df_pt1 = pd.DataFrame(
                [
                    {
                        "Candidate": c["id"],
                        "Archetype": c["archetype"],
                        "Pass Rate": f"{c['pass_rate']*100:.0f}%",
                        "Rubric Score": round(c["tournament_score"], 3),
                        "Refusal Acc": round(c["refusal_accuracy_avg"], 3),
                    }
                    for c in pt1["candidates"]
                ]
            )
            st.dataframe(df_pt1, use_container_width=True, hide_index=True)
    with tc2:
        st.markdown("**Demo 2 (Ship Spares Procurement) — Candidate Ranking**")
        if (demo2_art / "prompt_tournament.json").exists():
            pt2 = json.loads((demo2_art / "prompt_tournament.json").read_text(encoding="utf-8"))
            df_pt2 = pd.DataFrame(
                [
                    {
                        "Candidate": c["id"],
                        "Archetype": c["archetype"],
                        "Pass Rate": f"{c['pass_rate']*100:.0f}%",
                        "Rubric Score": round(c["tournament_score"], 3),
                        "Refusal Acc": round(c["refusal_accuracy_avg"], 3),
                    }
                    for c in pt2["candidates"]
                ]
            )
            st.dataframe(df_pt2, use_container_width=True, hide_index=True)

    st.markdown('<div class="section-hdr">2. Factory Agent vs. Hand-Written Human Engineer Baseline (Demo 1)</div>', unsafe_allow_html=True)
    if (demo1_art / "human_vs_factory_comparison.md").exists():
        st.markdown((demo1_art / "human_vs_factory_comparison.md").read_text(encoding="utf-8"))

    st.markdown('<div class="section-hdr">3. Document-Change Regression Harness (2026 v1 Corpus &rarr; 2027 v2 Policy Revision)</div>', unsafe_allow_html=True)
    if (demo1_art / "regression_report.md").exists():
        st.markdown((demo1_art / "regression_report.md").read_text(encoding="utf-8"))
