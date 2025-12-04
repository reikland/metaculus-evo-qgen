
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Dict, Any, List, Tuple

from generator import generate_initial_questions
from judge import judge_initial_questions, select_top_k
from expander import expand_questions_around_kept


def run_evolutionary_pipeline(
    seed: str,
    tags: List[str],
    horizon: str,
    n_initial: int,
    k_keep: int,
    expansion_factor: int,
    main_model: str,
    judge_model: str,
    dry_run: bool = False,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Exécute le pipeline complet N -> K -> K×factor et renvoie :
    - evo_result : dict pour l'UI
    - stats : dict avec infos pour warnings
    """

    # 1) Génération initiale
    gen_res = generate_initial_questions(
        seed=seed,
        tags=tags,
        horizon=horizon,
        n=n_initial,
        model=main_model,
        dry_run=dry_run,
    )
    questions0 = gen_res["questions"]
    raw_gen_output = gen_res.get("raw_output", "")
    n_parsed = gen_res.get("n_parsed", len(questions0))
    n_requested = gen_res.get("n_requested", n_initial)
    attempts = gen_res.get("attempts", 1)

    if not questions0:
        raise RuntimeError("No proto-questions were parsed. Check generator prompts.")

    # 2) Judge
    judge_res0 = judge_initial_questions(
        questions=questions0,
        seed=seed,
        tags=tags,
        horizon=horizon,
        judge_model=judge_model,
        dry_run=dry_run,
    )

    selection = select_top_k(
        questions=questions0,
        judge_res=judge_res0,
        k=k_keep,
    )

    final_indices = selection["final_indices"]
    keep_final_flags = selection["keep_final_flags"]
    n_kept_initial = selection["n_kept_initial"]
    n_selected_final = selection["n_selected_final"]

    # Construire entries generation 0
    initial_entries: List[Dict[str, Any]] = []
    id_map: Dict[int, str] = {}

    for idx, q in enumerate(questions0):
        q_id = f"g0-q{idx+1}"
        id_map[idx] = q_id
        jr = judge_res0[idx]
        initial_entries.append(
            {
                "id": q_id,
                "generation": 0,
                "parent_id": None,
                "role": q.get("role", ""),
                "angle": q.get("angle", ""),
                "title": q.get("title", ""),
                "question": q.get("question", ""),
                "candidate_source": q.get("candidate_source", ""),
                "judge_keep": jr.get("keep", 0),
                "judge_resolvability": jr.get("resolvability", 0),
                "judge_info": jr.get("info", 0),
                "judge_rationale": jr.get("rationale", ""),
                "judge_raw_line": jr.get("raw_line", ""),
                "keep_final": bool(keep_final_flags[idx]),
            }
        )

    parents_for_expansion: List[Dict[str, Any]] = []
    parents_ids: List[str] = []
    for idx in final_indices:
        parents_for_expansion.append(questions0[idx])
        parents_ids.append(id_map[idx])

    # 3) Expansion
    exp_res = expand_questions_around_kept(
        parents=parents_for_expansion,
        seed=seed,
        tags=tags,
        horizon=horizon,
        m=expansion_factor,
        model=main_model,
        dry_run=dry_run,
    )

    children = exp_res.get("children", [])
    raw_exp_output = exp_res.get("raw_output", "")

    expected_children = len(parents_for_expansion) * expansion_factor

    expanded_entries: List[Dict[str, Any]] = []
    child_counter = 0
    for p_local_idx, parent_id in enumerate(parents_ids):
        for j in range(expansion_factor):
            if child_counter >= len(children):
                break
            c = children[child_counter]
            c_id = f"g1-{p_local_idx+1}-{j+1}"
            expanded_entries.append(
                {
                    "id": c_id,
                    "generation": 1,
                    "parent_id": parent_id,
                    "role": c.get("role", ""),
                    "angle": c.get("angle", ""),
                    "title": c.get("title", ""),
                    "question": c.get("question", ""),
                    "candidate_source": c.get("candidate_source", ""),
                }
            )
            child_counter += 1

    evo_result = {
        "models": {
            "main": main_model,
            "judge": judge_model,
        },
        "params": {
            "n_initial": n_initial,
            "k_keep": k_keep,
            "expansion_factor": expansion_factor,
        },
        "seed": seed,
        "tags": tags,
        "horizon": horizon,
        "initial": initial_entries,
        "expanded": expanded_entries,
        "raw_generation_output": raw_gen_output,
        "raw_expansion_output": raw_exp_output,
    }

    stats = {
        "gen": {
            "n_parsed": n_parsed,
            "n_requested": n_requested,
            "attempts": attempts,
        },
        "selection": {
            "n_kept_initial": n_kept_initial,
            "n_selected_final": n_selected_final,
        },
        "expansion": {
            "expected_children": expected_children,
            "actual_children": len(children),
        },
    }

    return evo_result, stats
