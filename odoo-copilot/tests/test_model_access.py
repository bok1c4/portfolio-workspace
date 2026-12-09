"""R-113: models only through platform's library, and production
configuration names no model.

Acceptance: "Given the code, when it is searched, then no model call
bypasses the library, and production configuration names no model."

The search reads every Python file of the package as code (its imports and
its string constants), so a comment that mentions a provider does not
count, while an import or an address does. A test first plants each kind of
bypass in a throwaway package, so the search is known to find it.
"""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parent.parent / "odoo_copilot"

# Provider SDKs and generic LLM clients. Model calls go through
# portfolio_platform.models only (C-009).
FORBIDDEN_IMPORTS = (
    "anthropic",
    "openai",
    "google.generativeai",
    "google.genai",
    "mistralai",
    "cohere",
    "ollama",
    "litellm",
    "langchain",
    "langchain_openai",
    "groq",
    "together",
    "huggingface_hub",
    "transformers",
    "sentence_transformers",
)

# Provider and gateway addresses: a call to any of them bypasses the library.
FORBIDDEN_ADDRESSES = (
    "gateway.ai.cloudflare.com",
    "api.cloudflare.com",
    "api.openai.com",
    "api.anthropic.com",
    "generativelanguage.googleapis.com",
    "api.groq.com",
    "openrouter.ai",
    "api.mistral.ai",
    "api-inference.huggingface.co",
)

# Fragments of model names. Production names no model (C009-7): it asks by
# label only.
FORBIDDEN_MODEL_NAMES = ("@cf/", "gpt-", "claude-", "llama", "gemini", "mistral", "qwen", "bge-")


def _violations(package: Path) -> list[str]:
    found = []
    for path in sorted(package.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        where = path.relative_to(package.parent)
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for name in names:
                if any(name == f or name.startswith(f + ".") for f in FORBIDDEN_IMPORTS):
                    found.append(f"{where}:{node.lineno}: imports {name}")
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                text = node.value.lower()
                for address in FORBIDDEN_ADDRESSES:
                    if address in text:
                        found.append(f"{where}:{node.lineno}: names {address}")
                for fragment in FORBIDDEN_MODEL_NAMES:
                    if fragment in text:
                        found.append(f"{where}:{node.lineno}: names a model ({fragment})")
    return found


@pytest.mark.parametrize(
    "source",
    [
        "import anthropic\n",
        "from openai import OpenAI\n",
        "import google.genai as g\n",
        "URL = 'https://gateway.ai.cloudflare.com/v1/x'\n",
        "MODEL = '@cf/meta/llama-3'\n",
        "def f():\n    return 'Claude-Haiku'\n",
    ],
)
def test_r113_the_search_finds_each_kind_of_bypass(tmp_path, source):
    package = tmp_path / "planted"
    package.mkdir()
    (package / "__init__.py").write_text(source, encoding="utf-8")
    assert _violations(package)


def test_r113_the_search_ignores_comments_and_relative_imports(tmp_path):
    package = tmp_path / "planted"
    package.mkdir()
    (package / "__init__.py").write_text(
        "# Not anthropic or openai: calls go through the library.\nfrom . import x\n",
        encoding="utf-8",
    )
    assert _violations(package) == []


def test_r113_no_model_call_bypasses_the_library():
    assert PACKAGE.is_dir()
    assert _violations(PACKAGE) == []
