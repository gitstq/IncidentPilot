"""Configuration management for IncidentPilot."""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any


DEFAULT_CONFIG = {
    "llm": {
        "default_backend": "openai",
        "openai": {
            "api_key": "",
            "model": "gpt-4o-mini",
            "base_url": "https://api.openai.com/v1",
            "max_tokens": 4096,
            "temperature": 0.3,
        },
        "anthropic": {
            "api_key": "",
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 4096,
            "temperature": 0.3,
        },
        "ollama": {
            "base_url": "http://localhost:11434",
            "model": "llama3",
            "max_tokens": 4096,
            "temperature": 0.3,
        },
        "deepseek": {
            "api_key": "",
            "model": "deepseek-chat",
            "base_url": "https://api.deepseek.com/v1",
            "max_tokens": 4096,
            "temperature": 0.3,
        },
        "qwen": {
            "api_key": "",
            "model": "qwen-turbo",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "max_tokens": 4096,
            "temperature": 0.3,
        },
    },
    "collectors": {
        "prometheus": {
            "url": "http://localhost:9090",
            "timeout": 30,
            "queries": {
                "cpu": '100 - (avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)',
                "memory": '(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100',
                "disk": '(1 - (node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes{fstype!~"tmpfs|overlay"})) * 100',
                "error_rate": 'sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m])) * 100',
            },
        },
        "logs": {
            "sources": ["stdout", "journalctl"],
            "max_lines": 100,
            "timeout": 30,
        },
        "changes": {
            "sources": ["git", "deployments"],
            "lookback_hours": 24,
        },
    },
    "notifications": {
        "enabled": True,
        "channels": {
            "slack": {
                "webhook_url": "",
                "channel": "#incidents",
                "mention": ["@oncall"],
            },
            "feishu": {
                "webhook_url": "",
                "mention": [],
            },
            "dingtalk": {
                "webhook_url": "",
                "secret": "",
                "mention": [],
            },
            "webhook": {
                "url": "",
                "headers": {},
            },
            "email": {
                "smtp_host": "",
                "smtp_port": 587,
                "username": "",
                "password": "",
                "recipients": [],
            },
        },
    },
    "history": {
        "enabled": True,
        "max_records": 1000,
        "storage_path": "~/.incidentpilot/history.json",
    },
    "reports": {
        "output_dir": "./incident-reports",
        "default_format": "markdown",
        "include_raw_data": False,
    },
}


class ConfigManager:
    """Manages IncidentPilot configuration."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_dir = Path.home() / ".incidentpilot"
        self.config_file = Path(config_path) if config_path else self.config_dir / "config.yaml"
        self._config: Dict[str, Any] = {}

    def load(self) -> Dict[str, Any]:
        """Load configuration from file."""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    content = f.read()
                # Support both JSON and simple key=value format
                if content.strip().startswith("{"):
                    self._config = json.loads(content)
                else:
                    self._config = self._parse_simple_config(content)
            except Exception:
                self._config = dict(DEFAULT_CONFIG)
        else:
            self._config = dict(DEFAULT_CONFIG)

        # Merge with defaults for missing keys
        self._merge_defaults()
        return self._config

    def _parse_simple_config(self, content: str) -> Dict[str, Any]:
        """Parse a simple key=value config format."""
        config = {}
        for line in content.strip().split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                # Try to parse value as JSON
                try:
                    value = json.loads(value)
                except (json.JSONDecodeError, ValueError):
                    pass
                config[key] = value
        return config

    def _merge_defaults(self):
        """Merge loaded config with defaults for missing keys."""
        def deep_merge(base: Dict, override: Dict) -> Dict:
            result = dict(base)
            for key, value in override.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = deep_merge(result[key], value)
                else:
                    result[key] = value
            return result

        self._config = deep_merge(DEFAULT_CONFIG, self._config)

    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value by dot-notation key."""
        self.load()
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        return value

    def set(self, key: str, value: Any):
        """Set a config value by dot-notation key."""
        self.load()
        keys = key.split(".")
        config = self._config
        for k in keys[:-1]:
            if k not in config or not isinstance(config[k], dict):
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self._save()

    def _save(self):
        """Save configuration to file."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)

    def init_default(self):
        """Initialize with default configuration."""
        self._config = dict(DEFAULT_CONFIG)
        self._save()

    def validate(self) -> List[str]:
        """Validate the current configuration. Returns list of errors."""
        errors = []
        self.load()

        # Check LLM config
        backend = self.get("llm.default_backend")
        if backend:
            api_key = self.get(f"llm.{backend}.api_key")
            if backend not in ("ollama",) and not api_key:
                errors.append(f"LLM backend '{backend}' requires an API key. Set it with: incidentpilot config set llm.{backend}.api_key YOUR_KEY")

        # Check notification config
        if self.get("notifications.enabled"):
            channels = self.get("notifications.channels", {})
            has_channel = any(
                v.get("webhook_url") or v.get("url") or v.get("recipients")
                for v in channels.values()
                if isinstance(v, dict)
            )
            if not has_channel:
                errors.append("Notifications enabled but no channel configured. Disable with: incidentpilot config set notifications.enabled false")

        return errors
