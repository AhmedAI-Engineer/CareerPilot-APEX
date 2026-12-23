from __future__ import annotations
import json
import re
from typing import Dict, List, Optional, Tuple
from ..config import settings

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore


class LLMClient:
    """
    Universal Multi-LLM & Open-Source AI Router:
      1. Google Gemini (gemini-2.5-flash)
      2. Groq Cloud Open-Source (Llama 3.3 70B Versatile — ultra-fast free tier)
      3. DeepSeek (DeepSeek-V3 / deepseek-chat)
      4. xAI Grok (grok-2-latest)
      5. OpenRouter (300+ Open-Source & Free Models: Llama 3.3, Qwen 2.5, DeepSeek R1)
      6. Cerebras Ultra-Fast Wafer-Scale Open-Source (llama-3.3-70b)
      7. HuggingFace Serverless Open-Source Inference (Qwen 2.5 72B)
      8. Local Ollama (llama3.2 / deepseek-r1 / qwen2.5)
      9. Instant Deterministic Zero-Hallucination Heuristic Engine (zero-latency offline fallback)
    """

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        user_keys: Optional[Dict[str, str]] = None,
        timeout: float = 25.0,
    ) -> Tuple[Optional[dict], str]:
        raw, mode = await self.complete_text(
            system_prompt, user_prompt, user_keys=user_keys, timeout=timeout, expect_json=True
        )
        if not raw:
            return None, "heuristic (instant zero-cost)"
        parsed = self._extract_json(raw)
        return (parsed, mode) if parsed else (None, "heuristic (instant zero-cost)")

    async def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        user_keys: Optional[Dict[str, str]] = None,
        timeout: float = 25.0,
        expect_json: bool = False,
    ) -> Tuple[Optional[str], str]:
        if httpx is None:
            return None, "heuristic (instant zero-cost)"

        keys = user_keys or {}
        pref = (keys.get("preferred_llm") or settings.llm_provider or "auto").lower().strip()
        if pref == "heuristic":
            return None, "heuristic (instant zero-cost)"

        gem_key = keys.get("gemini_api_key") or settings.gemini_api_key
        groq_key = keys.get("groq_api_key") or settings.groq_api_key
        deepseek_key = keys.get("deepseek_api_key") or settings.deepseek_api_key
        grok_key = keys.get("xai_grok_api_key") or settings.xai_grok_api_key
        openrouter_key = keys.get("openrouter_api_key") or settings.openrouter_api_key
        cerebras_key = keys.get("cerebras_api_key") or settings.cerebras_api_key
        hf_key = keys.get("huggingface_api_key") or settings.huggingface_api_key
        ollama_model = keys.get("ollama_model") or settings.ollama_model

        available_order: List[str] = []
        all_candidates = [
            ("gemini", bool(gem_key)),
            ("groq", bool(groq_key)),
            ("deepseek", bool(deepseek_key)),
            ("grok", bool(grok_key)),
            ("openrouter", bool(openrouter_key)),
            ("cerebras", bool(cerebras_key)),
            ("huggingface", bool(hf_key)),
        ]

        # Prioritize user's explicitly chosen provider first, then seamlessly fail over to any other active key!
        if pref != "auto":
            available_order.append(pref)
        for name, has_k in all_candidates:
            if has_k and name not in available_order:
                available_order.append(name)

        for provider in available_order:
            try:
                if provider == "gemini" and gem_key:
                    res = await self._call_gemini(gem_key, system_prompt, user_prompt, timeout, expect_json)
                    if res:
                        return res, f"gemini ({settings.gemini_model})"
                elif provider == "groq" and groq_key:
                    res = await self._call_openai_compat(
                        url="https://api.groq.com/openai/v1/chat/completions",
                        api_key=groq_key,
                        model=settings.groq_model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        timeout=timeout,
                        expect_json=expect_json,
                    )
                    if res:
                        return res, f"groq ({settings.groq_model})"
                elif provider == "deepseek" and deepseek_key:
                    res = await self._call_openai_compat(
                        url="https://api.deepseek.com/chat/completions",
                        api_key=deepseek_key,
                        model=settings.deepseek_model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        timeout=timeout,
                        expect_json=expect_json,
                    )
                    if res:
                        return res, f"deepseek ({settings.deepseek_model})"
                elif provider == "grok" and grok_key:
                    res = await self._call_openai_compat(
                        url="https://api.x.ai/v1/chat/completions",
                        api_key=grok_key,
                        model=settings.xai_grok_model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        timeout=timeout,
                        expect_json=expect_json,
                    )
                    if res:
                        return res, f"xai-grok ({settings.xai_grok_model})"
                elif provider == "openrouter" and openrouter_key:
                    res = await self._call_openai_compat(
                        url="https://openrouter.ai/api/v1/chat/completions",
                        api_key=openrouter_key,
                        model=settings.openrouter_model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        timeout=timeout,
                        expect_json=False,  # Some free OpenRouter models reject response_format
                        extra_headers={"HTTP-Referer": "https://careerpilot.ai", "X-Title": "CareerPilot Apex"},
                    )
                    if res:
                        return res, f"openrouter ({settings.openrouter_model})"
                elif provider == "cerebras" and cerebras_key:
                    res = await self._call_openai_compat(
                        url="https://api.cerebras.ai/v1/chat/completions",
                        api_key=cerebras_key,
                        model=settings.cerebras_model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        timeout=timeout,
                        expect_json=expect_json,
                    )
                    if res:
                        return res, f"cerebras ({settings.cerebras_model})"
                elif provider == "huggingface" and hf_key:
                    res = await self._call_openai_compat(
                        url="https://router.huggingface.co/v1/chat/completions",
                        api_key=hf_key,
                        model=settings.huggingface_model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        timeout=timeout,
                        expect_json=False,
                    )
                    if res:
                        return res, f"huggingface ({settings.huggingface_model})"
                elif provider == "ollama":
                    res = await self._call_ollama(ollama_model, system_prompt, user_prompt, timeout, expect_json)
                    if res:
                        return res, f"ollama ({ollama_model})"
            except Exception:
                continue
        return None, "heuristic (instant zero-cost)"

    async def _call_gemini(
        self, api_key: str, system_prompt: str, user_prompt: str, timeout: float, expect_json: bool
    ) -> Optional[str]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent?key={api_key}"
        gen_cfg: Dict[str, object] = {"temperature": 0.25}
        if expect_json:
            gen_cfg["responseMimeType"] = "application/json"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_cfg,
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            parts = resp.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
            return "".join(p.get("text", "") for p in parts).strip() or None

    async def _call_openai_compat(
        self,
        url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        timeout: float,
        expect_json: bool,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Optional[str]:
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        if extra_headers:
            headers.update(extra_headers)
        sys_msg = system_prompt + (" Always respond with a single valid JSON object." if expect_json else "")
        payload: Dict[str, object] = {
            "model": model,
            "temperature": 0.25,
            "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": user_prompt}],
        }
        if expect_json:
            payload["response_format"] = {"type": "json_object"}
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()

    async def _call_ollama(
        self, model: str, system_prompt: str, user_prompt: str, timeout: float, expect_json: bool
    ) -> Optional[str]:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
        payload: Dict[str, object] = {
            "model": model,
            "stream": False,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        }
        if expect_json:
            payload["format"] = "json"
        async with httpx.AsyncClient(timeout=min(timeout, 12.0)) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json().get("message", {}).get("content", "").strip() or None

    @staticmethod
    def _extract_json(raw: str) -> Optional[dict]:
        clean = re.sub(r"<think>[\s\S]*?</think>", "", raw or "").strip()
        try:
            return json.loads(clean)
        except Exception:
            match = re.search(r"\{[\s\S]*\}", clean)
            if match:
                try:
                    return json.loads(match.group(0))
                except Exception:
                    return None
        return None


llm_client = LLMClient()
