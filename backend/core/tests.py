from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from decimal import Decimal
from datetime import date, timedelta
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock
import socket

from django.conf import settings
from config import db_switcher

from .models import (
    Perfil,
    Condominio,
    Unidade,
    Pessoa,
    VinculoPessoaUnidade,
    CargoCondominial,
    UsuarioCondominio,
    ConfiguracaoSMTP,
    EspacoComum,
    ReservaEspaco,
    BloqueioEspaco,
)

Usuario = get_user_model()


class Onda0SecurityHardeningTests(TestCase):
    """Regressões de segurança para SMTP, seleção de condomínio e RBAC."""

    def test_smtp_rejeita_destinos_privados_metadata_e_portas_nao_permitidas(self):
        from core.email_utils import validate_smtp_target

        for host, address in (
            ("smtp.example.test", "127.0.0.1"),
            ("smtp.example.test", "169.254.169.254"),
            ("smtp.example.test", "10.0.0.1"),
        ):
            with self.subTest(address=address), patch(
                "core.email_utils.socket.getaddrinfo",
                return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 587))],
            ), self.assertRaises(ValueError):
                validate_smtp_target(host, 587)
        for port in (22, 6379):
            with self.subTest(port=port), self.assertRaises(ValueError):
                validate_smtp_target("smtp.example.test", port)

    def test_criptografia_smtp_roundtrip_e_normaliza_app_password(self):
        from core.crypto import encrypt_secret, decrypt_secret, is_encrypted_secret
        from core.email_utils import enviar_email_teste_smtp

        encrypted = encrypt_secret("abcd efgh ijkl mnop")
        self.assertTrue(is_encrypted_secret(encrypted))
        self.assertEqual(decrypt_secret(encrypted), "abcd efgh ijkl mnop")
        condo = Condominio.objects.create(nome="SMTP Test", endereco="Rua A")
        cfg = ConfiguracaoSMTP(condominio=condo, host="smtp.gmail.com", porta=587)
        cfg.set_senha_smtp("abcd efgh ijkl mnop")
        self.assertTrue(is_encrypted_secret(cfg.senha_smtp))
        self.assertEqual(cfg.get_senha_smtp_plain(), "abcd efgh ijkl mnop")
        cfg.save()
        cfg.refresh_from_db()
        self.assertEqual(cfg.get_senha_smtp_plain(), "abcd efgh ijkl mnop")

        connection = Mock()
        connection.send_messages.return_value = 1
        with patch("core.email_utils.socket.getaddrinfo", return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 587))
        ]), patch("core.email_utils.get_connection", return_value=connection) as get_connection:
            enviar_email_teste_smtp(
                host="smtp.gmail.com", porta=587, usuario_smtp="user@gmail.com",
                senha_smtp=encrypted, destinatario_teste="dest@example.com",
            )
        self.assertEqual(get_connection.call_args.kwargs["password"], "abcdefghijklmnop")

    def test_superuser_sem_header_de_condominio_recebe_400(self):
        admin = Usuario.objects.create_superuser("onda0-admin", "admin@example.com", "pw")
        client = APIClient()
        client.force_authenticate(admin)
        for headers in ({}, {"HTTP_X_CONDOMINIO_ID": "not-an-id"}):
            response = client.post("/api/configuracoes-smtp/atual/", {}, format="json", **headers)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_active_role_forjado_nao_expoe_prestacao_nao_publicada(self):
        from financeiro.models import PeriodoPrestacao
        condo = Condominio.objects.create(nome="RBAC", endereco="Rua B")
        profile, _ = Perfil.objects.get_or_create(codigo="CONDOMINO", defaults={"nome": "Condômino"})
        user = Usuario.objects.create_user("onda0-morador", password="pw")
        UsuarioCondominio.objects.create(usuario=user, condominio=condo, perfil=profile)
        PeriodoPrestacao.objects.create(
            condominio=condo, mes_referencia=date(2026, 10, 1), mes_referencia_rotulo="OUT/2026",
            data_vencimento=date(2026, 10, 5), data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31), status=PeriodoPrestacao.StatusPeriodo.ABERTO,
        )
        client = APIClient()
        client.force_authenticate(user)
        for forged in ("SUBSINDICO", "SINDICO"):
            response = client.get("/api/dashboard/stats/", HTTP_X_CONDOMINIO_ID=str(condo.id), HTTP_X_ACTIVE_ROLE=forged)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertIsNone(response.data.get("ultima_prestacao"))

        sindico_profile, _ = Perfil.objects.get_or_create(codigo="SINDICO", defaults={"nome": "Síndico"})
        sindico = Usuario.objects.create_user("onda0-dashboard-sindico", password="pw")
        UsuarioCondominio.objects.create(usuario=sindico, condominio=condo, perfil=sindico_profile)
        client.force_authenticate(sindico)
        response = client.get("/api/dashboard/stats/", HTTP_X_CONDOMINIO_ID=str(condo.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data["ultima_prestacao"])

    def test_subsindico_sem_acesso_total_nao_gerencia_usuarios_ou_promove_cargo(self):
        condo = Condominio.objects.create(nome="RBAC Subs", endereco="Rua C")
        perfil_sub, _ = Perfil.objects.get_or_create(codigo="SUBSINDICO", defaults={"nome": "Subsindico"})
        pessoa = Pessoa.objects.create(nome="Sub", cpf="12345678901")
        sub = Usuario.objects.create_user("onda0-sub", password="pw", pessoa=pessoa)
        UsuarioCondominio.objects.create(usuario=sub, condominio=condo, perfil=perfil_sub, acesso_total_sindico=False)
        target = Usuario.objects.create_user("onda0-alvo", password="pw")
        client = APIClient()
        client.force_authenticate(sub)
        headers = {"HTTP_X_CONDOMINIO_ID": str(condo.id)}
        self.assertEqual(client.post("/api/usuarios/", {"username": "novo", "password": "pw", "condominio_id": condo.id}, format="json", **headers).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(client.patch(f"/api/usuarios/{target.id}/", {"first_name": "Tentativa"}, format="json", **headers).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(client.post("/api/usuarios-condominios/", {"usuario": target.id, "condominio": condo.id, "perfil": "SUBSINDICO", "acesso_total_sindico": True}, format="json", **headers).status_code, status.HTTP_403_FORBIDDEN)


class CondominioAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Cria ou obtém Perfis (já semeados pela migration 0006/0007)
        self.perfil_sindico, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SINDICO,
            defaults={"nome": "Síndico", "descricao": "Acesso total"},
        )
        self.perfil_condomino, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.CONDOMINO,
            defaults={"nome": "Condômino", "descricao": "Acesso condômino"},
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
        from django.test import override_settings

        # 0. Por padrão, o Primeiro Acesso está desabilitado (retorna 403 Forbidden)
        resp_disabled = self.client.post("/api/auth/register-condomino/", {
            "cpf": "123.456.789-00",
            "email": "carlos@email.com",
            "password": "senha123password",
        })
        self.assertEqual(resp_disabled.status_code, status.HTTP_403_FORBIDDEN)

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

        with override_settings(ALLOW_FIRST_ACCESS_REGISTRATION=True):
            # 2. Cadastro sem CPF pré-existente falha
            resp_fail = self.client.post("/api/auth/register-condomino/", {
                "cpf": "000.000.000-99",
                "email": "carlos@email.com",
                "password": "senha123password"
            })
            self.assertEqual(resp_fail.status_code, status.HTTP_404_NOT_FOUND)

            # 3. Cadastro com CPF existente (sem username) define o CPF como login e envia e-mail
            resp_success = self.client.post("/api/auth/register-condomino/", {
                "cpf": "123.456.789-00",
                "email": "carlos@email.com",
                "password": "senha123password"
            })
            self.assertEqual(resp_success.status_code, status.HTTP_201_CREATED)
            self.assertEqual(resp_success.data["username"], "12345678900")
            self.assertEqual(resp_success.data["cpf"], "123.456.789-00")

            # Verifica se o e-mail foi disparado para a outbox
            self.assertEqual(len(mail.outbox), 1)
            self.assertIn("Confirmação de Cadastro", mail.outbox[0].subject)
            self.assertIn("carlos@email.com", mail.outbox[0].to)

            # 3.1. Login JWT funciona tanto com CPF formatado quanto apenas dígitos
            resp_login_fmt = self.client.post("/api/token/", {
                "username": "123.456.789-00",
                "password": "senha123password",
            })
            self.assertEqual(resp_login_fmt.status_code, status.HTTP_200_OK)
            self.assertIn("access", resp_login_fmt.data)

            resp_login_digits = self.client.post("/api/token/", {
                "username": "12345678900",
                "password": "senha123password",
            })
            self.assertEqual(resp_login_digits.status_code, status.HTTP_200_OK)

            # 4. Novo cadastro com o mesmo CPF agora deve ser bloqueado
            resp_dup = self.client.post("/api/auth/register-condomino/", {
                "cpf": "123.456.789-00",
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
        import socket
        from unittest.mock import patch
        from django.core import mail
        from core.crypto import is_encrypted_secret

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
        with patch(
            "core.email_utils.socket.getaddrinfo",
            return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 587))],
        ):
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
            self.assertTrue(is_encrypted_secret(cfg.senha_smtp))
            self.assertEqual(cfg.get_senha_smtp_plain(), "minha_senha_secreta_123")
            self.assertEqual(cfg.nome_exibicao_remetente, "Gestão Atualizada")

        # 4. Disparo de teste usa os dados configurados
        mail.outbox.clear()
        with patch(
            "core.email_utils.socket.getaddrinfo",
            return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 587))],
        ):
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

    def test_recuperar_e_redefinir_senha_via_cpf(self):
        import re
        from urllib.parse import urlparse, parse_qs
        from django.core import mail
        from django.test import override_settings

        pessoa = Pessoa.objects.create(
            nome="Fernanda Moradora",
            cpf="321.654.987-00",
            email="fernanda@condominio.com.br",
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=pessoa,
            unidade=self.unidade,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date.today(),
            responsavel=True,
        )

        # 1. Cadastra acesso inicial da moradora (pelo síndico / criação de usuário)
        Usuario.objects.create_user(
            username="32165498700",
            email="fernanda@condominio.com.br",
            password="senhaAntiga123",
            pessoa=pessoa,
        )

        # 2. Solicita recuperação de senha testando URL/path customizados de produção
        mail.outbox.clear()
        with override_settings(
            FRONTEND_BASE_URL="https://portal.condominiohortencias.com.br",
            PASSWORD_RESET_PATH="/nova-senha",
        ):
            resp_req = self.client.post("/api/auth/password-reset/", {
                "cpf": "321.654.987-00",
            })

        self.assertEqual(resp_req.status_code, status.HTTP_200_OK)
        self.assertTrue(resp_req.data["success"])
        self.assertNotIn("email_mascarado", resp_req.data)
        self.assertEqual(len(mail.outbox), 1)

        msg = mail.outbox[0]
        self.assertEqual(msg.to, ["fernanda@condominio.com.br"])
        match_url = re.search(r"https://portal\.condominiohortencias\.com\.br/nova-senha\?[^\s\"<]+", msg.body)
        self.assertIsNotNone(match_url)

        parsed = urlparse(match_url.group(0))
        qs = parse_qs(parsed.query)
        uid = qs["uid"][0]
        token = qs["token"][0]

        # 3. Valida token via GET antes de exibir formulário
        resp_check = self.client.get("/api/auth/password-reset-confirm/", {"uid": uid, "token": token})
        self.assertEqual(resp_check.status_code, status.HTTP_200_OK)
        self.assertTrue(resp_check.data["valid"])
        self.assertEqual(resp_check.data["cpf"], "***.***.***-00")

        # 4. Redefine a senha via POST
        resp_confirm = self.client.post("/api/auth/password-reset-confirm/", {
            "uid": uid,
            "token": token,
            "password": "novaSenhaForte456",
        })
        self.assertEqual(resp_confirm.status_code, status.HTTP_200_OK)
        self.assertTrue(resp_confirm.data["success"])

        # 5. O mesmo link/token não pode ser reutilizado
        resp_reuse = self.client.get("/api/auth/password-reset-confirm/", {"uid": uid, "token": token})
        self.assertEqual(resp_reuse.status_code, status.HTTP_400_BAD_REQUEST)

        # 6. Login com a nova senha e CPF funciona normalmente
        resp_login = self.client.post("/api/token/", {
            "username": "321.654.987-00",
            "password": "novaSenhaForte456",
        })
        self.assertEqual(resp_login.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp_login.data)

    def test_fluxo_completo_reserva_deck_reagendamento_cancelamento_e_controle_gestao(self):
        # Cria duas unidades e dois moradores + um subsíndico
        unidade_2 = Unidade.objects.create(
            condominio=self.condominio,
            bloco_torre="A",
            identificador="102",
            fracao_ideal=Decimal("0.050000"),
            area_privativa=Decimal("70.00"),
        )
        p1 = Pessoa.objects.create(nome="Morador Casa 101", cpf="101.101.101-01", email="m101@teste.com", telefone="85999990101")
        p2 = Pessoa.objects.create(nome="Morador Casa 102", cpf="102.102.102-02", email="m102@teste.com", telefone="85999990102")
        VinculoPessoaUnidade.objects.create(pessoa=p1, unidade=self.unidade, tipo="MORADOR", data_inicio=date.today(), responsavel=True)
        VinculoPessoaUnidade.objects.create(pessoa=p2, unidade=unidade_2, tipo="MORADOR", data_inicio=date.today(), responsavel=True)

        u_m1 = Usuario.objects.create_user(username="10110110101", email="m101@teste.com", password="password123", pessoa=p1)
        u_m2 = Usuario.objects.create_user(username="10210210202", email="m102@teste.com", password="password123", pessoa=p2)
        UsuarioCondominio.objects.create(usuario=u_m1, condominio=self.condominio, perfil=self.perfil_condomino)
        UsuarioCondominio.objects.create(usuario=u_m2, condominio=self.condominio, perfil=self.perfil_condomino)

        perfil_sub, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SUBSINDICO,
            defaults={"nome": "Subsíndico", "descricao": "Sub"},
        )
        u_sub = Usuario.objects.create_user(username="sub_deck", email="sub_deck@teste.com", password="password123")
        UsuarioCondominio.objects.create(usuario=u_sub, condominio=self.condominio, perfil=perfil_sub)

        # 1. Ao listar espaços pela primeira vez, o Deck padrão é provisionado automaticamente
        self.client.force_authenticate(user=u_m1)
        resp_espacos = self.client.get("/api/espacos-comuns/")
        self.assertEqual(resp_espacos.status_code, status.HTTP_200_OK)
        lista_espacos = resp_espacos.data["results"]
        self.assertEqual(len(lista_espacos), 1)
        deck_id = lista_espacos[0]["id"]

        data_1 = date.today() + timedelta(days=10)
        data_2 = date.today() + timedelta(days=15)

        # 2. Morador 1 tenta reservar para a unidade do vizinho (deve ser negado 403)
        resp_invalida = self.client.post("/api/reservas-espacos/", {
            "espaco": deck_id,
            "unidade": unidade_2.id,
            "data_reserva": data_1.isoformat(),
            "aceitou_termo": True,
        })
        self.assertEqual(resp_invalida.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Morador 1 reserva para sua própria unidade
        resp_cria = self.client.post("/api/reservas-espacos/", {
            "espaco": deck_id,
            "unidade": self.unidade.id,
            "data_reserva": data_1.isoformat(),
            "titulo_evento": "Aniversário Privado",
            "quantidade_convidados": 20,
            "aceitou_termo": True,
        })
        self.assertEqual(resp_cria.status_code, status.HTTP_201_CREATED)
        reserva_id = resp_cria.data["id"]
        self.assertEqual(resp_cria.data["status"], "CONFIRMADA")

        # 4. Morador 2 enxerga a ocupação no calendário, mas sem dados privados do vizinho, e não consegue reservar a mesma data
        self.client.force_authenticate(user=u_m2)
        resp_cal = self.client.get("/api/reservas-espacos/")
        item_cal = resp_cal.data["results"][0]
        self.assertEqual(item_cal["unidade_identificador"], "101")
        self.assertEqual(item_cal["titulo_evento"], "")
        self.assertEqual(item_cal["responsavel_telefone"], "")
        self.assertFalse(item_cal["pode_gerenciar"])

        resp_colisao = self.client.post("/api/reservas-espacos/", {
            "espaco": deck_id,
            "unidade": unidade_2.id,
            "data_reserva": data_1.isoformat(),
            "aceitou_termo": True,
        })
        self.assertEqual(resp_colisao.status_code, status.HTTP_400_BAD_REQUEST)

        # 5. Morador 1 reagenda sua reserva para data_2 -> libera data_1 automaticamente
        self.client.force_authenticate(user=u_m1)
        resp_reag = self.client.post(f"/api/reservas-espacos/{reserva_id}/reagendar/", {
            "nova_data": data_2.isoformat(),
            "motivo": "Mudança de data",
        })
        self.assertEqual(resp_reag.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_reag.data["data_reserva"], data_2.isoformat())
        self.assertEqual(resp_reag.data["data_anterior"], data_1.isoformat())
        self.assertEqual(resp_reag.data["total_reagendamentos"], 1)

        # Agora data_1 está livre para Morador 2 reservar
        self.client.force_authenticate(user=u_m2)
        resp_m2_ok = self.client.post("/api/reservas-espacos/", {
            "espaco": deck_id,
            "unidade": unidade_2.id,
            "data_reserva": data_1.isoformat(),
            "aceitou_termo": True,
        })
        self.assertEqual(resp_m2_ok.status_code, status.HTTP_201_CREATED)

        # 6. Subsíndico tem controle geral: vê dados completos, bloqueia data livre e cancela qualquer reserva
        self.client.force_authenticate(user=u_sub)
        resp_sub_list = self.client.get("/api/reservas-espacos/")
        reserva_m1_visao_sub = next(r for r in resp_sub_list.data["results"] if r["id"] == reserva_id)
        self.assertEqual(reserva_m1_visao_sub["responsavel_nome"], "Morador Casa 101")
        self.assertEqual(reserva_m1_visao_sub["responsavel_telefone"], "85999990101")
        self.assertTrue(reserva_m1_visao_sub["pode_gerenciar"])

        data_manutencao = date.today() + timedelta(days=20)
        resp_bloq = self.client.post("/api/bloqueios-espacos/", {
            "espaco": deck_id,
            "data_bloqueio": data_manutencao.isoformat(),
            "motivo": "Manutenção Elétrica do Deck",
        })
        self.assertEqual(resp_bloq.status_code, status.HTTP_201_CREATED)

        resp_cancel_sub = self.client.post(f"/api/reservas-espacos/{reserva_id}/cancelar/", {
            "motivo": "Interdição emergencial",
        })
        self.assertEqual(resp_cancel_sub.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_cancel_sub.data["status"], "CANCELADA")

    def test_multiplos_sindicos_ativos_no_mesmo_condominio(self):
        p_sind1 = Pessoa.objects.create(nome="Síndico Principal", cpf="701.701.701-01", email="s1@condo.com")
        p_sind2 = Pessoa.objects.create(nome="Co-Síndica Geral", cpf="702.702.702-02", email="s2@condo.com")

        self.client.force_authenticate(user=self.user_sindico)

        # Cadastra o primeiro mandato ativo de SINDICO sem data_fim
        r1 = self.client.post("/api/cargos-condominiais/", {
            "condominio": self.condominio.id,
            "pessoa": p_sind1.id,
            "cargo": "SINDICO",
            "data_inicio": date.today().isoformat(),
            "ativo": True,
        })
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)

        # Cadastra o segundo mandato ativo de SINDICO sem data_fim no mesmo condomínio (deve ser permitido)
        r2 = self.client.post("/api/cargos-condominiais/", {
            "condominio": self.condominio.id,
            "pessoa": p_sind2.id,
            "cargo": "SINDICO",
            "data_inicio": date.today().isoformat(),
            "ativo": True,
        })
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)

        # Tentar duplicar a MESMA pessoa no mesmo cargo ativo deve falhar
        r_dup = self.client.post("/api/cargos-condominiais/", {
            "condominio": self.condominio.id,
            "pessoa": p_sind1.id,
            "cargo": "SINDICO",
            "data_inicio": date.today().isoformat(),
            "ativo": True,
        })
        self.assertEqual(r_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Endpoint sindico-ativo retorna a lista de síndicos ativos
        resp_ativos = self.client.get(f"/api/financeiro/periodos/sindico-ativo/?condominio={self.condominio.id}")
        self.assertEqual(resp_ativos.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp_ativos.data["sindicos"]), 2)

        # Dois usuários distintos com perfil SINDICO no mesmo condomínio também funcionam normalmente
        u_s1 = Usuario.objects.create_user(username="sindico_1", password="password123", pessoa=p_sind1)
        u_s2 = Usuario.objects.create_user(username="sindico_2", password="password123", pessoa=p_sind2)
        UsuarioCondominio.objects.create(usuario=u_s1, condominio=self.condominio, perfil=self.perfil_sindico, ativo=True)
        UsuarioCondominio.objects.create(usuario=u_s2, condominio=self.condominio, perfil=self.perfil_sindico, ativo=True)
        self.assertEqual(
            UsuarioCondominio.objects.filter(condominio=self.condominio, perfil=self.perfil_sindico, ativo=True).count(),
            3,  # user_sindico do setUp + u_s1 + u_s2
        )

    def test_subsindico_com_acesso_total_mantendo_nome_subsindico(self):
        perfil_sub, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SUBSINDICO,
            defaults={"nome": "Subsíndico", "descricao": "Subsíndico"},
        )
        p_sub = Pessoa.objects.create(nome="Roberto Subsíndico", cpf="808.808.808-08", email="roberto@condo.com")
        user_sub = Usuario.objects.create_user(
            username="roberto_sub",
            email="roberto@condo.com",
            password="password123",
            pessoa=p_sub,
        )
        vinculo = UsuarioCondominio.objects.create(
            usuario=user_sub,
            condominio=self.condominio,
            perfil=perfil_sub,
            acesso_total_sindico=False,
            ativo=True,
        )
        mandato = CargoCondominial.objects.create(
            condominio=self.condominio,
            pessoa=p_sub,
            cargo=CargoCondominial.TipoCargo.SUBSINDICO,
            data_inicio=date.today(),
            ativo=True,
            acesso_total_sindico=False,
        )

        # 1. Sem autorização do Síndico, o Subsíndico não pode criar usuários, nem contas bancárias, nem auto-elevar seu mandato
        self.client.force_authenticate(user=user_sub)
        resp_negado = self.client.post("/api/usuarios/", {
            "username": "teste_bloqueado",
            "password": "password123",
        })
        self.assertEqual(resp_negado.status_code, status.HTTP_403_FORBIDDEN)

        resp_auto_elevacao = self.client.patch(f"/api/cargos-condominiais/{mandato.id}/", {
            "acesso_total_sindico": True,
        })
        self.assertEqual(resp_auto_elevacao.status_code, status.HTTP_403_FORBIDDEN)

        # 2. O Síndico concede o mesmo acesso que ele ao Subsíndico mantendo o perfil SUBSINDICO
        self.client.force_authenticate(user=self.user_sindico)
        resp_concede = self.client.put(f"/api/usuarios/{user_sub.id}/", {
            "username": "roberto_sub",
            "email": "roberto@condo.com",
            "condominio_id": self.condominio.id,
            "perfil": "SUBSINDICO",
            "acesso_total_sindico": True,
            "is_active": True,
        })
        self.assertEqual(resp_concede.status_code, status.HTTP_200_OK)

        vinculo.refresh_from_db()
        mandato.refresh_from_db()
        self.assertEqual(vinculo.perfil.codigo, "SUBSINDICO")
        self.assertTrue(vinculo.acesso_total_sindico)
        self.assertTrue(mandato.acesso_total_sindico)

        # 3. /api/auth/me/ mantém perfil_principal == SUBSINDICO e informa subsindico_acesso_total == True
        self.client.force_authenticate(user=user_sub)
        resp_me = self.client.get("/api/auth/me/")
        self.assertEqual(resp_me.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_me.data["perfil_principal"], "SUBSINDICO")
        self.assertTrue(resp_me.data["subsindico_acesso_total"])
        self.assertEqual(resp_me.data["vinculos_condominios"][0]["perfil_nome"], "Subsíndico")
        self.assertTrue(resp_me.data["vinculos_condominios"][0]["acesso_total_sindico"])

        # 4. Agora, atuando como SUBSINDICO (mesmo enviando X-Active-Role: SUBSINDICO), possui acesso total de Síndico:
        # pode criar/excluir usuários e criar/excluir contas bancárias
        resp_cria_user = self.client.post(
            "/api/usuarios/",
            {
                "username": "morador_criado_pelo_sub",
                "email": "m_sub@condo.com",
                "password": "SenhaForte#2026",
                "condominio_id": self.condominio.id,
                "perfil": "CONDOMINO",
            },
            HTTP_X_ACTIVE_ROLE="SUBSINDICO",
        )
        self.assertEqual(resp_cria_user.status_code, status.HTTP_201_CREATED)

        resp_cria_conta = self.client.post(
            "/api/financeiro/contas-bancarias/",
            {
                "condominio": self.condominio.id,
                "banco_nome": "Banco Inter",
                "tipo_conta": "CORRENTE",
                "descricao": "Conta Principal",
                "conta": "99887-6",
            },
            HTTP_X_ACTIVE_ROLE="SUBSINDICO",
        )
        self.assertEqual(resp_cria_conta.status_code, status.HTTP_201_CREATED)

        resp_del_user = self.client.delete(
            f"/api/usuarios/{resp_cria_user.data['id']}/",
            HTTP_X_ACTIVE_ROLE="SUBSINDICO",
        )
        self.assertEqual(resp_del_user.status_code, status.HTTP_204_NO_CONTENT)

    def test_listagem_usuarios_exibe_todos_usuarios_vinculados_ao_condominio(self):
        from .models import Funcionario

        # Cria Síndico não-superuser do condomínio 1
        user_sindico_c1 = Usuario.objects.create_user(
            username="sindico_nao_super",
            email="sind_c1@condo.com",
            password="password123",
        )
        UsuarioCondominio.objects.create(
            usuario=user_sindico_c1,
            condominio=self.condominio,
            perfil=self.perfil_sindico,
            ativo=True,
        )

        # Usuário A: vinculado apenas por Unidade (sem registro explícito em UsuarioCondominio)
        p_unid = Pessoa.objects.create(nome="Morador Sem UC", cpf="911.911.911-11", email="m_sem_uc@condo.com")
        VinculoPessoaUnidade.objects.create(
            pessoa=p_unid,
            unidade=self.unidade,
            tipo=VinculoPessoaUnidade.TipoVinculo.INQUILINO,
            data_inicio=date.today(),
        )
        u_sem_uc = Usuario.objects.create_user(username="morador_sem_uc", password="password123", pessoa=p_unid)

        # Usuário B: vinculado apenas como Funcionário do condomínio (sem registro em UsuarioCondominio)
        p_func = Pessoa.objects.create(nome="Porteiro Sem UC", cpf="922.922.922-22", email="f_sem_uc@condo.com")
        Funcionario.objects.create(
            pessoa=p_func,
            condominio=self.condominio,
            cargo=Funcionario.CargoFuncionario.PORTEIRO,
            endereco_proprio="Rua X, 10",
            data_admissao=date.today(),
            ativo=True,
        )
        u_func_sem_uc = Usuario.objects.create_user(username="porteiro_sem_uc", password="password123", pessoa=p_func)

        # Usuário C: de outro condomínio (NÃO deve aparecer)
        condo_outro = Condominio.objects.create(
            nome="Outro Condomínio",
            cnpj="77.666.555/0001-44",
            endereco="Rua Outra",
            cidade="Fortaleza",
            uf="CE",
        )
        u_outro = Usuario.objects.create_user(username="usuario_outro_condo", password="password123")
        UsuarioCondominio.objects.create(usuario=u_outro, condominio=condo_outro, perfil=self.perfil_condomino, ativo=True)

        self.client.force_authenticate(user=user_sindico_c1)
        resp = self.client.get("/api/usuarios/", {"no_page": "true"}, HTTP_X_CONDOMINIO_ID=str(self.condominio.id))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        resp_page_size = self.client.get(
            "/api/usuarios/", {"page_size": "999"},
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_page_size.status_code, status.HTTP_200_OK)
        self.assertIsInstance(resp_page_size.data, dict)
        self.assertEqual(set(resp_page_size.data), {"count", "next", "previous", "results"})
        self.assertLessEqual(len(resp_page_size.data["results"]), 200)

        self.assertIsInstance(resp.data, dict)
        self.assertEqual(set(resp.data), {"count", "next", "previous", "results"})
        dados = resp.data["results"]
        usernames = [u["username"] for u in dados]
        self.assertIn("sindico_test", usernames)
        self.assertIn("sindico_nao_super", usernames)
        self.assertIn("morador_sem_uc", usernames)
        self.assertIn("porteiro_sem_uc", usernames)
        self.assertNotIn("usuario_outro_condo", usernames)

        # Verifica se o vínculo inferido aparece em vinculos_condominios para exibição na tabela
        item_inq = next(u for u in dados if u["username"] == "morador_sem_uc")
        self.assertEqual(item_inq["vinculos_condominios"][0]["perfil"], "INQUILINO")
        self.assertEqual(item_inq["vinculos_condominios"][0]["condominio"], self.condominio.id)

    def test_perfil_inquilino_acesso_restrito_apenas_meu_espaco(self):
        from financeiro.models import PeriodoPrestacao, ReceitaCota

        perfil_inquilino, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.INQUILINO,
            defaults={"nome": "Inquilino", "descricao": "Somente Meu Espaço"},
        )
        p_inq = Pessoa.objects.create(nome="Lucas Inquilino", cpf="616.616.616-16", email="lucas@inq.com")
        VinculoPessoaUnidade.objects.create(
            pessoa=p_inq,
            unidade=self.unidade,
            tipo=VinculoPessoaUnidade.TipoVinculo.INQUILINO,
            data_inicio=date.today(),
            responsavel=False,
        )
        u_inq = Usuario.objects.create_user(
            username="lucas_inquilino",
            email="lucas@inq.com",
            password="password123",
            pessoa=p_inq,
        )
        UsuarioCondominio.objects.create(
            usuario=u_inq,
            condominio=self.condominio,
            perfil=perfil_inquilino,
            ativo=True,
        )

        # Cria uma prestação publicada com uma cota para a unidade do inquilino
        periodo_pub = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 10, 1),
            mes_referencia_rotulo="OUTUBRO/2026",
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            data_vencimento=date(2026, 10, 10),
            valor_cota_padrao=Decimal("380.00"),
            sindico_nome="Síndico Teste",
            status=PeriodoPrestacao.StatusPeriodo.PUBLICADO,
        )
        data_futura = date.today() + timedelta(days=15)
        ReceitaCota.objects.create(
            periodo=periodo_pub,
            unidade=self.unidade,
            numero_ordem=1,
            mes_referencia=date(2026, 10, 1),
            valor_titulo=Decimal("380.00"),
            data_vencimento=data_futura,
            status=ReceitaCota.StatusCota.PENDENTE,
        )

        self.client.force_authenticate(user=u_inq)

        # 1. /api/auth/me/ retorna perfil_principal == INQUILINO e unidades vinculadas (para o Meu Espaço)
        resp_me = self.client.get("/api/auth/me/", HTTP_X_CONDOMINIO_ID=str(self.condominio.id))
        self.assertEqual(resp_me.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_me.data["perfil_principal"], "INQUILINO")
        self.assertEqual(len(resp_me.data["unidades_vinculadas"]), 1)

        # 2. Meu Espaço: pode consultar situação financeira/cotas da sua própria unidade, MAS NÃO recebe prestações publicadas
        resp_area = self.client.get("/api/financeiro/morador/", HTTP_X_CONDOMINIO_ID=str(self.condominio.id))
        self.assertEqual(resp_area.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_area.data["prestacoes_publicadas"], [])
        self.assertEqual(len(resp_area.data["minhas_cotas"]), 1)

        resp_inad_unid = self.client.get(f"/api/financeiro/inadimplencia/unidade/{self.unidade.id}/")
        self.assertEqual(resp_inad_unid.status_code, status.HTTP_200_OK)

        # 3. Bloqueado no Dashboard Geral e na Prestação de Contas (403 Forbidden)
        resp_dash = self.client.get("/api/dashboard/stats/", HTTP_X_CONDOMINIO_ID=str(self.condominio.id))
        self.assertEqual(resp_dash.status_code, status.HTTP_403_FORBIDDEN)

        resp_periodos = self.client.get("/api/financeiro/periodos/", HTTP_X_CONDOMINIO_ID=str(self.condominio.id))
        self.assertEqual(resp_periodos.status_code, status.HTTP_403_FORBIDDEN)

        resp_pdf_prest = self.client.get(f"/api/financeiro/periodos/{periodo_pub.id}/exportar-pdf/")
        self.assertEqual(resp_pdf_prest.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Liberado na Reserva de Deck (consulta calendário, cria, reagenda e cancela reserva da sua unidade)
        resp_espacos = self.client.get("/api/espacos-comuns/", HTTP_X_CONDOMINIO_ID=str(self.condominio.id))
        self.assertEqual(resp_espacos.status_code, status.HTTP_200_OK)
        deck_id = resp_espacos.data["results"][0]["id"]

        data_reserva = date.today() + timedelta(days=10)
        resp_cria_reserva = self.client.post(
            "/api/reservas-espacos/",
            {
                "espaco": deck_id,
                "unidade": self.unidade.id,
                "data_reserva": data_reserva.isoformat(),
                "titulo_evento": "Churrasco Inquilino",
                "quantidade_convidados": 12,
                "aceitou_termo": True,
            },
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_cria_reserva.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp_cria_reserva.data["status"], "CONFIRMADA")


class TestIsolationAntiTursoTests(TestCase):
    """Garante a trava P0-01: os testes nunca tocam o Turso remoto, o db.sqlite3 nem backend/media."""

    def test_is_testing_flag_ativo(self):
        self.assertTrue(settings.IS_TESTING)

    def test_nenhum_alias_usa_libsql_turso_ou_banco_em_disco(self):
        db_em_disco = (Path(settings.BASE_DIR) / "db.sqlite3").resolve()
        for alias, config in settings.DATABASES.items():
            with self.subTest(alias=alias):
                engine = str(config.get("ENGINE", ""))
                nome = str(config.get("NAME", ""))
                self.assertNotIn("libsql", engine.lower())
                self.assertNotEqual(alias.strip().lower(), "turso")
                self.assertNotIn("turso", nome.lower())
                self.assertFalse(nome.lower().startswith(("libsql://", "https://", "http://")))
                if nome not in ("", ":memory:") and "mode=memory" not in nome:
                    self.assertNotEqual(Path(nome).resolve(), db_em_disco)
                # Reforco: durante os testes todo alias precisa usar banco em memoria.
                self.assertTrue(
                    nome == ":memory:" or "memorydb" in nome or "mode=memory" in nome,
                    f"Alias {alias} deveria usar banco em memoria, mas usa {nome!r}",
                )

    def test_media_root_aponta_para_diretorio_temporario(self):
        media_root = Path(settings.MEDIA_ROOT).resolve()
        temp_root = Path(tempfile.gettempdir()).resolve()
        media_projeto = (Path(settings.BASE_DIR) / "media").resolve()
        self.assertNotEqual(media_root, media_projeto)
        self.assertFalse(media_root.is_relative_to(Path(settings.BASE_DIR).resolve()))
        self.assertTrue(
            media_root.is_relative_to(temp_root),
            f"MEDIA_ROOT deveria estar no diretorio temporario, mas aponta para {media_root}",
        )

    def test_acesso_ao_turso_bloqueado_durante_testes(self):
        with self.assertRaises(RuntimeError):
            db_switcher.get_effective_turso_credentials()
        with self.assertRaises(RuntimeError):
            db_switcher.sync_turso_connection_settings()
        with self.assertRaises(RuntimeError):
            db_switcher.resolve_alias_for_target("turso")

    def test_bloqueio_nao_registra_alias_turso_nas_configuracoes(self):
        antes = {alias: dict(config) for alias, config in settings.DATABASES.items()}
        with self.assertRaises(RuntimeError):
            db_switcher.sync_turso_connection_settings()
        self.assertEqual(set(settings.DATABASES.keys()), set(antes.keys()))
        self.assertNotIn("turso", settings.DATABASES)
        for alias, config in antes.items():
            self.assertEqual(settings.DATABASES[alias].get("ENGINE"), config.get("ENGINE"))
            self.assertEqual(settings.DATABASES[alias].get("NAME"), config.get("NAME"))

    def test_roteamento_local_continua_apontando_para_default(self):
        self.assertEqual(db_switcher.resolve_alias_for_target("local"), "default")
        self.assertEqual(db_switcher.get_active_db_alias(), "default")


class PessoaPIIRegressionTests(TestCase):
    def test_resident_scope_and_council_pii_masking_and_search(self):
        condo = Condominio.objects.create(nome="PII Condo", endereco="Rua PII")
        unit = Unidade.objects.create(condominio=condo, identificador="101")
        owner = Pessoa.objects.create(
            nome="Owner Person", cpf="111.222.333-44", email="owner@example.com",
            telefone="11999990000", data_nascimento=date(1980, 1, 2),
        )
        other = Pessoa.objects.create(
            nome="Other Person", cpf="555.666.777-88", email="other@example.com",
            telefone="11888880000", data_nascimento=date(1985, 2, 3),
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=owner, unidade=unit, data_inicio=date.today(), responsavel=True,
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=other, unidade=unit, data_inicio=date.today(),
        )
        resident_profile, _ = Perfil.objects.get_or_create(
            codigo="CONDOMINO", defaults={"nome": "Condomino"},
        )
        council_profile, _ = Perfil.objects.get_or_create(
            codigo="CONSELHEIRO", defaults={"nome": "Conselheiro"},
        )
        resident = Usuario.objects.create_user(
            username="pii-resident", password="pw", pessoa=owner,
        )
        UsuarioCondominio.objects.create(
            usuario=resident, condominio=condo, perfil=resident_profile,
        )
        council = Usuario.objects.create_user(username="pii-council", password="pw")
        UsuarioCondominio.objects.create(
            usuario=council, condominio=condo, perfil=council_profile,
        )

        client = APIClient()
        client.force_authenticate(resident)
        response = client.get("/api/pessoas/", {"condominio": condo.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        resident_rows = response.data.get("results", response.data)
        self.assertEqual([row["id"] for row in resident_rows], [owner.id])

        client.force_authenticate(council)
        response = client.get("/api/pessoas/", {"condominio": condo.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rows = response.data.get("results", response.data)
        other_row = next(row for row in rows if row["id"] == other.id)
        self.assertEqual(other_row["cpf"], "***.***.***-**")
        self.assertIsNone(other_row["telefone"])
        self.assertIsNone(other_row["data_nascimento"])
        self.assertEqual(other_row["email"], "o***@example.com")

        response = client.get(
            "/api/pessoas/", {"condominio": condo.id, "search": "555.666.777-88"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data.get("results", response.data), [])


class PDFMagicBytesValidationTests(TestCase):
    def test_pdf_bytes_valid_fake_empty_and_size_limit(self):
        from django.core.exceptions import ValidationError
        from core.validators import validate_pdf_bytes

        self.assertIsNone(validate_pdf_bytes(b"%PDF-1.7 body", "receipt.PDF"))
        for content, filename, limit in (
            (b"<html>fake</html>", "fake.pdf", 100),
            (b"", "empty.pdf", 100),
            (b"%PDF-1.7 too large", "large.pdf", 5),
        ):
            with self.subTest(filename=filename), self.assertRaises(ValidationError):
                validate_pdf_bytes(content, filename, max_bytes=limit)

    def test_uploaded_pdf_and_comprovantes_preserve_cursor_and_validate_signatures(self):
        from django.core.exceptions import ValidationError
        from django.core.files.uploadedfile import SimpleUploadedFile
        from core.validators import validate_pdf_uploaded_file, validate_comprovante_file

        pdf = SimpleUploadedFile("receipt.pdf", b"%PDF-1.7 payload")
        pdf.seek(8)
        validate_pdf_uploaded_file(pdf)
        self.assertEqual(pdf.tell(), 8)

        valid_files = (
            ("receipt.pdf", b"%PDF-1.7 payload"),
            ("image.png", b"\x89PNG\r\n\x1a\n" + b"data"),
            ("image.jpg", b"\xff\xd8\xff" + b"data"),
            ("image.webp", b"RIFFxxxxWEBPdata"),
        )
        for filename, content in valid_files:
            with self.subTest(filename=filename):
                uploaded = SimpleUploadedFile(filename, content)
                uploaded.seek(min(2, len(content)))
                old_position = uploaded.tell()
                validate_comprovante_file(uploaded)
                self.assertEqual(uploaded.tell(), old_position)

        invalid = SimpleUploadedFile("script.pdf", b"<script>alert(1)</script>")
        with self.assertRaises(ValidationError):
            validate_comprovante_file(invalid)
        with self.assertRaises(ValidationError):
            validate_pdf_uploaded_file(SimpleUploadedFile("fake.pdf", b"<html>fake</html>"))
        with self.assertRaises(ValidationError):
            validate_comprovante_file(SimpleUploadedFile("too-big.png", b"\x89PNG\r\n\x1a\n" + b"x" * 8), max_bytes=8)


class P102AuthSecurityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = Usuario.objects.create_user(
            username="p102-user",
            email="p102@example.test",
            password="SenhaInicial#2026",
        )

    def test_password_reset_request_is_generic_for_missing_email_and_smtp_error(self):
        from core.views import GENERIC_RESET_RESPONSE

        missing = self.client.post("/api/auth/password-reset/", {"cpf": "98765432100"})
        self.assertEqual(missing.status_code, status.HTTP_200_OK)
        self.assertEqual(missing.data, GENERIC_RESET_RESPONSE)

        pessoa_sem_email = Pessoa.objects.create(nome="Sem Email", cpf="123.456.789-01")
        Usuario.objects.create_user(username="12345678901", password="SenhaInicial#2026", pessoa=pessoa_sem_email)
        no_email = self.client.post("/api/auth/password-reset/", {"cpf": "12345678901"})
        self.assertEqual(no_email.status_code, status.HTTP_200_OK)
        self.assertEqual(no_email.data, GENERIC_RESET_RESPONSE)

        pessoa_com_email = Pessoa.objects.create(
            nome="Com Email", cpf="234.567.890-12", email="secret@example.test"
        )
        Usuario.objects.create_user(
            username="23456789012", email=pessoa_com_email.email,
            password="SenhaInicial#2026", pessoa=pessoa_com_email,
        )
        with patch("core.views.obter_conexao_email_condominio", side_effect=RuntimeError("smtp secret")):
            smtp_error = self.client.post("/api/auth/password-reset/", {"cpf": "23456789012"})
        self.assertEqual(smtp_error.status_code, status.HTTP_200_OK)
        self.assertEqual(smtp_error.data, GENERIC_RESET_RESPONSE)
        self.assertNotIn("smtp secret", str(smtp_error.data))
        self.assertNotIn("email_mascarado", smtp_error.data)

    def test_weak_passwords_are_rejected_in_registration_and_reset(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.test import override_settings
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        with override_settings(ALLOW_FIRST_ACCESS_REGISTRATION=True):
            pessoa = Pessoa.objects.create(nome="Novo Morador", cpf="345.678.901-23", email="new@example.test")
            register = self.client.post("/api/auth/register-condomino/", {
                "cpf": "34567890123", "password": "abc", "email": "new@example.test",
            })
            self.assertEqual(register.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("errors", register.data)

        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        reset = self.client.post("/api/auth/password-reset-confirm/", {
            "uid": uid, "token": token, "password": "abc",
        })
        self.assertEqual(reset.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("errors", reset.data)

    def test_logout_revokes_own_token_blocks_other_users_and_is_idempotent(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client.force_authenticate(self.user)
        missing = self.client.post("/api/auth/logout/", {})
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)

        other = Usuario.objects.create_user(username="p102-other", password="SenhaInicial#2026")
        other_token = str(RefreshToken.for_user(other))
        denied = self.client.post("/api/auth/logout/", {"refresh": other_token})
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        own_token = str(RefreshToken.for_user(self.user))
        logout = self.client.post("/api/auth/logout/", {"refresh": own_token})
        self.assertEqual(logout.status_code, status.HTTP_204_NO_CONTENT)
        repeated = self.client.post("/api/auth/logout/", {"refresh": own_token})
        self.assertEqual(repeated.status_code, status.HTTP_204_NO_CONTENT)

        self.client.force_authenticate(user=None)
        refresh = self.client.post("/api/token/refresh/", {"refresh": own_token})
        self.assertEqual(refresh.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rotation_blacklists_old_token(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        old_token = str(RefreshToken.for_user(self.user))
        rotated = self.client.post("/api/token/refresh/", {"refresh": old_token})
        self.assertEqual(rotated.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", rotated.data)
        reused = self.client.post("/api/token/refresh/", {"refresh": old_token})
        self.assertEqual(reused.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_auth_password_reset_throttle_can_be_enabled_in_tests(self):
        from django.core.cache import cache
        from django.test import override_settings

        cache.clear()
        try:
            with override_settings(ENABLE_THROTTLING_IN_TESTS=True):
                responses = [
                    self.client.post("/api/auth/password-reset/", {"cpf": "98765432100"})
                    for _ in range(6)
                ]
            self.assertTrue(all(response.status_code == status.HTTP_200_OK for response in responses[:5]))
            self.assertEqual(responses[5].status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        finally:
            cache.clear()


class ObservabilityTests(TestCase):
    def test_health_check_ok_returns_200_with_no_store_and_no_secrets(self):
        response = APIClient().get("/api/health/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "ok")
        self.assertEqual(response.data["database"], "ok")
        self.assertIsInstance(response.data["latency_ms"], (int, float))
        self.assertRegex(
            response.data["timestamp"],
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$",
        )
        self.assertEqual(response["Cache-Control"], "no-store")

        body = response.content.decode("utf-8")
        for secret in (settings.SECRET_KEY, "DATABASE_URL", "db.sqlite3", "password", "Traceback"):
            self.assertNotIn(secret, body)

    def test_health_check_database_failure_returns_503_without_leaking_details(self):
        with patch("core.health_views.connection") as mock_connection:
            mock_connection.cursor.side_effect = RuntimeError(
                "FATAL: password authentication failed postgres://user:secret@db/db.sqlite3\nTraceback"
            )
            with self.assertLogs("core.health", level="ERROR") as captured:
                response = APIClient().get("/api/health/")

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["status"], "degraded")
        self.assertEqual(response.data["database"], "unavailable")
        self.assertRegex(
            response.data["timestamp"],
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$",
        )
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertNotIn("latency_ms", response.data)

        body = response.content.decode("utf-8")
        for leak in ("postgres://", "password", "secret", "db.sqlite3", "Traceback", "RuntimeError"):
            self.assertNotIn(leak, body)
        self.assertIn("Health check failed: database unavailable", captured.output[0])

    def test_json_formatter_and_sensitive_filter_redact_secrets(self):
        import json as json_lib
        import logging as logging_lib
        from io import StringIO
        from config.logging_utils import JsonLogFormatter, SensitiveDataFilter

        stream = StringIO()
        handler = logging_lib.StreamHandler(stream)
        handler.setFormatter(JsonLogFormatter())
        handler.addFilter(SensitiveDataFilter())

        logger = logging_lib.Logger("core.tests.observability", level=logging_lib.INFO)
        logger.addHandler(handler)

        logger.info(
            "Login recebido: %s",
            {
                "password": "SenhaSecreta123",
                "token": "jwt-secreto",
                "cpf": "12345678901",
                "nome": "Ana",
            },
        )
        line = stream.getvalue().strip()
        self.assertEqual(len(line.splitlines()), 1)
        payload = json_lib.loads(line)
        self.assertTrue(payload["timestamp"].endswith("Z"))
        self.assertEqual(payload["level"], "INFO")
        self.assertEqual(payload["logger"], "core.tests.observability")
        self.assertEqual(payload["module"], "tests")
        self.assertIsInstance(payload["lineno"], int)
        self.assertIn("exception", payload)
        self.assertIsNone(payload["exception"])
        self.assertIn("Ana", payload["message"])
        self.assertIn("'password': '***'", payload["message"])
        self.assertIn("'token': '***'", payload["message"])
        self.assertIn("'cpf': '***'", payload["message"])
        for secret in ("SenhaSecreta123", "jwt-secreto", "12345678901"):
            self.assertNotIn(secret, line)

        extra_record = logger.makeRecord(
            logger.name,
            logging_lib.INFO,
            __file__,
            1,
            "Contexto",
            (),
            None,
            extra={
                "authorization": "Bearer segredo",
                "contexto": {"api_key": "chave-secreta", "senha": "outra-senha", "ok": "visivel"},
            },
        )
        self.assertTrue(SensitiveDataFilter().filter(extra_record))
        self.assertEqual(extra_record.authorization, "***")
        self.assertEqual(
            extra_record.contexto,
            {"api_key": "***", "senha": "***", "ok": "visivel"},
        )

        try:
            raise ValueError("falha controlada")
        except ValueError:
            logger.exception("Erro controlado: %s", {"token": "mais-um-segredo"})
        lines = stream.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 2)
        error_payload = json_lib.loads(lines[1])
        self.assertIn("ValueError: falha controlada", error_payload["exception"])
        self.assertNotIn("mais-um-segredo", lines[1])


class Onda2APerformanceO1Tests(TestCase):
    """Metas de queries O(1) da Onda 2A (Seção 1.5) comparando N=5 e N=25."""

    def setUp(self):
        self.client = APIClient()
        self.perfil_sindico, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SINDICO, defaults={"nome": "Síndico"},
        )
        self.perfil_conselheiro, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.CONSELHEIRO, defaults={"nome": "Conselheiro"},
        )
        self.condominio = Condominio.objects.create(nome="Perf Condo", endereco="Rua Perf")
        self.unidade = Unidade.objects.create(condominio=self.condominio, identificador="101")
        self.sindico = Usuario.objects.create_user("perf-sindico", password="pw")
        UsuarioCondominio.objects.create(
            usuario=self.sindico, condominio=self.condominio,
            perfil=self.perfil_sindico, ativo=True,
        )
        self.conselheiro = Usuario.objects.create_user("perf-conselheiro", password="pw")
        UsuarioCondominio.objects.create(
            usuario=self.conselheiro, condominio=self.condominio,
            perfil=self.perfil_conselheiro, ativo=True,
        )

    def _contar_queries(self, url, usuario):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.force_authenticate(usuario)
        with CaptureQueriesContext(connection) as capturadas:
            resposta = self.client.get(url)
        self.assertEqual(
            resposta.status_code, status.HTTP_200_OK,
            f"{url} retornou {resposta.status_code}: {getattr(resposta, 'data', None)}",
        )
        return len(capturadas.captured_queries), [q["sql"] for q in capturadas.captured_queries]

    def _assert_o1(self, url, usuario, teto, criar_registros):
        n5, sql5 = self._contar_queries(url, usuario)
        criar_registros(20)
        n25, sql25 = self._contar_queries(url, usuario)
        self.assertLessEqual(n5, teto, f"{url} N=5 usou {n5} queries (teto {teto}): {sql5}")
        self.assertLessEqual(n25, teto, f"{url} N=25 usou {n25} queries (teto {teto}): {sql25}")
        self.assertEqual(n5, n25, f"{url} não é O(1): N=5 -> {n5}, N=25 -> {n25}\nN=5: {sql5}\nN=25: {sql25}")

    def test_condominios_listagem_mantem_queries_constantes(self):
        def criar(quantidade):
            for i in range(quantidade):
                Condominio.objects.create(nome=f"Condomínio Extra {i:02d}", endereco="Rua Perf")

        criar(5)
        self._assert_o1("/api/condominios/", self.sindico, 4, criar)

    def test_unidades_listagem_mantem_queries_constantes_com_moradores(self):
        criados = {"n": 0}

        def criar(quantidade):
            for _ in range(quantidade):
                i = criados["n"]
                criados["n"] += 1
                unidade = Unidade.objects.create(
                    condominio=self.condominio, identificador=f"20{i:02d}",
                )
                pessoa = Pessoa.objects.create(nome=f"Morador Extra {i:02d}")
                VinculoPessoaUnidade.objects.create(
                    pessoa=pessoa, unidade=unidade, data_inicio=date.today(),
                )

        criar(5)
        self._assert_o1("/api/unidades/", self.sindico, 5, criar)

    def test_pessoas_listagem_mantem_queries_constantes_sindico_e_conselheiro(self):
        def criar(quantidade):
            for i in range(quantidade):
                pessoa = Pessoa.objects.create(nome=f"Pessoa Extra {i:02d}")
                VinculoPessoaUnidade.objects.create(
                    pessoa=pessoa, unidade=self.unidade, data_inicio=date.today(),
                )

        criar(5)
        resultado_n5 = {
            rotulo: self._contar_queries("/api/pessoas/", usuario)
            for usuario, rotulo in ((self.sindico, "síndico"), (self.conselheiro, "conselheiro"))
        }
        criar(20)
        resultado_n25 = {
            rotulo: self._contar_queries("/api/pessoas/", usuario)
            for usuario, rotulo in ((self.sindico, "síndico"), (self.conselheiro, "conselheiro"))
        }
        for rotulo in ("síndico", "conselheiro"):
            n5, sql5 = resultado_n5[rotulo]
            n25, sql25 = resultado_n25[rotulo]
            self.assertLessEqual(n5, 7, f"/api/pessoas/ como {rotulo} N=5 usou {n5} queries: {sql5}")
            self.assertLessEqual(n25, 7, f"/api/pessoas/ como {rotulo} N=25 usou {n25} queries: {sql25}")
            self.assertEqual(
                n5, n25,
                f"/api/pessoas/ como {rotulo} não é O(1): N=5 -> {n5}, N=25 -> {n25}\n"
                f"N=5: {sql5}\nN=25: {sql25}",
            )


class Onda2AAuditoriaHelperTests(TestCase):
    """Redação de segredos, normalização e IP do helper core/audit.py (Seção 2.3)."""

    @staticmethod
    def _request(**meta):
        from django.test import RequestFactory

        return RequestFactory().post("/api/teste/", **meta)

    def _registrar(self, request=None, dados_anteriores=None, dados_novos=None):
        from core.audit import registrar_auditoria

        return registrar_auditoria(
            entidade="TesteAuditoria",
            registro_id=1,
            acao="CREATE",
            request=request,
            dados_anteriores=dados_anteriores,
            dados_novos=dados_novos,
        )

    def test_redige_segredos_recursivamente_e_normaliza_decimal_e_data(self):
        request = self._request(HTTP_X_FORWARDED_FOR="203.0.113.7, 10.0.0.1")
        log = self._registrar(
            request=request,
            dados_anteriores={"password": "antiga", "nested": [{"senha": "s1", "ok": 1}]},
            dados_novos={
                "token": "t",
                "secret": "s",
                "refresh": "r",
                "access": "a",
                "valor": Decimal("10.50"),
                "data": date(2026, 1, 2),
                "interno": {"SenhaSmtp": "z", "mantido": "visível"},
            },
        )
        self.assertEqual(log.ip_address, "203.0.113.7")
        self.assertEqual(log.dados_anteriores["password"], "[REDACTED]")
        self.assertEqual(log.dados_anteriores["nested"][0]["senha"], "[REDACTED]")
        self.assertEqual(log.dados_anteriores["nested"][0]["ok"], 1)
        for chave in ("token", "secret", "refresh", "access"):
            self.assertEqual(log.dados_novos[chave], "[REDACTED]", chave)
        self.assertEqual(log.dados_novos["interno"]["SenhaSmtp"], "[REDACTED]")
        self.assertEqual(log.dados_novos["interno"]["mantido"], "visível")
        self.assertEqual(log.dados_novos["valor"], "10.50")
        self.assertEqual(log.dados_novos["data"], "2026-01-02")

    def test_ip_invalido_grava_none(self):
        request = self._request(HTTP_X_FORWARDED_FOR="não-e-um-ip")
        self.assertIsNone(self._registrar(request=request).ip_address)

    def test_usa_remote_addr_quando_sem_forwarded_for(self):
        request = self._request(REMOTE_ADDR="198.51.100.9")
        self.assertEqual(self._registrar(request=request).ip_address, "198.51.100.9")

    def test_sem_request_nao_grava_ip(self):
        self.assertIsNone(self._registrar().ip_address)


class Onda2AAuditoriaViewSetsTests(TestCase):
    """Mutação dos ViewSets administrativos grava AuditLog sem segredos (Seção 2.3)."""

    def setUp(self):
        from financeiro.models import AuditLog

        self.AuditLog = AuditLog
        self.client = APIClient()
        self.perfil_sindico, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.SINDICO, defaults={"nome": "Síndico"},
        )
        self.perfil_condomino, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.CONDOMINO, defaults={"nome": "Condômino"},
        )
        self.condominio = Condominio.objects.create(nome="Audit Condo", endereco="Rua Audit")
        self.pessoa = Pessoa.objects.create(nome="Audit Pessoa", cpf="123.456.789-09")
        self.admin = Usuario.objects.create_superuser("audit-admin", "audit@example.com", "pw")
        self.client.force_authenticate(self.admin)
        self.headers = {"HTTP_X_CONDOMINIO_ID": str(self.condominio.id)}

    def _assert_sem_segredos(self, log):
        import json

        bruto = json.dumps(
            {"anteriores": log.dados_anteriores, "novos": log.dados_novos}, ensure_ascii=False,
        ).lower()
        for proibido in ("password", "senha_smtp"):
            self.assertNotIn(proibido, bruto, f"Segredo {proibido} exposto no AuditLog {log.id}")

    def test_usuario_create_update_e_delete_auditados_sem_password(self):
        resposta = self.client.post(
            "/api/usuarios/",
            {
                "username": "audit-criado",
                "email": "criado@example.com",
                "password": "SenhaForte#2026",
                "condominio_id": self.condominio.id,
                "perfil": "CONDOMINO",
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        usuario_id = resposta.data["id"]
        log = self.AuditLog.objects.get(entidade="Usuario", registro_id=str(usuario_id), acao="CREATE")
        self._assert_sem_segredos(log)

        resposta = self.client.patch(
            f"/api/usuarios/{usuario_id}/", {"password": "OutraSenha#2026"}, format="json", **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        log = self.AuditLog.objects.get(entidade="Usuario", registro_id=str(usuario_id), acao="UPDATE")
        self._assert_sem_segredos(log)

        resposta = self.client.delete(f"/api/usuarios/{usuario_id}/", **self.headers)
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        log = self.AuditLog.objects.get(entidade="Usuario", registro_id=str(usuario_id), acao="DELETE")
        self._assert_sem_segredos(log)

    def test_usuario_condominio_create_auditado(self):
        alvo = Usuario.objects.create_user("audit-vinculo", password="pw")
        resposta = self.client.post(
            "/api/usuarios-condominios/",
            {"usuario": alvo.id, "condominio": self.condominio.id, "perfil": "CONDOMINO"},
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        log = self.AuditLog.objects.get(entidade="UsuarioCondominio", acao="CREATE", registro_id=str(resposta.data["id"]))
        self._assert_sem_segredos(log)

    def test_cargo_condominial_create_auditado(self):
        resposta = self.client.post(
            "/api/cargos-condominiais/",
            {
                "condominio": self.condominio.id,
                "pessoa": self.pessoa.id,
                "cargo": "CONSELHEIRO_FISCAL",
                "data_inicio": date.today().isoformat(),
                "ativo": True,
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        log = self.AuditLog.objects.get(entidade="CargoCondominial", acao="CREATE", registro_id=str(resposta.data["id"]))
        self._assert_sem_segredos(log)

    def test_configuracao_smtp_atual_create_e_update_auditados_sem_senha(self):
        payload = {
            "nome_exibicao_remetente": "Audit SMTP",
            "email_remetente": "smtp@example.com",
            "email_resposta": "resposta@example.com",
            "host": "smtp.example.test",
            "porta": 587,
            "usuario_smtp": "smtp@example.com",
            "senha_smtp": "senha-super-secreta",
            "usar_tls": True,
            "usar_ssl": False,
            "timeout": 15,
            "ativo": True,
        }
        with patch(
            "core.email_utils.socket.getaddrinfo",
            return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 587))],
        ):
            resposta = self.client.post("/api/configuracoes-smtp/atual/", payload, format="json", **self.headers)
            self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
            cfg_id = resposta.data["dados"]["id"]
            log = self.AuditLog.objects.get(entidade="ConfiguracaoSMTP", acao="CREATE", registro_id=str(cfg_id))
            self._assert_sem_segredos(log)

            payload["nome_exibicao_remetente"] = "Audit SMTP Atualizado"
            payload.pop("senha_smtp")
            resposta = self.client.post("/api/configuracoes-smtp/atual/", payload, format="json", **self.headers)
            self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        log = self.AuditLog.objects.filter(entidade="ConfiguracaoSMTP", acao="UPDATE", registro_id=str(cfg_id)).latest("created_at")
        self._assert_sem_segredos(log)


class Onda2AOpenAPIAcessoTests(TestCase):
    """Controle de acesso do schema OpenAPI (Seção 3.1)."""

    def test_schema_exige_autenticacao_e_superuser(self):
        anonimo = APIClient()
        self.assertEqual(anonimo.get("/api/schema/").status_code, status.HTTP_401_UNAUTHORIZED)

        comum = Usuario.objects.create_user("schema-comum", password="pw")
        cliente = APIClient()
        cliente.force_authenticate(comum)
        self.assertEqual(cliente.get("/api/schema/").status_code, status.HTTP_403_FORBIDDEN)

        admin = Usuario.objects.create_superuser("schema-admin", "schema@example.com", "pw")
        cliente.force_authenticate(admin)
        resposta = cliente.get("/api/schema/")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        conteudo = b"".join(resposta.streaming_content) if resposta.streaming else resposta.content
        self.assertIn(b"openapi", conteudo.lower())


class SlidingSessionTests(TestCase):
    """Sessão deslizante de 30 minutos: renovação stateless do access token via header."""

    PASSWORD = "SenhaInicial#2026"

    def setUp(self):
        self.client = APIClient()
        perfil_condomino, _ = Perfil.objects.get_or_create(
            codigo="CONDOMINO",
            defaults={"nome": "Condômino", "descricao": "Perfil padrão morador"},
        )
        self.condominio = Condominio.objects.create(
            nome="Condomínio Sessão Deslizante",
            endereco="Rua da Sessão",
        )
        self.user = Usuario.objects.create_user(
            username="sliding-user",
            email="sliding@example.test",
            password=self.PASSWORD,
        )
        UsuarioCondominio.objects.create(
            usuario=self.user,
            condominio=self.condominio,
            perfil=perfil_condomino,
            ativo=True,
        )

    def _login(self):
        response = self.client.post(
            "/api/token/",
            {"username": self.user.username, "password": self.PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return response.data["access"], response.data["refresh"]

    def _autenticar_bearer(self, access):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    def test_get_me_renova_expiracao_e_preserva_claims(self):
        from datetime import datetime, timezone
        from rest_framework_simplejwt.tokens import AccessToken

        # Simula login ocorrido há 10 minutos: o token original expira em ~20 min.
        with patch(
            "rest_framework_simplejwt.tokens.aware_utcnow",
            return_value=datetime.now(timezone.utc) - timedelta(minutes=10),
        ):
            access, _refresh = self._login()
        self._autenticar_bearer(access)

        response = self.client.get("/api/auth/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        novo = response.headers.get("X-Session-Access-Token")
        self.assertTrue(novo)
        self.assertEqual(response["Cache-Control"], "private, no-store")

        payload_antigo = AccessToken(access)
        payload_novo = AccessToken(novo)
        self.assertGreater(payload_novo["exp"], payload_antigo["exp"])
        for claim in ("user_id", "username", "email", "is_superuser", "perfis", "perfil_principal"):
            self.assertEqual(payload_novo[claim], payload_antigo[claim], claim)
        self.assertEqual(payload_novo["username"], self.user.username)
        self.assertEqual(payload_novo["email"], self.user.email)
        self.assertFalse(payload_novo["is_superuser"])
        self.assertEqual(payload_novo["perfis"], ["CONDOMINO"])
        self.assertEqual(payload_novo["perfil_principal"], "CONDOMINO")

        self._autenticar_bearer(novo)
        reutilizando = self.client.get("/api/auth/me/")
        self.assertEqual(reutilizando.status_code, status.HTTP_200_OK)

    def test_get_me_com_jwt_zero_escritas_e_zero_queries_extras(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
            OutstandingToken,
        )

        access, _refresh = self._login()
        self._autenticar_bearer(access)
        antes = (OutstandingToken.objects.count(), BlacklistedToken.objects.count())

        with CaptureQueriesContext(connection) as primeira:
            r1 = self.client.get("/api/auth/me/")
        with CaptureQueriesContext(connection) as segunda:
            r2 = self.client.get("/api/auth/me/")

        depois = (OutstandingToken.objects.count(), BlacklistedToken.objects.count())
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertIn("X-Session-Access-Token", r1.headers)
        self.assertIn("X-Session-Access-Token", r2.headers)
        self.assertEqual(antes, depois)
        self.assertEqual(len(primeira.captured_queries), len(segunda.captured_queries))
        for contexto in (primeira, segunda):
            sqls = [q["sql"].lower() for q in contexto.captured_queries]
            self.assertFalse(
                any(sql.lstrip().startswith(("insert", "update", "delete")) for sql in sqls),
                sqls,
            )
            self.assertFalse(
                any("token_blacklist" in sql or "outstandingtoken" in sql for sql in sqls),
                sqls,
            )

    def test_tokens_expirados_apos_30_minutos_retornam_401_sem_renovar(self):
        from datetime import datetime, timezone

        access, refresh = self._login()
        self._autenticar_bearer(access)
        futuro = datetime.now(timezone.utc) + timedelta(minutes=31)
        with patch("rest_framework_simplejwt.tokens.aware_utcnow", return_value=futuro):
            me = self.client.get("/api/auth/me/")
            refresh_resp = APIClient().post("/api/token/refresh/", {"refresh": refresh}, format="json")

        self.assertEqual(me.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("X-Session-Access-Token", me.headers)
        self.assertEqual(refresh_resp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("X-Session-Access-Token", refresh_resp.headers)

    def test_logout_invalida_refresh_e_nao_emite_novo_access(self):
        access, refresh = self._login()
        self._autenticar_bearer(access)

        response = self.client.post("/api/auth/logout/", {"refresh": refresh}, format="json")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertNotIn("X-Session-Access-Token", response.headers)

        self.client.credentials()
        refresh_resp = self.client.post("/api/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(refresh_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_endpoint_publico_e_usuario_inativo_nao_recebem_token(self):
        publico = APIClient().get("/api/health/")
        self.assertEqual(publico.status_code, status.HTTP_200_OK)
        self.assertNotIn("X-Session-Access-Token", publico.headers)

        access, _refresh = self._login()
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self._autenticar_bearer(access)
        inativo = self.client.get("/api/auth/me/")
        self.assertEqual(inativo.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("X-Session-Access-Token", inativo.headers)

    def test_configuracao_padrao_de_30_minutos_e_header_exposto_no_cors(self):
        from rest_framework_simplejwt.settings import api_settings

        self.assertIn("X-Session-Access-Token", settings.CORS_EXPOSE_HEADERS)
        self.assertIn("X-Active-Database", settings.CORS_EXPOSE_HEADERS)
        esperado = timedelta(minutes=30)
        self.assertEqual(api_settings.ACCESS_TOKEN_LIFETIME, esperado)
        self.assertEqual(api_settings.REFRESH_TOKEN_LIFETIME, esperado)
        self.assertEqual(settings.SESSION_IDLE_MINUTES, 30)
        self.assertEqual(settings.JWT_ACCESS_MINUTES, 30)
        self.assertEqual(settings.JWT_REFRESH_MINUTES, 30)

    def test_usuario_desativado_durante_view_nao_recebe_novo_token(self):
        from rest_framework.response import Response
        from core.views.auth import CurrentUserView

        access, _refresh = self._login()
        self._autenticar_bearer(access)

        def desativar_e_responder(_view, request):
            request.user.is_active = False
            request.user.save(update_fields=["is_active"])
            return Response({"ok": True}, status=status.HTTP_200_OK)

        with patch.object(CurrentUserView, "get", new=desativar_e_responder):
            response = self.client.get("/api/auth/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("X-Session-Access-Token", response.headers)

    def test_rotas_publicas_de_auth_com_bearer_nao_recebem_novo_token(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.test import override_settings
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        access, _refresh = self._login()
        self._autenticar_bearer(access)

        # 1. /api/auth/password-reset/ (200 OK genérico com Bearer válido)
        reset_resp = self.client.post(
            "/api/auth/password-reset/",
            {"cpf": "00000000000"},
            format="json",
        )
        self.assertEqual(reset_resp.status_code, status.HTTP_200_OK)
        self.assertNotIn("X-Session-Access-Token", reset_resp.headers)

        # 2. /api/auth/password-reset-confirm/ (200 OK na validação de link com Bearer válido)
        self.user.refresh_from_db()
        uidb64 = urlsafe_base64_encode(force_bytes(self.user.pk))
        reset_token = default_token_generator.make_token(self.user)
        confirm_resp = self.client.get(
            f"/api/auth/password-reset-confirm/?uid={uidb64}&token={reset_token}"
        )
        self.assertEqual(confirm_resp.status_code, status.HTTP_200_OK, confirm_resp.data)
        self.assertNotIn("X-Session-Access-Token", confirm_resp.headers)

        # 3. /api/auth/register-condomino/ (201 Created com Bearer válido)
        Pessoa.objects.create(
            nome="Morador Registro Publico",
            cpf="321.654.987-01",
            email="registro@example.test",
        )
        with override_settings(ALLOW_FIRST_ACCESS_REGISTRATION=True):
            register_resp = self.client.post(
                "/api/auth/register-condomino/",
                {"cpf": "321.654.987-01", "password": self.PASSWORD},
                format="json",
            )
        self.assertEqual(register_resp.status_code, status.HTTP_201_CREATED, register_resp.data)
        self.assertNotIn("X-Session-Access-Token", register_resp.headers)

    def test_cache_control_publico_recebe_private_e_no_store_ao_renovar_token(self):
        from django.http import HttpResponse
        from django.test import RequestFactory
        from rest_framework_simplejwt.tokens import AccessToken
        from core.middleware import SlidingSessionMiddleware

        access, _refresh = self._login()
        validated_token = AccessToken(access)
        request = RequestFactory().get("/api/auth/me/")

        def view_com_cache_publico(req):
            req._sliding_jwt_token = validated_token
            req._sliding_jwt_user = self.user
            resp = HttpResponse("ok", status=200)
            resp["Cache-Control"] = "public, max-age=60"
            return resp

        response = SlidingSessionMiddleware(view_com_cache_publico)(request)

        self.assertIn("X-Session-Access-Token", response)
        diretivas = {d.strip().lower() for d in response["Cache-Control"].split(",")}
        self.assertIn("private", diretivas)
        self.assertIn("no-store", diretivas)
        self.assertNotIn("public", diretivas)


