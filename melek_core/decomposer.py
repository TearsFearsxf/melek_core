import logging
import asyncio
import inspect
from typing import Any, Dict, List, Tuple
from unittest.mock import MagicMock, AsyncMock

from .models import PipelineStep
from .router import LLMRouter

log = logging.getLogger("MelekCore")

def _build_mock(name: str) -> MagicMock:
    """Eksik modül için akıllı Mock nesnesi üretir."""
    mock = MagicMock(name=name)
    mock.build_context = AsyncMock(return_value={"source": name, "data": []})
    mock.capture        = AsyncMock(return_value="[MOCK OCR ÇIKTISI: 'ZeroDivisionError: division by zero']")
    mock.add_note       = AsyncMock(return_value=True)
    mock.set_reminder   = AsyncMock(return_value=True)
    mock.solve          = MagicMock(return_value=42.0)
    mock.speak          = AsyncMock(return_value=True)
    mock.fetch          = AsyncMock(return_value={"status": 200})
    mock.process_media  = AsyncMock(return_value={"frames": 0})
    mock.run_shell      = AsyncMock(return_value={"stdout": "", "returncode": 0})
    mock.get_sys_info   = AsyncMock(return_value={"cpu": 0, "ram": 0})
    mock.translate      = AsyncMock(return_value="[çevrilmiş metin]")
    mock.__repr__       = lambda s: f"<Mock:{name}>"
    return mock

# Try importing real modules with mock fallbacks
try:
    import melek_eyes as _eyes
except ImportError:
    _eyes = _build_mock("melek_eyes")

try:
    import melek_voice as _voice
except ImportError:
    _voice = _build_mock("melek_voice")

try:
    import melek_docs as _docs
except ImportError:
    _docs = _build_mock("melek_docs")

try:
    import melek_fetch as _fetch
except ImportError:
    _fetch = _build_mock("melek_fetch")

try:
    import melek_media as _media
except ImportError:
    _media = _build_mock("melek_media")

try:
    import melek_memory as _memory
except ImportError:
    _memory = _build_mock("melek_memory")

try:
    import melek_routine as _routine
except ImportError:
    _routine = _build_mock("melek_routine")

try:
    import melek_shell as _shell
except ImportError:
    _shell = _build_mock("melek_shell")

try:
    import meleksys as _sys_mod
except ImportError:
    _sys_mod = _build_mock("melek_sys")

try:
    import melek_translate as _translate
except ImportError:
    _translate = _build_mock("melek_translate")

try:
    import meleknotes as _notes
except ImportError:
    _notes = _build_mock("melek_notes")

try:
    import trmath as _trmath
except ImportError:
    _trmath = _build_mock("trmath")


# ══════════════════════════════════════════════════════════════════════════════
#  GERÇEK KÜTÜPHANELER İÇİN MODULE-LEVEL WRAPPERS
# ══════════════════════════════════════════════════════════════════════════════

if hasattr(_trmath, "TrMathEngine"):
    if not hasattr(_trmath, "solve") or inspect.ismodule(_trmath.solve):
        try:
            _trmath_engine = _trmath.TrMathEngine()
            def solve(expression, *args, **kwargs):
                res = _trmath_engine.calculate(expression)
                if not res.success:
                    raise ValueError(res.error)
                return res.result
            _trmath.solve = solve
        except Exception as e:
            log.warning(f"⚠ trmath başlatılamadı: {e}")

if hasattr(_eyes, "MelekEyes"):
    if not hasattr(_eyes, "capture") or inspect.ismodule(_eyes.capture):
        try:
            _eyes_instance = _eyes.MelekEyes()
            async def capture(*args, **kwargs):
                loop = asyncio.get_event_loop()
                screen_map = await loop.run_in_executor(None, lambda: _eyes_instance.scan_once())
                return screen_map.to_text()
            _eyes.capture = capture
        except Exception as e:
            log.warning(f"⚠ melek_eyes başlatılamadı: {e}")

