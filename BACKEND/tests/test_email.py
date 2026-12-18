import os
import unittest
from unittest.mock import patch

import httpx

from utils.email import (
    EmailConfigurationError,
    enviar_email_recuperacao,
    validar_configuracao_email,
)


class RecuperacaoEmailTests(unittest.TestCase):
    def test_requires_resend_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(EmailConfigurationError):
                validar_configuracao_email("https://docmind.example")

    def test_sends_reset_email_through_resend_api(self):
        config = {
            "RESEND_API_KEY": "re_test_key",
            "RESEND_FROM_EMAIL": "DocMind <onboarding@resend.dev>",
        }
        with patch.dict(os.environ, config, clear=True):
            with patch("utils.email.httpx.post") as post:
                post.return_value = httpx.Response(
                    200,
                    json={"id": "email-id"},
                    request=httpx.Request("POST", "https://api.resend.com/emails"),
                )

                enviar_email_recuperacao(
                    "user@example.com",
                    "Usuário",
                    "https://docmind.example/redefinir-senha.html?token=abc",
                )

        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://api.resend.com/emails")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer re_test_key")
        self.assertEqual(kwargs["json"]["to"], ["user@example.com"])
        self.assertIn("token=abc", kwargs["json"]["text"])

    def test_logs_network_failure_without_raising_from_background_task(self):
        config = {
            "RESEND_API_KEY": "re_test_key",
            "RESEND_FROM_EMAIL": "DocMind <onboarding@resend.dev>",
        }
        with patch.dict(os.environ, config, clear=True):
            with patch(
                "utils.email.httpx.post",
                side_effect=httpx.ConnectError("network unreachable"),
            ):
                with self.assertLogs("utils.email", level="ERROR"):
                    enviar_email_recuperacao(
                        "user@example.com",
                        "Usuário",
                        "https://docmind.example/redefinir-senha.html?token=abc",
                    )


if __name__ == "__main__":
    unittest.main()
