import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from routers.admin_usuarios import alternar_status, remover_admin, tornar_admin


class AdminUserAuditTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.admin = SimpleNamespace(
            id=1,
            nome="Admin",
            email="admin@example.com",
        )
        self.request = Mock()
        self.db = AsyncMock()

    async def test_toggle_status_logs_new_status(self):
        usuario = SimpleNamespace(id=2, nome="Pessoa", ativo=True)
        self.db.get.return_value = usuario

        with patch(
            "routers.admin_usuarios.registrar_log",
            new_callable=AsyncMock,
        ) as registrar_log:
            resposta = await alternar_status(
                usuario_id=usuario.id,
                request=self.request,
                db=self.db,
                admin=self.admin,
            )

        self.assertEqual(resposta, {"sucesso": True, "ativo": False})
        registrar_log.assert_awaited_once_with(
            db=self.db,
            usuario=self.admin,
            acao="Inativou o usuário: Pessoa",
            modulo="usuarios",
            detalhes={"usuario_id": usuario.id, "novo_status": False},
            request=self.request,
        )

    async def test_grant_admin_logs_action(self):
        usuario = SimpleNamespace(id=2, nome="Pessoa", is_admin=False)
        self.db.get.return_value = usuario

        with patch(
            "routers.admin_usuarios.registrar_log",
            new_callable=AsyncMock,
        ) as registrar_log:
            resposta = await tornar_admin(
                usuario_id=usuario.id,
                request=self.request,
                db=self.db,
                admin=self.admin,
            )

        self.assertEqual(resposta, {"sucesso": True, "is_admin": True})
        registrar_log.assert_awaited_once_with(
            db=self.db,
            usuario=self.admin,
            acao="Concedeu privilégio de admin para: Pessoa",
            modulo="usuarios",
            detalhes={"usuario_id": usuario.id},
            request=self.request,
        )

    async def test_revoke_admin_logs_action(self):
        usuario = SimpleNamespace(id=2, nome="Pessoa", is_admin=True)
        self.db.get.return_value = usuario

        with patch(
            "routers.admin_usuarios.registrar_log",
            new_callable=AsyncMock,
        ) as registrar_log:
            resposta = await remover_admin(
                usuario_id=usuario.id,
                request=self.request,
                db=self.db,
                admin=self.admin,
            )

        self.assertEqual(resposta, {"sucesso": True, "is_admin": False})
        registrar_log.assert_awaited_once_with(
            db=self.db,
            usuario=self.admin,
            acao="Removeu privilégio de admin de: Pessoa",
            modulo="usuarios",
            detalhes={"usuario_id": usuario.id},
            request=self.request,
        )


if __name__ == "__main__":
    unittest.main()
