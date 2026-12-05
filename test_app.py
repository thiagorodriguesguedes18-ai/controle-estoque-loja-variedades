import os
import tempfile
import unittest
from unittest.mock import patch

import app


class TestControleEstoque(unittest.TestCase):
    def setUp(self):
        arquivo = tempfile.NamedTemporaryFile(delete=False)
        self.banco_temporario = arquivo.name
        arquivo.close()

        self.patch_db = patch.object(app, "DB", self.banco_temporario)
        self.patch_db.start()

        app.inicializar_banco()
        self.client = app.app.test_client()

    def tearDown(self):
        self.patch_db.stop()

        # Fecha conexões remanescentes antes de apagar o banco no Windows.
        with app.conectar() as db:
            pass

        try:
            os.remove(self.banco_temporario)
        except PermissionError:
            pass

    def cadastrar_produto(self, nome="Arroz"):
        return self.client.post("/produtos", data={"nome": nome})

    def obter_quantidade(self, produto_id=1):
        with app.conectar() as db:
            produto = db.execute(
                "SELECT quantidade FROM produtos WHERE id = ?",
                (produto_id,),
            ).fetchone()
            return produto["quantidade"]

    def test_pagina_inicial_abre(self):
        resposta = self.client.get("/")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn(b"Controle de Estoque", resposta.data)

    def test_cadastro_de_produto_redireciona_e_cadastra(self):
        resposta = self.cadastrar_produto()
        self.assertEqual(resposta.status_code, 302)
        self.assertIn(b"Arroz", self.client.get("/").data)

    def test_cadastro_sem_nome_retorna_erro(self):
        resposta = self.client.post("/produtos", data={"nome": "   "})
        self.assertEqual(resposta.status_code, 400)

    def test_entrada_aumenta_estoque(self):
        self.cadastrar_produto()
        resposta = self.client.post(
            "/movimentar",
            data={"id": "1", "quantidade": "5", "tipo": "entrada"},
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(self.obter_quantidade(), 5)

    def test_saida_diminui_estoque(self):
        self.cadastrar_produto()
        self.client.post(
            "/movimentar",
            data={"id": "1", "quantidade": "5", "tipo": "entrada"},
        )
        resposta = self.client.post(
            "/movimentar",
            data={"id": "1", "quantidade": "2", "tipo": "saida"},
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(self.obter_quantidade(), 3)

    def test_saida_maior_que_estoque_retorna_erro(self):
        self.cadastrar_produto()
        resposta = self.client.post(
            "/movimentar",
            data={"id": "1", "quantidade": "1", "tipo": "saida"},
        )
        self.assertEqual(resposta.status_code, 400)

    def test_dados_invalidos_retorna_erro(self):
        resposta = self.client.post(
            "/movimentar",
            data={"id": "abc", "quantidade": "1", "tipo": "entrada"},
        )
        self.assertEqual(resposta.status_code, 400)

    def test_quantidade_zero_retorna_erro(self):
        self.cadastrar_produto()
        resposta = self.client.post(
            "/movimentar",
            data={"id": "1", "quantidade": "0", "tipo": "entrada"},
        )
        self.assertEqual(resposta.status_code, 400)

    def test_tipo_de_movimentacao_invalido_retorna_erro(self):
        self.cadastrar_produto()
        resposta = self.client.post(
            "/movimentar",
            data={"id": "1", "quantidade": "1", "tipo": "ajuste"},
        )
        self.assertEqual(resposta.status_code, 400)

    def test_produto_inexistente_retorna_erro(self):
        resposta = self.client.post(
            "/movimentar",
            data={"id": "999", "quantidade": "1", "tipo": "entrada"},
        )
        self.assertEqual(resposta.status_code, 404)


if __name__ == "__main__":
    unittest.main()