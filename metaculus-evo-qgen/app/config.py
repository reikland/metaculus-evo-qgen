#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os

# ============================================================
# CONFIG / CONSTANTS
# ============================================================

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL_ENV = os.environ.get("OPENROUTER_MODEL", "").strip()

REFERER = "https://localhost"
TITLE = "Metaculus – Evolutionary Proto Question Generator"

# Modèle principal (génération + extension)
DEFAULT_MAIN_MODEL = OPENROUTER_MODEL_ENV or "openai/gpt-5.1"
# Modèle léger (judge résolvabilité + info)
DEFAULT_JUDGE_MODEL = "openai/gpt-4o-mini"
