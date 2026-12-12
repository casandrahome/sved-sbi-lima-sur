import json
from pathlib import Path
from typing import Any, Dict


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_config_file(relative_json: str, relative_yaml: str | None = None) -> Dict[str, Any]:
    root = get_project_root()
    json_path = root / relative_json
    if json_path.exists():
        with open(json_path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    if relative_yaml:
        yaml_path = root / relative_yaml
        if yaml_path.exists():
            import yaml
            with open(yaml_path, "r", encoding="utf-8") as fh:
                return yaml.safe_load(fh)
    raise FileNotFoundError(f"Archivo de configuración no encontrado: {json_path}")


def load_settings() -> Dict[str, Any]:
    return load_config_file("config/settings.json", "config/settings.yaml")


def load_schema_contract() -> Dict[str, Any]:
    return load_config_file("config/schema_contract.json", "config/schema_contract.yaml")
