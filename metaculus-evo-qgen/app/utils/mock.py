#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Dict, Any


def mock_proto_questions(seed: str, n: int) -> List[Dict[str, Any]]:
    """
    Generate fake proto-questions for dry_run.
    """
    out: List[Dict[str, Any]] = []
    prefix = seed.strip().split("\n")[0][:60] or "Example topic"
    for i in range(n):
        role = "CORE" if i < 2 else "VARIANT"
        angle = "anchor question" if i < 2 else f"variant angle #{i}"
        out.append(
            {
                "role": role,
                "angle": angle,
                "title": f"[MOCK] {prefix} – Q{i+1}",
                "question": "Will the mocked event occur before 2035-12-31?",
                "candidate_source": "Mock dataset / World Bank / Reuters",
            }
        )
    return out
