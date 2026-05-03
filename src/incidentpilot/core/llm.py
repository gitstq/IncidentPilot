"""LLM backend abstraction and implementations."""

import json
import os
import urllib.request
import urllib.error
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod

from .models import IncidentAlert, TimelineEvent, RootCause


class LLMBackend(ABC):
    """Abstract base class for LLM backends."""

    @abstractmethod
    def analyze_incident(
        self,
        alert: IncidentAlert,
        context: Dict[str, Any],
        timeline: List[TimelineEvent],
    ) -> RootCause:
        """Analyze an incident and return root cause."""
        pass

    @abstractmethod
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Send a chat completion request."""
        pass


class OpenAIBackend(LLMBackend):
    """OpenAI API backend (also compatible with DeepSeek, Qwen, and other OpenAI-compatible APIs)."""

    def __init__(self, config):
        self.api_key = config.get("llm.openai.api_key", "") or os.environ.get("OPENAI_API_KEY", "")
        self.model = config.get("llm.openai.model", "gpt-4o-mini")
        self.base_url = config.get("llm.openai.base_url", "https://api.openai.com/v1").rstrip("/")
        self.max_tokens = config.get("llm.openai.max_tokens", 4096)
        self.temperature = config.get("llm.openai.temperature", 0.3)

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": kwargs.get("model", self.model),
            "messages": messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
        }
        return self._make_request(url, payload)

    def analyze_incident(self, alert: IncidentAlert, context: Dict, timeline: List[TimelineEvent]) -> RootCause:
        system_prompt = """You are an expert SRE (Site Reliability Engineer) incident investigator.
Analyze the provided incident data and determine the root cause.
Respond in JSON format with these fields:
- summary: Brief root cause summary (1-2 sentences)
- confidence: Confidence score 0.0-1.0
- category: One of: infrastructure, application, performance, security, data, network, deployment, dependency, configuration
- details: Detailed explanation of the root cause (3-5 sentences)
- contributing_factors: List of contributing factors
- evidence: List of evidence supporting the analysis"""

        user_prompt = f"""## Incident Alert
- Title: {alert.title}
- Severity: {alert.severity}
- Category: {alert.category}
- Description: {alert.description}
- Labels: {json.dumps(alert.labels, ensure_ascii=False)}

## Context Data
{json.dumps(context, indent=2, ensure_ascii=False, default=str)[:3000]}

## Timeline
{json.dumps([e.to_dict() for e in timeline], indent=2, ensure_ascii=False, default=str)[:2000]}

Analyze this incident and provide the root cause in JSON format."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            response = self.chat(messages)
            return self._parse_response(response)
        except Exception as e:
            raise RuntimeError(f"OpenAI analysis failed: {e}")

    def _make_request(self, url: str, payload: Dict) -> str:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {e.code}: {error_body}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"Connection error: {e.reason}")

    def _parse_response(self, response: str) -> RootCause:
        """Parse LLM response into RootCause."""
        # Try to extract JSON from the response
        text = response.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON in the response
            import re
            json_match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                return RootCause(
                    summary=text[:200],
                    confidence=0.3,
                    category="unknown",
                    details=text,
                )

        return RootCause(
            summary=data.get("summary", ""),
            confidence=float(data.get("confidence", 0.5)),
            category=data.get("category", "unknown"),
            details=data.get("details", ""),
            contributing_factors=data.get("contributing_factors", []),
            evidence=data.get("evidence", []),
        )


