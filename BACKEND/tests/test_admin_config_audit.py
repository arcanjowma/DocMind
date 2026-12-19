import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from routers.admin_config import SistemaConfig, atualizar_config


class AdminConfigAuditTests(unittest.IsolatedAsyncioTestCase):
    async def test_update_logs_saved_configuration(self):
        admin = SimpleNamespace(
            id=1,
            nome="Admin",
            email="admin@example.com",
        )
        request = Mock()
        db = AsyncMock()
        novas_config = SistemaConfig(
            nome_sistema="DocMind Test",
            descricao="Configuração de teste",
            max_arquivos_usuario=25,
            tamanho_max_mb=10,
            permitir_cadastro_publico=False,
            modo_manutencao=True,
        )

        with patch(
            "routers.admin_config.registrar_log",
            new_callable=AsyncMock,
        ) as registrar_log:
            resposta = await atualizar_config(
                novas_config=novas_config,
                request=request,
                db=db,
                admin=admin,
            )

        self.assertEqual(
            resposta,
            {"sucesso": True, "config": novas_config.model_dump()},
        )
        registrar_log.assert_awaited_once_with(
            db=db,
            usuario=admin,
            acao="Atualizou as configurações do sistema",
            modulo="configuracoes",
            detalhes=novas_config.model_dump(),
            request=request,
        )


if __name__ == "__main__":
    unittest.main()