if hasattr(_voice, "MelekVoice"):
    if not hasattr(_voice, "speak") or inspect.ismodule(_voice.speak):
        try:
            _voice_instance = _voice.MelekVoice()
            async def speak(text, *args, **kwargs):
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, lambda: _voice_instance.speak(text))
                return "[Konuşma tamamlandı]"
            _voice.speak = speak
        except Exception as e:
            log.warning(f"⚠ melek_voice başlatılamadı: {e}")

if hasattr(_notes, "MelekNotesController"):
    if not hasattr(_notes, "add_note") or inspect.ismodule(_notes.add_note):
        try:
            _notes_controller = _notes.MelekNotesController()
            async def add_note(content, *args, **kwargs):
                loop = asyncio.get_event_loop()
                res = await loop.run_in_executor(None, lambda: _notes_controller.save_note(content))
                return res.get("file_path", "[Not kaydedildi]")
            _notes.add_note = add_note
        except Exception as e:
            log.warning(f"⚠ melek_notes başlatılamadı: {e}")

if hasattr(_sys_mod, "MelekSystemMonitor"):
    if not hasattr(_sys_mod, "get_sys_info") or inspect.ismodule(_sys_mod.get_sys_info):
        try:
            _sys_monitor = _sys_mod.MelekSystemMonitor()
            async def get_sys_info(*args, **kwargs):
                return _sys_monitor.report()
            _sys_mod.get_sys_info = get_sys_info
        except Exception as e:
            log.warning(f"⚠ melek_sys başlatılamadı: {e}")

if hasattr(_docs, "MelekDocsController"):
    if not hasattr(_docs, "read") or inspect.ismodule(_docs.read):
        try:
            _docs_controller = _docs.MelekDocsController()
            _docs_controller.start()
            async def read(query, *args, **kwargs):
                res = _docs_controller.search(query)
                return "\n".join(f"{r.path} -> {r.snippet}" for r in res)
            _docs.read = read
        except Exception as e:
            log.warning(f"⚠ melek_docs başlatılamadı: {e}")

if hasattr(_fetch, "MelekFetchController"):
    if not hasattr(_fetch, "fetch") or inspect.ismodule(_fetch.fetch):
        try:
            _fetch_controller = _fetch.MelekFetchController()
            async def fetch(query, *args, **kwargs):
                return _fetch_controller.wikipedia_ozet(query)
            _fetch.fetch = fetch
        except Exception as e:
            log.warning(f"⚠ melek_fetch başlatılamadı: {e}")

if hasattr(_media, "MelekMediaController"):
    if not hasattr(_media, "process_media") or inspect.ismodule(_media.process_media):
        try:
            _media_controller = _media.MelekMediaController()
            async def process_media(*args, **kwargs):
                return str(_media_controller.list_active_audio_apps())
            _media.process_media = process_media
        except Exception as e:
            log.warning(f"⚠ melek_media başlatılamadı: {e}")

if hasattr(_memory, "MelekCognitiveMemory"):
    if not hasattr(_memory, "build_context") or inspect.ismodule(_memory.build_context):
        try:
            _memory_instance = _memory.MelekCognitiveMemory()
            async def build_context(query="", *args, **kwargs):
                payload = _memory_instance.build_context(query)
                return payload.to_json()
            _memory.build_context = build_context
        except Exception as e:
            log.warning(f"⚠ melek_memory başlatılamadı: {e}")

if hasattr(_routine, "MelekRoutineController"):
    if not hasattr(_routine, "set_reminder") or inspect.ismodule(_routine.set_reminder):
        try:
            _routine_controller = _routine.MelekRoutineController()
            _routine_controller.start()
            async def set_reminder(content, *args, **kwargs):
                return _routine_controller.add_task_natural(lambda: None, content)
            _routine.set_reminder = set_reminder
        except Exception as e:
            log.warning(f"⚠ melek_routine başlatılamadı: {e}")

