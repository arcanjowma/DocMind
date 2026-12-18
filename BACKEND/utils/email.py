import logging
import os
from html import escape

import httpx


logger = logging.getLogger(__name__)


class EmailConfigurationError(RuntimeError):
    pass


def _resend_config() -> tuple[str, str]:
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    sender = os.getenv("RESEND_FROM_EMAIL", "").strip()
    missing = [
        name
        for name, value in (
            ("RESEND_API_KEY", api_key),
            ("RESEND_FROM_EMAIL", sender),
        )
        if not value
    ]
    if missing:
        raise EmailConfigurationError(
            f"Missing required email configuration: {', '.join(missing)}"
        )

    return api_key, sender


def validar_configuracao_email(frontend_url: str) -> None:
    _resend_config()
    if not frontend_url.strip():
        raise EmailConfigurationError("Missing required email configuration: FRONTEND_URL")


def enviar_email_recuperacao(email: str, nome_usuario: str, link_reset: str) -> None:
    api_key, sender = _resend_config()
    nome_seguro = escape(nome_usuario)
    link_seguro = escape(link_reset, quote=True)
    texto = (
        f"Olá, {nome_usuario}!\n\n"
        "Recebemos um pedido para redefinir sua senha do DocMind.\n"
        f"Use este link para criar uma nova senha: {link_reset}\n\n"
        "O link expira em 1 hora e só pode ser usado uma vez. "
        "Se você não solicitou a recuperação, ignore este e-mail."
    )
    html = f"""\
        <html>
            <body style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:20px">
                <h2 style="color:#5B21B6">Olá, {nome_seguro}!</h2>
                <p>Recebemos um pedido para redefinir sua senha do DocMind.</p>
                <p style="text-align:center;margin:30px 0">
                    <a href="{link_seguro}" style="background:#5B21B6;color:white;padding:12px 30px;border-radius:8px;text-decoration:none;font-weight:bold">
                        Redefinir senha
                    </a>
                </p>
                <p style="color:#6B7280;font-size:14px">
                    O link expira em 1 hora e só pode ser usado uma vez.
                    Se você não solicitou isso, ignore este e-mail.
                </p>
                <hr style="border:0;border-top:1px solid #E5E7EB;margin:20px 0">
                <p style="color:#9CA3AF;font-size:12px">DocMind — Sua biblioteca inteligente com IA</p>
            </body>
        </html>
        """

    try:
        resposta = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "from": sender,
                "to": [email],
                "subject": "Recuperação de senha — DocMind",
                "text": texto,
                "html": html,
            },
            timeout=20,
        )
        resposta.raise_for_status()
    except httpx.HTTPStatusError as erro:
        logger.error(
            "Resend recusou o e-mail de recuperação (HTTP %s)",
            erro.response.status_code,
        )
    except httpx.RequestError:
        logger.exception("Falha de rede ao enviar e-mail de recuperação pelo Resend")
