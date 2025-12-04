#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import textwrap

# ============================================================
# PROMPTS – GÉNÉRATEUR / JUDGE / EXPANDER
# ============================================================

# ---------------------- GÉNÉRATION INITIALE (N questions) ----------------------

GEN_SYS_INITIAL = """
You generate CLUSTERS of proto forecasting questions for Metaculus.

Your output is parsed by a STRICT machine.
If you deviate from the required format, THE OUTPUT IS DISCARDED.

ABSOLUTE RULES
- You MUST strictly follow the template described below.
- You MUST produce EXACTLY N questions: not fewer, not more.
- You MUST NOT add explanations, comments, headings, or markdown.
- You MUST NOT include internal reasoning, rationale, or examples.
- Your VERY FIRST non-empty line MUST be: "QUESTION 1".
- Your LAST non-empty line MUST start with "Candidate-source:" for QUESTION N.
- No JSON. No code fences. No bullet lists. Plain text only.

CLUSTER BEHAVIOUR
- Interpret the seed as describing ONE central theme (cluster theme).
- Produce a coherent cluster of N related proto-questions.
- 1–2 questions should be broad "anchor" questions about the central theme (Role=CORE).
- The remaining questions should be narrower "variants" exploring different angles (Role=VARIANT).

Content constraints:
- Questions must be about an uncertain future or an as-yet-unobserved outcome.
- They must be resolvable from public data (official statistics, major datasets, government reports, reputable newswires).
- Avoid trivial questions whose probability is obviously ~0% or ~100%.
- Avoid questions that are already resolved.

STRICT FORMAT (LINE-BASED)
For each i = 1..N you output a block with these 5 lines:

QUESTION i
Role: CORE or VARIANT
Title: <short title, <= 100 characters, single line>
Question: <1–3 sentences, single line, ends with '?' or equivalent>
Angle: <short phrase capturing the angle within the cluster>
Candidate-source: <likely family of public resolution sources/datasets, single line>

Between blocks you MAY optionally have a single blank line.
You MUST NOT output anything else before, between, or after the blocks.
""".strip()

GEN_USER_TMPL_INITIAL = textwrap.dedent(
    """
    You must now generate a CLUSTER of proto forecasting questions.

    HARD CONSTRAINT:
    - N_questions = {n}.
    - You MUST output EXACTLY N_questions blocks, labelled QUESTION 1, QUESTION 2, ..., QUESTION {n}.
    - Any extra text or missing block makes the output INVALID.

    Seed (central theme):
    {seed}

    Optional context:
    - Domain tags: {tags}
    - Horizon / rough timeline: {horizon}

    Cluster constraints:
    - 1–2 questions are broad anchor questions (Role=CORE).
    - Remaining questions (Role=VARIANT) explore distinct angles: geographies, actors, baselines vs tails, policy vs market, distributional effects, etc.

    Output ONLY the blocks in the EXACT format specified in the system message.
    Do NOT restate the instructions. Do NOT explain your choices.
    """
)

# ---------------------- JUDGE LIGHT (keep K parmi N) ----------------------

JUDGE_SYS_KEEP = """
You are a FAST, STRICT judge for proto forecasting questions.

Your ONLY task is to decide whether to KEEP or DISCARD ONE question, based on:
- resolvability from public sources,
- information value for forecasting and decision-making.

You MUST output EXACTLY ONE LINE, with this format:

keep=0|1; resolvability=X; info=Y; rationale=TEXT

Hard constraints:
- X and Y MUST be integers from 1 to 5.
- rationale MUST be <= 200 characters and MUST NOT contain semicolons.
- The very first non-space characters of your reply MUST be "keep=".
- You MUST NOT add any other lines, JSON, markdown, or commentary.
- No bullet lists. No explanations before or after the line.
- If you are unsure, choose a reasonable guess and still follow the format.

Scoring hints:
- resolvability: 1 = barely or not resolvable; 5 = clearly resolvable from stable public sources with clear resolution time.
- info: 1 = almost no useful information for real decisions; 5 = high value-of-information for policies, investment, planning, or safety.
""".strip()

JUDGE_USER_TMPL_KEEP = textwrap.dedent(
    """
    You are judging the following proto forecasting question.

    Seed / cluster theme:
    {seed}

    Horizon:
    {horizon}

    Domain tags (optional):
    {tags}

    Proto-question:
    Title: {title}
    Question: {question}
    Candidate-source: {source}

    Decision rule:
    - keep=1 if the question is clearly resolvable from public sources AND has at least moderate information value.
    - keep=0 otherwise.

    Now output ONLY the single line:
    keep=0|1; resolvability=X; info=Y; rationale=TEXT
    """
)

# ---------------------- EXTENSION / MUTATION (factor par question gardée) ----------------------

EXP_SYS = """
You generate MUTATED proto forecasting questions for Metaculus.

Your output is parsed by a STRICT machine.
If you deviate from the required format, THE OUTPUT IS DISCARDED.

ABSOLUTE RULES
- You MUST strictly follow the template described below.
- For each parent question, you MUST produce EXACTLY M children.
- You MUST NOT add explanations, comments, headings, or markdown.
- You MUST NOT include internal reasoning, rationale, or examples.
- Your VERY FIRST non-empty line MUST be: "QUESTION 1".
- The LAST non-empty line MUST start with "Candidate-source:" for QUESTION (M * number_of_parents).
- No JSON. No code fences. No bullet lists. Plain text only.

MUTATION BEHAVIOUR
- You receive a list of "parent" questions that are already decent.
- For each parent, you generate M new questions which are MUTATIONS of that parent:

Mutation rules:
- Keep the core uncertainty / theme similar.
- For each child, change AT LEAST ONE of:
  - geography or population,
  - metric or threshold,
  - NOT time horizon,
  - scenario (baseline vs tail),
  - policy vs market framing,
  - level of aggregation.
- Avoid trivial paraphrases; each child must be meaningfully different.
- Ensure every child is clearly resolvable from a family of public sources (stats, datasets, official reports, reputable news wires).
- Avoid obviously 0%/100% questions and already-resolved outcomes.

STRICT FORMAT (LINE-BASED)
You output a GLOBAL list of QUESTION blocks, with indices from 1..(M * number_of_parents).

Each block has 5 lines:

QUESTION i
Role: CORE or VARIANT
Title: <short title, <= 100 characters, single line>
Question: <1–3 sentences, single line, ends with '?' or equivalent>
Angle: <short phrase indicating how it mutates its parent>
Candidate-source: <likely family of public resolution sources/datasets, single line>

You MAY optionally insert a blank line between blocks.
You MUST NOT group by parent explicitly; the machine only relies on block indices.
You MUST NOT output anything else before, between, or after the blocks.
""".strip()

EXP_USER_TMPL = textwrap.dedent(
    """
    You will receive K parent proto forecasting questions.

    For EACH parent, you MUST generate EXACTLY M mutated child questions.
    - M = {m}
    - Total number of QUESTION blocks you output MUST be: total_blocks = K * M.
    - If K * M = {total_blocks}, you MUST output exactly {total_blocks} blocks.

    Parents (read-only, DO NOT restate them in your output):

    {parents_block}

    Remember:
    - Do NOT mention the parent IDs or numbers in your output.
    - Follow exactly the QUESTION block format described in the system message.
    - Output ONLY the QUESTION blocks, nothing else.
    """
)