if hasattr(_shell, "MelekShellController"):
    if not hasattr(_shell, "run_shell") or inspect.ismodule(_shell.run_shell):
        try:
            _shell_controller = _shell.MelekShellController()
            async def run_shell(command, *args, **kwargs):
                res = _shell_controller.execute_command(command)
                return res.get("stdout", "")
            _shell.run_shell = run_shell
        except Exception as e:
            log.warning(f"⚠ melek_shell başlatılamadı: {e}")

if hasattr(_translate, "MelekTranslateController"):
    if not hasattr(_translate, "translate") or inspect.ismodule(_translate.translate):
        try:
            _translate_controller = _translate.MelekTranslateController()
            _translate_controller.load_model()
            async def translate(text, *args, **kwargs):
                return _translate_controller.translate(text)
            _translate.translate = translate
        except Exception as e:
            log.warning(f"⚠ melek_translate başlatılamadı: {e}")


class TaskDecomposer:
    """
    Kullanıcı komutunu PipelineStep listesine dönüştürür.
    L1 (hızlı kural) → L2 (LLM) hiyerarşisi ile çalışır.
    """

    MODULE_MAP: Dict[str, Tuple[Any, str, bool]] = {}

    def __init__(self, llm_router: LLMRouter):
        self._router = llm_router
        self.MODULE_MAP = {
            "melek_eyes":    (_eyes,     "capture",      True),
            "melek_voice":   (_voice,    "speak",        True),
            "melek_docs":    (_docs,     "read",         True),
            "melek_fetch":   (_fetch,    "fetch",        True),
            "melek_media":   (_media,    "process_media",True),
            "melek_memory":  (_memory,   "build_context",True),
            "melek_routine": (_routine,  "set_reminder", True),
            "melek_shell":   (_shell,    "run_shell",    True),
            "melek_sys":     (_sys_mod,  "get_sys_info", True),
            "melek_translate":(_translate,"translate",   True),
            "melek_notes":   (_notes,    "add_note",     True),
            "trmath":        (_trmath,   "solve",        False),
        }

    async def decompose(self, user_text: str) -> List[PipelineStep]:
        """
        1) L1 ile hızlı modül tespiti
        2) Yeterli adım bulamazsa L2 LLM ile derinleştir
        3) PipelineStep listesi oluştur
        """
        log.info(f"[Decomposer] Komut alındı: '{user_text}'")
        l1_modules = self._router.route_l1(user_text)

        if len(l1_modules) >= 1:
            log.info(f"[Decomposer] L1 yönlendirme yeterli → {l1_modules}")
            raw_steps = [{"module": m, "action": self._default_action(m),
                          "depends_on": i - 1 if i > 0 else None}
                         for i, m in enumerate(l1_modules)]
        else:
            log.info("[Decomposer] L1 yetersiz → L2 LLM devreye giriyor...")
            llm_result = await self._router.route_l2(user_text)
            raw_steps  = llm_result.get("steps", [])

        steps: List[PipelineStep] = []
        for idx, rs in enumerate(raw_steps):
            module_name = rs["module"]
            action_name = rs.get("action") or self._default_action(module_name)
            mod_obj, _, is_async = self.MODULE_MAP.get(
                module_name, (_build_mock(module_name), action_name, True)
            )
            fn = getattr(mod_obj, action_name, None) or getattr(mod_obj, "speak", None)

            step = PipelineStep(
                step_id    = idx,
                name       = f"{module_name}.{action_name}",
                module     = module_name,
                fn         = fn,
                depends_on = rs.get("depends_on"),
                inject_key = "content",
            )
            steps.append(step)
            log.info(f"[Decomposer] STEP {idx}: {step.name}  depends_on={step.depends_on}")

        return steps

    def _default_action(self, module_name: str) -> str:
        return self.MODULE_MAP.get(module_name, (None, "speak", True))[1]
