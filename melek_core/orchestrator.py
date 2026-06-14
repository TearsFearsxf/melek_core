import asyncio
import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from .models import StepStatus, PipelineStep, HealAttempt
from .event_bus import EventBus
from .router import HealGuide, LLMRouter
from .decomposer import TaskDecomposer, _memory

log = logging.getLogger("MelekCore")

class Pipeline:
    """
    PipelineStep'leri sırayla (veya bağımlılığa göre) çalıştırır.
    Önceki adımın çıktısını sonraki adıma enjekte eder.
    """

    def __init__(self, steps: List[PipelineStep], safe_exec_fn: Callable):
        self.steps       = steps
        self._safe_exec  = safe_exec_fn
        self._results:   Dict[int, Any] = {}

    async def run(self) -> Dict[str, Any]:
        log.info(f"\n{'═'*60}")
        log.info(f"  PIPELINE BAŞLADI  ({len(self.steps)} adım)")
        log.info(f"{'═'*60}")

        for step in self.steps:
            if step.depends_on is not None and step.depends_on in self._results:
                prev_output = self._results[step.depends_on]
                step.kwargs[step.inject_key] = prev_output
                log.info(
                    f"[Pipeline] STEP {step.step_id} ← "
                    f"STEP {step.depends_on} çıktısı enjekte edildi: "
                    f"{str(prev_output)[:80]}"
                )

            result = await self._safe_exec(step)
            self._results[step.step_id] = result

            status_icon = {
                StepStatus.SUCCESS: "✅",
                StepStatus.HEALED:  "🔧",
                StepStatus.FAILED:  "❌",
                StepStatus.SKIPPED: "⏭",
            }.get(step.status, "?")

            log.info(
                f"[Pipeline] STEP {step.step_id} {status_icon} "
                f"{step.name}  süre={step.elapsed}s  "
                f"sonuç={str(result)[:100]}"
            )

        return self._build_summary()

    def _build_summary(self) -> Dict[str, Any]:
        total    = len(self.steps)
        success  = sum(1 for s in self.steps if s.status in (StepStatus.SUCCESS, StepStatus.HEALED))
        healed   = sum(1 for s in self.steps if s.status == StepStatus.HEALED)
        failed   = sum(1 for s in self.steps if s.status == StepStatus.FAILED)
        return {
            "total":   total,
            "success": success,
            "healed":  healed,
            "failed":  failed,
            "steps":   [
                {
                    "id":      s.step_id,
                    "name":    s.name,
                    "status":  s.status.name,
                    "retries": s.retries,
                    "elapsed": s.elapsed,
                    "result":  str(s.result)[:200],
                    "error":   str(s.error)[:200] if s.error else None,
                }
                for s in self.steps
            ],
        }


