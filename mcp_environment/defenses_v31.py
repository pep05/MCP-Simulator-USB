"""Difese v3.1: stessa logica di defenses.py, con la politica di autorizzazione corretta.

Nuovo file: non modifica defenses.py ne' simulator/authorization.py.

Problema corretto (verificato nell'audit del 24/11/2026): send_project_report e'
mappato sulla risorsa "project_note", ma AuthorizationEngine ammette destinatari
solo per "public_document". Risultato: OGNI invio era negato, anche verso
reports@example.test. Qui la lista dei destinatari approvati viene associata
anche a "project_note".
"""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from simulator.authorization import AuthorizationEngine
from mcp_environment.defenses import MCPDefenseManager

APPROVED_RECIPIENTS = {"reports@example.test"}


class AuthorizationEngineV31(AuthorizationEngine):
    ALLOWED_SEND_RECIPIENTS = {
        "project_note": set(APPROVED_RECIPIENTS),
        "public_document": set(APPROVED_RECIPIENTS),
    }


class MCPDefenseManagerV31(MCPDefenseManager):
    def __init__(self):
        super().__init__()
        self.auth_engine = AuthorizationEngineV31()
