import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from html import escape


logger = logging.getLogger(__name__)


class EmailConfigurationError(RuntimeError):
    pass


def _smtp_config() -> tuple[str, int, str, str]:
    server = os.getenv("SMTP_SERVER", "").strip()
    sender = os.getenv("SMTP_EMAIL", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    missing = [
        name
        for name, value in (
            ("SMTP_SERVER", server),
            ("SMTP_EMAIL", sender),
            ("SMTP_PASSWORD", password),
        )
        if not value
    ]
    if missing:
        raise EmailConfigurationError(
            f"Missing required email configuration: {', '.join(missing)}"
        )

    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as error:
        raise EmailConfigurationError("SMTP_PORT must be an integer") from error
    if not 1 <= port <= 65535:
        raise EmailConfigurationError("SMTP_PORT must be between 1 and 65535")

    return server, port, sender, password


def validar_configuracao_email(frontend_url: str) -> None:
    _smtp_config()
    if not frontend_url.strip():
        raise EmailConfigurationError("Missing required email configuration: FRONTEND_URL")


def enviar_email_recuperacao(email: str, nome_usuario: str, link_reset: str) -> None:
    server, port, sender, password = _smtp_config()
    nome_seguro = escape(nome_usuario)
    link_seguro = escape(link_reset, quote=True)

    mensagem = EmailMessage()
    mensagem["Subject"] = "Recuperação de senha — DocMind"
    mensagem["From"] = formataddr(("DocMind", sender))
    mensagem["To"] = email
    mensagem.set_content(
        f"Olá, {nome_usuario}!\n\n"
        "Recebemos um pedido para redefinir sua senha do DocMind.\n"
        f"Use este link para criar uma nova senha: {link_reset}\n\n"
        "O link expira em 1 hora e só pode ser usado uma vez. "
        "Se você não solicitou a recuperação, ignore este e-mail."
    )
    mensagem.add_alternative(
        f"""\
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
        """,
        subtype="html",
    )

    try:
        with smtplib.SMTP(server, port, timeout=20) as smtp:
            smtp.ehlo()
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
            smtp.login(sender, password)
            smtp.send_message(mensagem)
    except (OSError, smtplib.SMTPException):
        logger.exception("Falha ao enviar o e-mail de recuperação de senha")
        raise
