from kalam.adapters.postgres.lexicon import PostgresLexicon
from kalam.adapters.workers_ai_llm import WorkersAiLlm
from kalam.application.workflow_engine import WorkflowEngine
from kalam.config import database_url, llm_model


def make_engine() -> WorkflowEngine:
    return WorkflowEngine(WorkersAiLlm(), PostgresLexicon(database_url()), llm_model())
