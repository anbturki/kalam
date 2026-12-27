from enum import StrEnum


class DatabaseKind(StrEnum):
    DOCKER = "docker"
    EXTERNAL = "external"


class Protection(StrEnum):
    NONE = "none"
    PASSWORD = "password"
    PROXY = "proxy"


class BindAddress(StrEnum):
    THIS_COMPUTER = "127.0.0.1"
    ALL_NETWORKS = "0.0.0.0"


class LlmModel(StrEnum):
    GPT_OSS_120B = "@cf/openai/gpt-oss-120b"
    GPT_OSS_20B = "@cf/openai/gpt-oss-20b"
    GEMMA_4_26B = "@cf/google/gemma-4-26b-a4b-it"
    QWEN_3_8_27B = "@cf/qwen/qwen3.8-27b"
    LLAMA_4_SCOUT = "@cf/meta/llama-4-scout-17b-16e-instruct"


class Language(StrEnum):
    ARABIC = "ar"
    ENGLISH = "en"
    FRENCH = "fr"
    GERMAN = "de"
    HINDI = "hi"
    INDONESIAN = "id"
    ITALIAN = "it"
    JAPANESE = "ja"
    KOREAN = "ko"
    PERSIAN = "fa"
    PORTUGUESE = "pt"
    RUSSIAN = "ru"
    SPANISH = "es"
    TURKISH = "tr"
    URDU = "ur"


class VideosAtOnce(StrEnum):
    ONE = "1"
    TWO = "2"
    FOUR = "4"
    EIGHT = "8"
