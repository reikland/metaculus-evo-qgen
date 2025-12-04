#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import textwrap
from typing import Dict, Any, List

from openrouter import call_openrouter_raw
from parser import parse_proto_questions_from_text
from prompts import EXP_SYS, EXP_USER_TMPL
from utils.mock import mock_proto_questions


def build_parents_block(parents: List[Dict[str, Any]]) -> str:
    """
    Readable text for extension model. Will NOT be parsed, only read by LLM.
    """
    chunks = []
    for i, p in enumerate(parents, start=1):
        chunk = textwrap.dedent(
            f"""
            PARENT {i}
            Role: {p.get('role', 'VARIANT')}
            Title: {p.get('title', '')}
            Question: {p.get('question', '')}
            Angle: {p.get('angle', '')}
            Candidate-source: {p.get('candidate_source', '')}
            """
        ).strip()
        chunks.append(chunk)
    return "\n\n".join(chunks)


def expand_questions_around_kept(
    parents: List[Dict[str, Any]],
    seed: str,
    tags: List[str],
    horizon: str,
    m: int,
    model: str,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Generates m children per parent via the main model.
    This is a SINGLE global query (all parents at once).
    """
    if not parents or m <= 0:
        return {"children": [], "raw_output": ""}

    if dry_run:
        children: List[Dict[str, Any]] = []
        for p_idx, p in enumerate(parents):
            for j in range(m):
                children.append(
                    {
                        "role": "VARIANT",
                        "angle": f"mock child #{j+1} of parent {p_idx+1}",
                        "title": f"[MOCK CHILD] {p.get('title', '')} – var {j+1}",
                        "question": "Mock child question, mutated around the parent theme?",
                        "candidate_source": p.get("candidate_source", ""),
                    }
                )
        return {
            "children": children,
            "raw_output": "",
        }

    parents_block = build_parents_block(parents)
    total_blocks = len(parents) * m

    user_text = EXP_USER_TMPL.format(
        m=m,
        total_blocks=total_blocks,
        parents_block=parents_block,
    )

    raw = call_openrouter_raw(
        messages=[
            {"role": "system", "content": EXP_SYS},
            {"role": "user", "content": user_text},
        ],
        model=model,
        max_tokens=4000,
        temperature=0.6,
    )

    children = parse_proto_questions_from_text(raw)

    return {
        "children": children,
        "raw_output": raw,
    }
