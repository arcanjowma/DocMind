import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi import HTTPException

from routers.usuarios import LoginEntrada, login


class LoginAuditTests(unittest.IsolatedAsyncioTestCase):
    async def test_successful_login_records_audit_entry(self):
        usuario = SimpleNamespace(email="user@example.com", senha_hash="hash")
        resultado = Mock()
        resultado.scalar_one_or_none.return_value = usuario
        db = AsyncMock()
        db.execute.return_value = resultado
        request = Mock()

        with (
            patch("routers.usuarios.verificar_senha", return_value=True),
            patch("routers.usuarios.criar_token_acesso", return_value="token"),
            patch(
                "routers.usuarios.registrar_log",
                new_callable=AsyncMock,
            ) as registrar_log,
        ):
            resposta = await login(
                LoginEntrada(username=usuario.email, password="senha"),
                request=request,
                db=db,
            )

        self.assertEqual(resposta["access_token"], "token")
        registrar_log.assert_awaited_once_with(
            db=db,
            usuario=usuario,
            acao="Fez login no sistema",
            modulo="autenticacao",
            request=request,
        )

    async def test_invalid_credentials_do_not_record_audit_entry(self):
        usuario = SimpleNamespace(email="user@example.com", senha_hash="hash")
        resultado = Mock()
        resultado.scalar_one_or_none.return_value = usuario
        db = AsyncMock()
        db.execute.return_value = resultado

        with (
            patch("routers.usuarios.verificar_senha", return_value=False),
            patch(
                "routers.usuarios.registrar_log",
                new_callable=AsyncMock,
            ) as registrar_log,
        ):
            with self.assertRaises(HTTPException) as erro:
                await login(
                    LoginEntrada(username=usuario.email, password="senha-errada"),
                    request=Mock(),
                    db=db,
                )

        self.assertEqual(erro.exception.status_code, 401)
        registrar_log.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
