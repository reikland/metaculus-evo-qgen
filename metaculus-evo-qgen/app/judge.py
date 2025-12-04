#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import random
from typing import List, Dict, Any

from openrouter import call_openrouter_raw
from parser import parse_judge_keep_line
from prompts import JUDGE_SYS_KEEP, JUDGE_USER_TMPL_KEEP


def judge_one_question_keep(
    q: Dict[str, Any],
    seed: str,
    tags: List[str],
    horizon: str,
    judge_model: str,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Judge une question : keep / resolvability / info.
    """
    if dry_run:
        keep = random.choice([0, 1])
        resolvability = random.randint(1, 5)
        info = random.randint(1, 5)
        rationale = "Mock judge (dry run)."
        return {
            "keep": keep,
            "resolvability": resolvability,
            "info": info,
            "rationale": rationale,
            "raw_line": f"keep={keep}; resolvability={resolvability}; info={info}; rationale={rationale}",
        }

    user_text = JUDGE_USER_TMPL_KEEP.format(
        seed=seed.strip(),
        horizon=horizon.strip(),
        tags=", ".join(tags) or "unspecified",
        title=q.get("title", ""),
        question=q.get("question", ""),
        source=q.get("candidate_source", ""),
    )

    raw = call_openrouter_raw(
        messages=[
            {"role": "system", "content": JUDGE_SYS_KEEP},
            {"role": "user", "content": user_text},
        ],
        model=judge_model,
        max_tokens=256,
        temperature=0.0,
    )

    first_line = ""
    for ln in raw.splitlines():
        if "keep=" in ln:
            first_line = ln.strip()
            break
    if not first_line:
        raise RuntimeError(f"Judge returned no parsable line: {raw!r}")

    parsed = parse_judge_keep_line(first_line)
    return parsed


def judge_initial_questions(
    questions: List[Dict[str, Any]],
    seed: str,
    tags: List[str],
    horizon: str,
    judge_model: str,
    dry_run: bool = False,
) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for q in questions:
        res = judge_one_question_keep(
            q=q,
            seed=seed,
            tags=tags,
            horizon=horizon,
            judge_model=judge_model,
            dry_run=dry_run,
        )
        results.append(res)
    return results


def select_top_k(
    questions: List[Dict[str, Any]],
    judge_res: List[Dict[str, Any]],
    k: int,
) -> Dict[str, Any]:
    """
    Selects K questions:
    - priority to keep=1,
    - sort by resolvability then info,
    - fill-up with keep=0 if necessary.
    """
    n = len(questions)
    if n != len(judge_res):
        raise ValueError("questions and judge_res length mismatch")

    indices = list(range(n))

    def score_tuple(i: int):
        jr = judge_res[i]
        # higher resolvability, then info
        return (jr.get("resolvability", 0), jr.get("info", 0))

    kept_indices = [i for i in indices if judge_res[i].get("keep", 0) == 1]
    not_kept_indices = [i for i in indices if i not in kept_indices]

    # tri décroissant (resolvability, info)
    kept_indices_sorted = sorted(kept_indices, key=score_tuple, reverse=True)
    not_kept_sorted = sorted(not_kept_indices, key=score_tuple, reverse=True)

    final_indices: List[int] = []

    # d'abord les keep=1
    for i in kept_indices_sorted:
        if len(final_indices) >= k:
            break
        final_indices.append(i)

    # si pas assez, compléter avec les meilleurs "keep=0"
    if len(final_indices) < k:
        for i in not_kept_sorted:
            if len(final_indices) >= k:
                break
            final_indices.append(i)

    # Au final, on ne garde que min(k, n)
    final_indices = final_indices[: min(k, n)]

    # Marquage keep_final
    keep_final_flags = [False] * n
    for idx in final_indices:
        keep_final_flags[idx] = True

    return {
        "final_indices": final_indices,
        "keep_final_flags": keep_final_flags,
        "n_kept_initial": len(kept_indices),
        "n_selected_final": len(final_indices),
    }
