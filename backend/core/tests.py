from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from decimal import Decimal
from datetime import date

from .models import (
    Perfil,
    Condominio,
    Unidade,
    Pessoa,
    VinculoPessoaUnidade,
    UsuarioCondominio,
    ConfiguracaoSMTP,
)

Usuario = get_user_model()


class CondominioAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Cria Perfis
        self.perfil_sindico = Perfil.objects.create(
            codigo=Perfil.CodigoPerfil.SINDICO,
            nome="Síndico",
            descricao="Acesso total"
        )
        self.perfil_condomino = Perfil.objects.create(
            codigo=Perfil.CodigoPerfil.CONDOMINO,
            nome="Condômino",
            descricao="Acesso condômino"
        )

        # Cria Condomínio
        self.condominio = Condominio.objects.create(
            nome="Condomínio Teste",
            cnpj="11.222.333/0001-44",
            endereco="Rua dos Testes",
            numero="100",
            cidade="São Paulo",
            uf="SP",
            cep="01001-000",
        )

        # Cria Unidade
        self.unidade = Unidade.objects.create(
            condominio=self.condominio,
            bloco_torre="A",
            identificador="101",
            fracao_ideal=Decimal("0.050000"),
            area_privativa=Decimal("70.00"),
        )

        # Cria Usuário Síndico
        self.user_sindico = Usuario.objects.create_superuser(
            username="sindico_test",
            email="sindico@teste.com",
            password="password123"
        )
        UsuarioCondominio.objects.create(
            usuario=self.user_sindico,
            condominio=self.condominio,
            perfil=self.perfil_sindico,
        )

    def test_jwt_login(self):
        response = self.client.post("/api/token/", {
            "username": "sindico_test",
            "password": "password123"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["perfil_principal"], "SINDICO")

    def test_current_user_endpoint(self):
        self.client.force_authenticate(user=self.user_sindico)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "sindico_test")
        self.assertEqual(response.data["perfil_principal"], "SINDICO")

    def test_crud_condominio(self):
        self.client.force_authenticate(user=self.user_sindico)
        response = self.client.get("/api/condominios/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_condominio_isolation(self):
        # Cria um segundo condomínio e uma unidade nele
        condo2 = Condominio.objects.create(
            nome="Condomínio Isolado 2",
            cnpj="99.888.777/0001-66",
            endereco="Rua Isolada",
            cidade="Campinas",
            uf="SP"
        )
        u2 = Unidade.objects.create(
            condominio=condo2,
            identificador="Apto 999",
            fracao_ideal=Decimal("0.010000")
        )

        # Cria um usuário não-superuser vinculado apenas ao Condomínio 1
        user_c1 = Usuario.objects.create_user(
            username="sindico_c1",
            email="c1@teste.com",
            password="password123"
        )
        UsuarioCondominio.objects.create(
            usuario=user_c1,
            condominio=self.condominio,
            perfil=self.perfil_sindico
        )

        self.client.force_authenticate(user=user_c1)
        
        # O usuário c1 só deve ver o Condomínio 1
        resp_condos = self.client.get("/api/condominios/")
        self.assertEqual(len(resp_condos.data["results"]), 1)
        self.assertEqual(resp_condos.data["results"][0]["id"], self.condominio.id)

        # O usuário c1 só deve ver as unidades do Condomínio 1 (não vê Apto 999 do condo2)
        resp_unidades = self.client.get("/api/unidades/")
        self.assertEqual(len(resp_unidades.data["results"]), 1)
        self.assertEqual(resp_unidades.data["results"][0]["identificador"], "101")

    def test_crud_pessoa_and_vinculo(self):
        self.client.force_authenticate(user=self.user_sindico)
        
        # Cria pessoa com unidade_id obrigatório
        resp_pessoa = self.client.post("/api/pessoas/", {
            "nome": "João Morador",
            "cpf": "999.888.777-66",
            "telefone": "(11) 99999-8888",
            "email": "joao@teste.com",
            "unidade_id": self.unidade.id,
            "tipo_vinculo": "MORADOR",
            "responsavel": True,
        })
        self.assertEqual(resp_pessoa.status_code, status.HTTP_201_CREATED)
        pessoa_id = resp_pessoa.data["id"]

        # Tentativa de criar outro responsável ativo para a mesma unidade deve falhar
        resp_pessoa2 = self.client.post("/api/pessoas/", {
            "nome": "Maria Moradora",
            "cpf": "888.777.666-55",
            "telefone": "(11) 99999-7777",
            "email": "maria@teste.com",
            "unidade_id": self.unidade.id,
            "tipo_vinculo": "MORADOR",
            "responsavel": True,
        })
        self.assertEqual(resp_pessoa2.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_condomino_and_email(self):
        from django.core import mail

        # 1. Cria uma pessoa pré-cadastrada pelo síndico
        pessoa = Pessoa.objects.create(
            nome="Carlos Condômino",
            cpf="123.456.789-00",
            email="carlos@email.com"
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=pessoa,
            unidade=self.unidade,
            tipo=VinculoPessoaUnidade.TipoVinculo.MORADOR,
            data_inicio=date.today()
        )

        # 2. Cadastro sem CPF pré-existente falha
        resp_fail = self.client.post("/api/auth/register-condomino/", {
            "cpf": "000.000.000-99",
            "username": "carlos",
            "email": "carlos@email.com",
            "password": "senha123password"
        })
        self.assertEqual(resp_fail.status_code, status.HTTP_404_NOT_FOUND)

        # 3. Cadastro com CPF existente tem sucesso e envia e-mail
        resp_success = self.client.post("/api/auth/register-condomino/", {
            "cpf": "123.456.789-00",
            "username": "carlos_login",
            "email": "carlos@email.com",
            "password": "senha123password"
        })
        self.assertEqual(resp_success.status_code, status.HTTP_201_CREATED)
        self.assertIn("carlos_login", resp_success.data["username"])

        # Verifica se o e-mail foi disparado para a outbox
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Confirmação de Cadastro", mail.outbox[0].subject)
        self.assertIn("carlos@email.com", mail.outbox[0].to)

        # 4. Novo cadastro com o mesmo CPF agora deve ser bloqueado
        resp_dup = self.client.post("/api/auth/register-condomino/", {
            "cpf": "123.456.789-00",
            "username": "carlos_outro",
            "email": "carlos@email.com",
            "password": "senha123password"
        })
        self.assertEqual(resp_dup.status_code, status.HTTP_400_BAD_REQUEST)

    def test_bloqueio_alteracao_pessoa_vinculada_e_alteracao_perfil(self):
        # Cria Pessoa A e Pessoa B
        p_a = Pessoa.objects.create(nome="Pessoa Original", cpf="111.222.333-44")
        p_b = Pessoa.objects.create(nome="Pessoa Tentativa Alteracao", cpf="555.666.777-88")

        # Cria perfil SUBSINDICO
        perfil_sub, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SUBSINDICO,
            defaults={"nome": "Subsíndico", "descricao": "Sub"}
        )

        # Cria Usuário vinculado à Pessoa A
        user = Usuario.objects.create_user(
            username="user_edicao_teste",
            email="user_edicao@teste.com",
            password="password123",
            pessoa=p_a
        )
        UsuarioCondominio.objects.create(
            usuario=user,
            condominio=self.condominio,
            perfil=self.perfil_condomino,
            ativo=True
        )

        self.client.force_authenticate(user=self.user_sindico)

        # Edição tentando trocar a pessoa para p_b e o perfil para SUBSINDICO
        resp = self.client.put(f"/api/usuarios/{user.id}/", {
            "username": "user_edicao_teste",
            "email": "user_edicao@teste.com",
            "pessoa": p_b.id,
            "condominio_id": self.condominio.id,
            "perfil": "SUBSINDICO",
            "is_active": True
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        user.refresh_from_db()
        # 1. A pessoa vinculada DEVE continuar sendo p_a (bloqueada na edição)
        self.assertEqual(user.pessoa, p_a)

        # 2. O perfil DEVE ter sido atualizado para SUBSINDICO
        vinculo = UsuarioCondominio.objects.get(usuario=user, condominio=self.condominio)
        self.assertEqual(vinculo.perfil.codigo, "SUBSINDICO")

    def test_sub_sindico_nao_pode_editar_contas(self):
        # Cria usuário com perfil de Subsíndico (não superuser)
        perfil_sub, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SUBSINDICO,
            defaults={"nome": "Subsíndico", "descricao": "Sub"}
        )
        user_sub = Usuario.objects.create_user(
            username="sub_sindico_operacional",
            email="sub@teste.com",
            password="password123"
        )
        UsuarioCondominio.objects.create(
            usuario=user_sub,
            condominio=self.condominio,
            perfil=perfil_sub,
            ativo=True
        )

        self.client.force_authenticate(user=user_sub)

        # 1. Subsíndico não pode criar nem editar contas de usuário (403)
        resp_user = self.client.post("/api/usuarios/", {
            "username": "novo_user_por_sub",
            "email": "novo@teste.com",
            "password": "senha123password"
        })
        self.assertEqual(resp_user.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Subsíndico não pode criar nem editar contas bancárias (403)
        resp_conta = self.client.post("/api/financeiro/contas-bancarias/", {
            "condominio": self.condominio.id,
            "banco_nome": "Banco Teste",
            "tipo_conta": "CORRENTE",
            "conta": "12345"
        })
        self.assertEqual(resp_conta.status_code, status.HTTP_403_FORBIDDEN)

    def test_configuracao_smtp_sindico_subsindico_e_envio(self):
        from django.core import mail

        perfil_sub, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SUBSINDICO,
            defaults={"nome": "Subsíndico", "descricao": "Sub"}
        )
        user_sub = Usuario.objects.create_user(
            username="sub_smtp",
            email="sub_smtp@teste.com",
            password="password123"
        )
        UsuarioCondominio.objects.create(
            usuario=user_sub,
            condominio=self.condominio,
            perfil=perfil_sub,
            ativo=True
        )

        user_condomino = Usuario.objects.create_user(
            username="morador_smtp",
            email="morador_smtp@teste.com",
            password="password123"
        )
        UsuarioCondominio.objects.create(
            usuario=user_condomino,
            condominio=self.condominio,
            perfil=self.perfil_condomino,
            ativo=True
        )

        # 1. Condômino comum NÃO pode acessar /api/configuracoes-smtp/atual/ (403)
        self.client.force_authenticate(user=user_condomino)
        resp_forbidden = self.client.get("/api/configuracoes-smtp/atual/")
        self.assertEqual(resp_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Subsíndico PODE criar e editar a configuração SMTP do seu condomínio
        self.client.force_authenticate(user=user_sub)
        resp_save = self.client.post("/api/configuracoes-smtp/atual/", {
            "nome_exibicao_remetente": "Gestão Condomínio Teste",
            "email_remetente": "contato@condominioteste.com.br",
            "email_resposta": "sindico@condominioteste.com.br",
            "host": "smtp.provedor.com.br",
            "porta": 587,
            "usuario_smtp": "contato@condominioteste.com.br",
            "senha_smtp": "minha_senha_secreta_123",
            "usar_tls": True,
            "usar_ssl": False,
            "timeout": 20,
            "ativo": True,
        })
        self.assertEqual(resp_save.status_code, status.HTTP_201_CREATED)
        self.assertTrue(resp_save.data["configurado"])
        self.assertTrue(resp_save.data["dados"]["possui_senha"])
        self.assertNotIn("senha_smtp", resp_save.data["dados"])

        # 3. Atualização sem enviar senha preserva a senha salva anteriormente
        resp_update = self.client.post("/api/configuracoes-smtp/atual/", {
            "nome_exibicao_remetente": "Gestão Atualizada",
            "host": "smtp.provedor.com.br",
            "porta": 587,
            "usuario_smtp": "contato@condominioteste.com.br",
        })
        self.assertEqual(resp_update.status_code, status.HTTP_200_OK)
        cfg = ConfiguracaoSMTP.objects.get(condominio=self.condominio)
        self.assertEqual(cfg.senha_smtp, "minha_senha_secreta_123")
        self.assertEqual(cfg.nome_exibicao_remetente, "Gestão Atualizada")

        # 4. Disparo de teste usa os dados configurados
        mail.outbox.clear()
        resp_test = self.client.post("/api/configuracoes-smtp/testar/", {
            "destinatario_teste": "verificacao@teste.com"
        })
        self.assertEqual(resp_test.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Gestão Atualizada <contato@condominioteste.com.br>", mail.outbox[0].from_email)
        self.assertEqual(mail.outbox[0].reply_to, ["sindico@condominioteste.com.br"])

        # 5. Subsíndico não pode excluir (DELETE restrito ao Síndico/Superuser)
        resp_del_sub = self.client.delete(f"/api/configuracoes-smtp/{cfg.id}/")
        self.assertEqual(resp_del_sub.status_code, status.HTTP_403_FORBIDDEN)

        # 6. Síndico / Superuser pode listar globalmente e excluir
        self.client.force_authenticate(user=self.user_sindico)
        resp_list = self.client.get("/api/configuracoes-smtp/")
        self.assertEqual(resp_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp_list.data["results"]), 1)