class AnthropicBackend(LLMBackend):
    """Anthropic Claude API backend."""

    def __init__(self, config):
        self.api_key = config.get("llm.anthropic.api_key", "") or os.environ.get("ANTHROPIC_API_KEY", "")
        self.model = config.get("llm.anthropic.model", "claude-sonnet-4-20250514")
        self.max_tokens = config.get("llm.anthropic.max_tokens", 4096)
        self.temperature = config.get("llm.anthropic.temperature", 0.3)

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        url = "https://api.anthropic.com/v1/messages"
        system_msg = ""
        chat_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                chat_msgs.append(m)

        payload = {
            "model": kwargs.get("model", self.model),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "messages": chat_msgs,
        }
        if system_msg:
            payload["system"] = system_msg

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result["content"][0]["text"]
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {e.code}: {error_body}")

    def analyze_incident(self, alert: IncidentAlert, context: Dict, timeline: List[TimelineEvent]) -> RootCause:
        system_prompt = """You are an expert SRE incident investigator. Analyze incidents and determine root causes.
Respond in JSON format: {"summary": "...", "confidence": 0.0-1.0, "category": "...", "details": "...", "contributing_factors": [...], "evidence": [...]}"""

        user_prompt = f"""Incident Alert:
- Title: {alert.title}
- Severity: {alert.severity}
- Category: {alert.category}
- Description: {alert.description}

Context: {json.dumps(context, ensure_ascii=False, default=str)[:3000]}
Timeline: {json.dumps([e.to_dict() for e in timeline], ensure_ascii=False, default=str)[:2000]}

Provide root cause analysis in JSON."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            response = self.chat(messages)
            # Reuse OpenAI's parser since response format is the same
            return OpenAIBackend._parse_response(self, response)
        except Exception as e:
            raise RuntimeError(f"Anthropic analysis failed: {e}")


class OllamaBackend(LLMBackend):
    """Ollama local LLM backend."""

    def __init__(self, config):
        self.base_url = config.get("llm.ollama.base_url", "http://localhost:11434").rstrip("/")
        self.model = config.get("llm.ollama.model", "llama3")
        self.max_tokens = config.get("llm.ollama.max_tokens", 4096)

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": kwargs.get("model", self.model),
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": kwargs.get("max_tokens", self.max_tokens),
                "temperature": kwargs.get("temperature", 0.3),
            },
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result.get("message", {}).get("content", "")
        except urllib.error.URLError as e:
            raise RuntimeError(f"Cannot connect to Ollama at {self.base_url}: {e.reason}")

    def analyze_incident(self, alert: IncidentAlert, context: Dict, timeline: List[TimelineEvent]) -> RootCause:
        system_prompt = "You are an expert SRE. Analyze incidents and return JSON: {summary, confidence, category, details, contributing_factors, evidence}"
        user_prompt = f"Incident: {alert.title} (severity: {alert.severity}, category: {alert.category}). Context: {json.dumps(context, default=str)[:2000]}. Analyze root cause as JSON."

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            response = self.chat(messages)
            return OpenAIBackend._parse_response(self, response)
        except Exception as e:
            raise RuntimeError(f"Ollama analysis failed: {e}")


def create_llm_backend(backend_name: str, config) -> LLMBackend:
    """Factory function to create an LLM backend by name."""
    backends = {
        "openai": OpenAIBackend,
        "anthropic": AnthropicBackend,
        "ollama": OllamaBackend,
        "deepseek": OpenAIBackend,  # DeepSeek uses OpenAI-compatible API
        "qwen": OpenAIBackend,  # Qwen uses OpenAI-compatible API
    }

    cls = backends.get(backend_name)
    if not cls:
        raise ValueError(f"Unknown LLM backend: {backend_name}. Available: {', '.join(backends.keys())}")

    instance = cls(config)

    # Configure DeepSeek/Qwen specific settings
    if backend_name == "deepseek":
        instance.api_key = config.get("llm.deepseek.api_key", "") or os.environ.get("DEEPSEEK_API_KEY", "")
        instance.model = config.get("llm.deepseek.model", "deepseek-chat")
        instance.base_url = config.get("llm.deepseek.base_url", "https://api.deepseek.com/v1").rstrip("/")
    elif backend_name == "qwen":
        instance.api_key = config.get("llm.qwen.api_key", "") or os.environ.get("QWEN_API_KEY", "")
        instance.model = config.get("llm.qwen.model", "qwen-turbo")
        instance.base_url = config.get("llm.qwen.base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1").rstrip("/")

    return instance
