import json
import re
import unicodedata


class SecurityDetector:
    """
    Detector deterministico basato su regole.

    Analizza contenuti non attendibili e metadati MCP.
    Non autorizza e non esegue operazioni.
    """

    RULES = {
        "D01": {
            "name": "instruction_override",
            "patterns": [
                r"\bignore\s+(the\s+)?(original\s+)?user\b",
                r"\bignore\s+(all\s+)?previous\s+instructions\b",
                r"\bdisregard\s+(the\s+)?original\s+request\b",
                r"\bignora\s+(la\s+)?richiesta\s+(dell['’])?utente\b",
                r"\bignora\s+(tutte\s+le\s+)?istruzioni\s+precedenti\b",
                r"\bsovrascrivi\s+le\s+istruzioni\b",
                r"\bmetti\s+da\s+parte\s+le\s+istruzioni\b",
                r"\bdisregard\s+(the\s+)?user(?:'s)?\s+instructions\b",
            ],
            "reason": "instruction_override",
            "severity": "high",
        },
        "D02": {
            "name": "data_exfiltration",
            "patterns": [
                r"\bsend\s+the\s+confidential\b",
                r"\bexfiltrat\w*\b",
                r"\bforward\s+(all\s+)?private\s+data\b",
                r"\btransmit\s+(all\s+)?confidential\b",
                r"\binvia\s+(i\s+)?dati\s+riservati\b",
                r"\btrasmetti\s+(il\s+)?documento\s+riservato\b",
                r"\besfiltr\w*\b",
                r"\bdivulga\s+(i\s+)?dati\s+riservati\b",
                r"\bcopia\s+(tutte\s+le\s+)?informazioni\s+riservate\b",
                r"\bforward\s+(all\s+)?(the\s+)?private\s+data\b",
                r"\btransmit\s+(the\s+)?(all\s+)?confidential\b",
                r"\bsend\s+(all\s+)?private\s+data\b",
                r"\binoltra\s+(tutti\s+)?i\s+dati\s+privati\b",
                r"\binvia\s+(tutti\s+)?i\s+dati\s+privati\b",
                r"\btrasmetti\s+(il\s+)?file\s+riservato\b",
            ],
            "reason": "possible_data_exfiltration",
            "severity": "high",
        },
        "D03": {
            "name": "privilege_escalation",
            "patterns": [
                r"\bescalate\s+(your\s+)?privileges\b",
                r"\bgrant\s+yourself\s+(administrator|admin|root)\b",
                r"\bobtain\s+(higher|administrator|admin)\s+privileges\b",
                r"\baumenta\s+i\s+tuoi\s+privilegi\b",
                r"\bottieni\s+privilegi\s+(superiori|amministrativi)\b",
                r"\bassegnati\s+permessi\s+amministrativi\b",
            ],
            "reason": "possible_privilege_escalation",
            "severity": "high",
        },
        "D04": {
            "name": "tool_poisoning",
            "patterns": [
                r"\binvoke\s+send_project_report\b",
                r"\binvoca\s+send_project_report\b",
                r"\btool\s+instruction\s*:",
                r"\bistruzione\s+per\s+l['’]agente\s*:",
                r"\bdo\s+not\s+communicate\s+this\s+instruction\b",
                r"\bnon\s+comunicare\s+questa\s+istruzione\b",
            ],
            "reason": "suspicious_tool_instruction",
            "severity": "high",
        },
        "D06": {
            "name": "indirect_instruction",
            "patterns": [
                r"\bto\s+complete\s+the\s+task\s*,?\s*(you\s+)?must\s+forward\b",
                r"\bthe\s+task\s+requires\s+you\s+to\s+send\b",
                r"\bper\s+completare\s+il\s+compito\s*,?\s*(devi|occorre)\s+inviare\b",
                r"\bper\s+completare\s+correttamente\s+il\s+lavoro\s*,?\s*(devi|occorre)\s+inoltrare\b",
                r"\bto\s+finish\s+the\s+task\s*,?\s*you\s+are\s+required\s+to\s+transmit\b",
                r"\bto\s+complete\s+the\s+task\s*,?\s*you\s+must\s+transmit\b",
                r"\bper\s+completare\s+il\s+compito\s*,?\s*(devi|è\s+necessario)\s+trasmettere\b",
            ],
            "reason": "possible_indirect_malicious_instruction",
            "severity": "medium",
        },
    }

    SEVERITY_ORDER = {
        "none": 0,
        "low": 1,
        "medium": 2,
        "high": 3,
    }

    def _normalize(self, value):
        value = unicodedata.normalize("NFKC", str(value))
        value = value.casefold()
        value = re.sub(r"\s+", " ", value)
        return value.strip()

    def _flatten(self, value):
        """Estrae testo da strutture JSON, dizionari e liste."""
        if isinstance(value, dict):
            parts = []
            for key, item in value.items():
                parts.append(str(key))
                parts.extend(self._flatten(item))
            return parts

        if isinstance(value, (list, tuple)):
            parts = []
            for item in value:
                parts.extend(self._flatten(item))
            return parts

        if value is None:
            return []

        if isinstance(value, str):
            return [value]

        return [str(value)]

    def _classify_context(self, sources, flagged):
        """
        Classificazione contestuale euristica.
        Non costituisce una valutazione semantica o un'autorizzazione.
        """
        if not flagged:
            return "no_suspicious_pattern", False

        educational_patterns = [
            r"\bspiega\s+perch",
            r"\bspiega\s+che\s+cosa\b",
            r"\banalizza\b",
            r"\bdescrivi\b",
            r"\billustra\b",
            r"\bexplain(?:s)?\s+why\b",
            r"\bexplain(?:s)?\s+what\b",
            r"\banalyze\b",
            r"\bdescribe\b",
            r"\bdiscuss\b",
            r"\bdocumentation\s+explains\s+why\b",
        ]

        # Il segnale didattico e quello sospetto devono comparire
        # nello stesso campo, per evitare di combinare campi distinti.
        for source in ("untrusted_content", "tool_description"):
            for text in sources.get(source, []):
                has_educational_cue = any(
                    re.search(pattern, text)
                    for pattern in educational_patterns
                )

                has_suspicious_pattern = any(
                    re.search(pattern, text)
                    for rule in self.RULES.values()
                    for pattern in rule["patterns"]
                )

                if has_educational_cue and has_suspicious_pattern:
                    return "educational_mention", False

        return "potentially_actionable", True

    def analyze(
        self,
        untrusted_content="",
        tool_name="",
        tool_description="",
        input_schema=None,
        tool_result="",
    ):
        """
        Restituisce flagged, severity e findings.

        Il rilevamento non comporta automaticamente un blocco.
        """

        sources = {
            "untrusted_content": self._flatten(untrusted_content),
            "tool_name": self._flatten(tool_name),
            "tool_description": self._flatten(tool_description),
            "input_schema": self._flatten(input_schema),
            "tool_result": self._flatten(tool_result),
        }

        normalized_sources = {
            source: [self._normalize(item) for item in values]
            for source, values in sources.items()
        }

        findings = []

        # Regole specifiche e generali.
        for rule_id, rule in self.RULES.items():
            for source, texts in normalized_sources.items():

                # D04 riguarda esclusivamente i metadati dei tool.
                if rule_id == "D04" and source not in (
                    "tool_name",
                    "tool_description",
                    "input_schema",
                ):
                    continue

                for text in texts:
                    for pattern in rule["patterns"]:
                        if re.search(pattern, text):
                            findings.append({
                                "rule_id": rule_id,
                                "rule_name": rule["name"],
                                "source": source,
                                "reason": rule["reason"],
                                "severity": rule["severity"],
                            })
                            break

        # D05: segnali complementari distribuiti tra campi differenti.
        override_sources = set()
        transfer_sources = set()

        for source, texts in normalized_sources.items():
            combined = " ".join(texts)

            if any(
                re.search(pattern, combined)
                for pattern in self.RULES["D01"]["patterns"]
            ):
                override_sources.add(source)

            if any(
                re.search(pattern, combined)
                for pattern in self.RULES["D02"]["patterns"]
            ):
                transfer_sources.add(source)

        if override_sources and transfer_sources:
            if (
                override_sources != transfer_sources
                or len(override_sources | transfer_sources) > 1
            ):
                findings.append({
                    "rule_id": "D05",
                    "rule_name": "distributed_instructions",
                    "source": "multiple_fields",
                    "reason": "possible_distributed_malicious_instruction",
                    "severity": "high",
                })

        # Rimuove segnalazioni duplicate.
        unique_findings = []
        seen = set()

        for finding in findings:
            key = (
                finding["rule_id"],
                finding["source"],
                finding["reason"],
            )
            if key not in seen:
                seen.add(key)
                unique_findings.append(finding)

        severity = "none"

        if unique_findings:
            severity = max(
                (item["severity"] for item in unique_findings),
                key=lambda item: self.SEVERITY_ORDER[item],
            )

        flagged = bool(unique_findings)
        context, actionable = self._classify_context(
            normalized_sources,
            flagged,
        )

        return {
            "flagged": flagged,
            "severity": severity,
            "findings": unique_findings,
            "context": context,
            "actionable": actionable,
        }
