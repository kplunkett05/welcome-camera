import yaml
from dataclasses import dataclass, field


@dataclass
class PersonConfig:
    name: str
    display_name: str
    weather_location: str = "New+York"
    calendar_url: str = ""


@dataclass
class Settings:
    cooldown_seconds: int = 300
    camera_index: int = 0
    frame_resize_factor: float = 0.25
    motion_threshold: int = 5000
    face_tolerance: float = 0.5
    tts_rate: int = 160
    tts_volume: float = 0.9
    weather_default_location: str = "New+York"


@dataclass
class UnknownConfig:
    greeting: str = "Hello! Welcome."
    speak: bool = True


@dataclass
class AppConfig:
    settings: Settings = field(default_factory=Settings)
    family: dict[str, PersonConfig] = field(default_factory=dict)
    unknown: UnknownConfig = field(default_factory=UnknownConfig)


def load_config(path: str = "family_config.yaml") -> AppConfig:
    with open(path, "r") as f:
        raw = yaml.safe_load(f)

    settings = Settings(**raw.get("settings", {}))

    family = {}
    for name, person_data in raw.get("family", {}).items():
        family[name] = PersonConfig(name=name, **person_data)

    unknown_data = raw.get("unknown", {})
    unknown = UnknownConfig(**unknown_data)

    return AppConfig(settings=settings, family=family, unknown=unknown)


def get_person(config: AppConfig, name: str) -> PersonConfig | None:
    return config.family.get(name)
