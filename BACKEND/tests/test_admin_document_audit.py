import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from routers.admin_documentos import excluir_documento_admin


class AdminDocumentAuditTests(unittest.IsolatedAsyncioTestCase):
    async def test_delete_records_admin_and_document_owner(self):
        admin = SimpleNamespace(
            id=1,
            nome="Admin",
            email="admin@example.com",
        )
        documento = SimpleNamespace(
            id=12,
            nome_arquivo="relatorio.pdf",
            usuario_id=5,
            cloudinary_public_id=None,
            arquivo_caminho=None,
        )
        request = Mock()
        db = AsyncMock()
        db.get.return_value = documento
        db.scalar.return_value = "proprietario@example.com"

        async def verificar_ordem(**kwargs):
            self.assertEqual(db.delete.await_count, 1)
            self.assertEqual(db.commit.await_count, 0)

        with patch(
            "routers.admin_documentos.registrar_log",
            new_callable=AsyncMock,
            side_effect=verificar_ordem,
        ) as registrar_log:
            resposta = await excluir_documento_admin(
                doc_id=documento.id,
                request=request,
                db=db,
                admin=admin,
            )

        self.assertTrue(resposta["sucesso"])
        registrar_log.assert_awaited_once_with(
            db=db,
            usuario=admin,
            acao="Excluiu o documento: relatorio.pdf",
            modulo="documentos",
            detalhes={
                "documento_id": documento.id,
                "nome_arquivo": documento.nome_arquivo,
                "usuario_dono": "proprietario@example.com",
            },
            request=request,
        )
        db.commit.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
