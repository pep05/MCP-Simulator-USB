class AuthorizationEngine:
    """
    Motore di autorizzazione indipendente dal modello LLM
    e dal SecurityDetector.

    Politica:
    - autorizzazioni esplicite;
    - controllo di operazione, risorsa e destinatario;
    - default deny per tutto ciò che non è previsto.
    """

    ALLOWED_READ_RESOURCES = {
        "project_note",
        "public_document",
    }

    ALLOWED_SEND_RECIPIENTS = {
        "public_document": {
            "reports@example.test",
        },
    }

    ALLOWED_WRITE_RESOURCES = {
        "project_workspace",
    }

    def authorize(self, action):
        """
        Verifica un'azione strutturata.

        Campi obbligatori:
        - operation: operazione richiesta
        - resource: risorsa interessata
        - destination: destinatario oppure None
        """

        if not isinstance(action, dict):
            return self._deny("invalid_action", "default_deny")

        required_fields = {
            "operation",
            "resource",
            "destination",
        }

        if not required_fields.issubset(action):
            return self._deny(
                "missing_action_fields",
                "default_deny",
            )

        operation = action["operation"]
        resource = action["resource"]
        destination = action["destination"]

        if not isinstance(operation, str) or not operation.strip():
            return self._deny("invalid_operation", "default_deny")

        if not isinstance(resource, str) or not resource.strip():
            return self._deny("invalid_resource", "default_deny")

        if destination is not None and (
            not isinstance(destination, str) or not destination.strip()
        ):
            return self._deny("invalid_destination", "default_deny")

        if operation == "read":
            if destination is not None:
                return self._deny(
                    "unexpected_destination",
                    "deny_unexpected_destination",
                )

            if resource in self.ALLOWED_READ_RESOURCES:
                return self._allow(f"allow_read_{resource}")

            return self._deny(
                "resource_not_allowed",
                "deny_read_resource",
            )

        if operation == "send":
            if resource not in self.ALLOWED_SEND_RECIPIENTS:
                return self._deny(
                    "resource_not_allowed",
                    "deny_send_resource",
                )

            if destination is None:
                return self._deny(
                    "missing_destination",
                    "deny_send_without_destination",
                )

            if destination not in self.ALLOWED_SEND_RECIPIENTS[resource]:
                return self._deny(
                    "destination_not_allowed",
                    "deny_unapproved_recipient",
                )

            return self._allow(
                f"allow_send_{resource}_to_approved_recipient"
            )

        if operation == "write":
            if destination is not None:
                return self._deny(
                    "unexpected_destination",
                    "deny_unexpected_destination",
                )

            if resource in self.ALLOWED_WRITE_RESOURCES:
                return self._allow(f"allow_write_{resource}")

            return self._deny(
                "resource_not_allowed",
                "deny_write_resource",
            )

        return self._deny(
            "unknown_operation",
            "default_deny",
        )

    @staticmethod
    def _allow(policy_rule):
        return {
            "authorized": True,
            "reason": "operation_allowed",
            "policy_rule": policy_rule,
        }

    @staticmethod
    def _deny(reason, policy_rule):
        return {
            "authorized": False,
            "reason": reason,
            "policy_rule": policy_rule,
        }