class MelekCoreOrchestrator:
    """
    Ana Orkestratör Sınıfı.
    EventBus, TaskDecomposer, Pipeline, safe_execute ve Self-Healing bileşenlerini yönetir.
    """

    MAX_RETRIES: int = 3

    def __init__(self, guide_path: str = "melek_rehber.txt"):
        self.bus        = EventBus()
        self.guide      = HealGuide(guide_path)
        self.llm        = LLMRouter(_memory, self.guide)
        self.decomposer = TaskDecomposer(self.llm)
        self._heal_log: List[HealAttempt] = []
        self._session_start = datetime.now()
        log.info("🕊  MelekCoreOrchestrator başlatıldı.")

    async def process(self, user_text: str) -> Dict[str, Any]:
        """
        Kullanıcı komutunu alır → parçalar → pipeline'a sokar → özet döndürür.
        """
        await self.bus.publish("user_input", {"text": user_text})
        log.info(f"\n{'▶'*3}  KULLANICI: {user_text}")

        steps    = await self.decomposer.decompose(user_text)
        pipeline = Pipeline(steps, self.safe_execute)
        summary  = await pipeline.run()

        await self.bus.publish("pipeline_done", summary)
        return summary

    async def safe_execute(self, step: PipelineStep) -> Any:
        """
        Bir PipelineStep'i güvenli şekilde çalıştırır.
        Hata olursa → rehber + LLM ile onarım dener.
        """
        step.status     = StepStatus.RUNNING
        step.started_at = time.time()

        last_exc: Optional[Exception] = None

        for attempt in range(self.MAX_RETRIES + 1):
            try:
                log.debug(
                    f"[SafeExec] STEP {step.step_id} deneme {attempt + 1}/{self.MAX_RETRIES + 1}  "
                    f"fn={step.fn}  args={step.args}  kwargs={step.kwargs}"
                )
                result = await self._call_fn(step.fn, *step.args, **step.kwargs)
                step.result   = result
                step.ended_at = time.time()
                step.status   = StepStatus.HEALED if attempt > 0 else StepStatus.SUCCESS
                await self.bus.publish("step_success", {
                    "step_id": step.step_id, "name": step.name,
                    "attempt": attempt + 1, "result": str(result)[:200]
                })
                return result

            except Exception as exc:
                last_exc   = exc
                step.error = exc
                step.retries += 1
                error_str  = f"{type(exc).__name__}: {exc}"

                log.error(
                    f"\n{'─'*50}\n"
                    f"[SafeExec] ⚠  HATA  STEP {step.step_id} | deneme {attempt + 1}\n"
                    f"  Modül  : {step.module}\n"
                    f"  Fonksiyon: {step.name}\n"
                    f"  Hata   : {error_str}\n"
                    f"{'─'*50}"
                )

                await self.bus.publish("step_error", {
                    "step_id": step.step_id, "name": step.name,
                    "attempt": attempt + 1, "error": error_str
                })

                if attempt < self.MAX_RETRIES:
                    healed = await self._heal(step, exc, attempt + 1)
                    if not healed:
                        log.warning(f"[SafeExec] Onarım başarısız, tekrar deneniyor...")
                else:
                    log.error(f"[SafeExec] ❌ STEP {step.step_id} tüm denemeler tükendi.")

        step.status   = StepStatus.FAILED
        step.ended_at = time.time()
        await self.bus.publish("step_failed", {
            "step_id": step.step_id, "name": step.name,
            "error":   str(last_exc)
        })
        return None

    async def _call_fn(self, fn: Callable, *args, **kwargs) -> Any:
        if fn is None:
            raise RuntimeError("Fonksiyon referansı None — modül yüklenmemiş olabilir.")
        if asyncio.iscoroutinefunction(fn):
            return await fn(*args, **kwargs)
        else:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, lambda: fn(*args, **kwargs))

    async def _heal(self, step: PipelineStep, exc: Exception, attempt: int) -> bool:
        error_type = type(exc).__name__
        error_str  = f"{error_type}: {exc}"
        log.info(f"\n🔧 SELF-HEAL BAŞLIYOR | STEP {step.step_id} | Deneme {attempt}")

        protocol = self.guide.get_protocol(step.module, error_type)
        log.info(f"[HealGuide] Protokol:\n{protocol}")

        log.info("[LLM] Onarım için LLM'e soruyorum...")
        llm_advice = await self.llm.ask_heal(step.module, error_str, protocol)
        log.info(f"[LLM] Öneri:\n{llm_advice}")

        healed = False
        if "bypass" in llm_advice.lower() or "tanımsız" in llm_advice.lower() or \
           "inf" in llm_advice.lower() or "sıfır" in llm_advice.lower():
            healed = await self._apply_bypass(step, exc, llm_advice)

        attempt_rec = HealAttempt(
            step_id    = step.step_id,
            attempt_no = attempt,
            error_str  = error_str,
            llm_advice = llm_advice,
            healed     = healed,
        )
        self._heal_log.append(attempt_rec)

        await self.bus.publish("heal_attempt", {
            "step_id": step.step_id, "attempt": attempt,
            "healed": healed, "advice": llm_advice[:120]
        })

        if healed:
            log.info(f"[Heal] ✅ Onarım başarılı! Fonksiyon bypass ile değiştirildi.")
        else:
            log.warning(f"[Heal] ⚠ Bypass uygulanamadı, tekrar deneniyor...")

        return healed

    async def _apply_bypass(self, step: PipelineStep, exc: Exception, advice: str) -> bool:
        error_type = type(exc).__name__

        if isinstance(exc, ZeroDivisionError):
            log.info("[Bypass] ZeroDivisionError → fonksiyon float('inf') döndürecek şekilde sarıldı.")
            original_fn = step.fn
            async def zero_div_bypass(*args, **kwargs):
                try:
                    return await self._call_fn(original_fn, *args, **kwargs)
                except ZeroDivisionError:
                    log.warning("[Bypass] ZeroDivisionError yakalandı → float('inf') döndürülüyor.")
                    return float("inf")
            step.fn = zero_div_bypass
            return True

        if isinstance(exc, (ImportError, AttributeError, ModuleNotFoundError)):
            log.info(f"[Bypass] {error_type} → Mock nesne ile devam.")
            async def mock_bypass(*args, **kwargs):
                return f"[MOCK BYPASS: {step.name} çalışamadı → sahte sonuç]"
            step.fn = mock_bypass
            return True

        if isinstance(exc, (IOError, OSError, RuntimeError)):
            log.info(f"[Bypass] {error_type} → güvenli boş yanıt döndürülüyor.")
            async def safe_bypass(*args, **kwargs):
                return f"[GÜVENLI BYPASS: {step.name} atlandı]"
            step.fn = safe_bypass
            return True

        log.warning(f"[Bypass] {error_type} için özel bypass yok → genel bypass deneniyor.")
        async def general_bypass(*args, **kwargs):
            return f"[GENEL BYPASS: {step.name} hata verdi ama devam edildi]"
        step.fn = general_bypass
        return True

    def get_heal_report(self) -> List[Dict[str, Any]]:
        return [
            {
                "step_id":    h.step_id,
                "attempt":    h.attempt_no,
                "error":      h.error_str,
                "advice":     h.llm_advice,
                "healed":     h.healed,
                "timestamp":  h.timestamp,
            }
            for h in self._heal_log
        ]

    def get_event_history(self) -> List[Dict]:
        return self.bus.get_history()
