# -*- coding: utf-8 -*-
"""
Melek Core Package
==================
🕊  Ana Orkestratör ve Self-Healing Çekirdeği.
"""

import sys
import os

# Reconfigure stdout/stderr to handle UTF-8 emojis without crashing on Windows cp1254
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Dynamic workspace path resolution
WORKSPACE_DIR = r"c:/Users/Muhte/Desktop/My kütüphane python"
LIBRARY_PATHS = [
    os.path.join(WORKSPACE_DIR, "Melek gözleri"),
    os.path.join(WORKSPACE_DIR, "melek-voice-mele-in-ses-telleri--master"),
    os.path.join(WORKSPACE_DIR, "melek_docs/src"),
    os.path.join(WORKSPACE_DIR, "melek_fetch"),
    os.path.join(WORKSPACE_DIR, "melek_media"),
    os.path.join(WORKSPACE_DIR, "melek_memory"),
    os.path.join(WORKSPACE_DIR, "melek_routine"),
    os.path.join(WORKSPACE_DIR, "melek_shell/src"),
    os.path.join(WORKSPACE_DIR, "melek_sys (Sistem ve Donanım İzleyici)"),
    os.path.join(WORKSPACE_DIR, "melek_translate"),
    os.path.join(WORKSPACE_DIR, "meleknotes/src"),
    os.path.join(WORKSPACE_DIR, "trmath-2.0.0/src")
]

for p in LIBRARY_PATHS:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

from .orchestrator import MelekCoreOrchestrator
from .models import StepStatus, PipelineStep, HealAttempt
from .event_bus import EventBus
from .router import LLMRouter, HealGuide
from .decomposer import TaskDecomposer

__all__ = [
    "MelekCoreOrchestrator",
    "StepStatus",
    "PipelineStep",
    "HealAttempt",
    "EventBus",
    "LLMRouter",
    "HealGuide",
    "TaskDecomposer"
]
