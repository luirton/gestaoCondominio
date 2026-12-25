import io
from decimal import Decimal
from datetime import date
from unittest.mock import patch
from rest_framework.test import APIClient
from rest_framework import status
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from core.models import Condominio, Unidade, Pessoa, VinculoPessoaUnidade, CargoCondominial, Perfil, UsuarioCondominio
from financeiro.models import (
    ContaBancaria,
    PeriodoPrestacao,
    PeriodoSaldoConta,
    ReceitaCota,
    ReceitaExtra,
    Despesa,
    SaldoPeriodo,
    ParametroCobranca,
    AcordoDescontoCota,
)
from financeiro.services import (
    calcular_totais_periodo,
    fechar_periodo_prestacao,
    gerar_cotas_iniciais,
    exportar_relatorio_pdf,
    exportar_relatorio_excel,
)
from financeiro.exceptions import ConflitoEstadoFinanceiroError

Usuario = get_user_model()


class FinanceiroCalculosTestCase(TestCase):
    def setUp(self):
        self.condominio = Condominio.objects.create(
            nome="CONDOMÍNIO HORTÊNCIAS III",
            cnpj="06.275.266/0001-23",
            endereco="Rua Manuel Teixeira de Melo",
            numero="827",
            cidade="Fortaleza",
            uf="CE"
        )
        self.unidade1 = Unidade.objects.create(
            condominio=self.condominio,
            identificador="Casa 01",
            bloco_torre="1"
        )
        self.unidade2 = Unidade.objects.create(
            condominio=self.condominio,
            identificador="Casa 02",
            bloco_torre="1"
        )

        self.periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 9, 7),
            mes_referencia_rotulo="SETEMBRO/2026",
            data_vencimento=date(2026, 10, 5),
            mes_prox_vencimento="OUTUBRO",
            data_prox_vencimento=date(2026, 11, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
            cota_extra=Decimal("50.00"),
            saldo_anterior_cc=Decimal("500.00"),
            saldo_anterior_aplicacao=Decimal("1000.00"),
            saldo_anterior_porquinho=Decimal("200.00"),
            total_saldo_bancario=Decimal("2080.00"),
        )

    def test_gerar_cotas_automaticas(self):
        criadas = gerar_cotas_iniciais(self.periodo)
        self.assertEqual(criadas, 2)
        self.assertEqual(self.periodo.cotas.count(), 2)

    def test_calculo_receitas_despesas_e_saldo(self):
        # Cria cotas
        ReceitaCota.objects.create(
            periodo=self.periodo,
            unidade=self.unidade1,
            mes_referencia=date(2026, 9, 7),
            data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("380.00"),
            data_pagamento=date(2026, 10, 5),
            cota=Decimal("380.00"),
            valor_pago=Decimal("380.00"),
        )
        # Cota com juros
        ReceitaCota.objects.create(
            periodo=self.periodo,
            unidade=self.unidade2,
            mes_referencia=date(2026, 9, 7),
            data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("380.00"),
            data_pagamento=date(2026, 10, 6),
            cota=Decimal("380.00"),
            valor_pago=Decimal("390.00"),
            juros_multa=Decimal("10.00"),
        )
        # Receita extra
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA,
            descricao="Aluguel de vaga 01",
            valor=Decimal("100.00"),
            data=date(2026, 10, 5),
        )

        # Despesas Fixas e Variáveis
        Despesa.objects.create(
            periodo=self.periodo,
            tipo=Despesa.TipoDespesa.FIXA,
            categoria=Despesa.CategoriaDespesa.SALARIO,
            descricao="Salário Zelador",
            valor=Decimal("400.00"),
            data_pagamento=date(2026, 10, 5),
        )
        Despesa.objects.create(
            periodo=self.periodo,
            tipo=Despesa.TipoDespesa.VARIAVEL,
            categoria=Despesa.CategoriaDespesa.MATERIAL_LIMPEZA,
            descricao="Sacos de Lixo",
            valor=Decimal("80.00"),
            data_pagamento=date(2026, 10, 10),
        )

        totais = calcular_totais_periodo(self.periodo)

        # Asserções
        # Cotas regulares: 380 + 380 = 760.00
        self.assertEqual(totais["total_cotas_regulares"], Decimal("760.00"))
        # Extra: 100.00
        self.assertEqual(totais["total_receitas_extras"], Decimal("100.00"))
        # Total receitas = 860.00
        self.assertEqual(totais["total_receitas"], Decimal("860.00"))
        # Despesas Fixas = 400.00, Variáveis = 80.00, Total = 480.00
        self.assertEqual(totais["total_despesas_fixas"], Decimal("400.00"))
        self.assertEqual(totais["total_despesas_variaveis"], Decimal("80.00"))
        self.assertEqual(totais["total_despesas"], Decimal("480.00"))
        # Saldo anterior total = 500 + 1000 + 200 = 1700.00
        self.assertEqual(totais["saldo_anterior_total"], Decimal("1700.00"))
        # Subtotal = 1700 + 860 = 2560.00
        self.assertEqual(totais["subtotal"], Decimal("2560.00"))
        # Saldo Mês = 2560 - 480 = 2080.00
        self.assertEqual(totais["saldo_mes"], Decimal("2080.00"))
        # Diferença com saldo bancário (2080.00) = 0.00 (mensagem observacao_diferenca desabilitada)
        self.assertEqual(totais["diferenca_saldo"], Decimal("0.00"))
        self.assertEqual(totais["diferenca_em_cotas"], Decimal("0.00"))
        self.assertEqual(totais["observacao_diferenca"], "")

    def test_fechamento_congelado_e_snapshot(self):
        usuario = Usuario.objects.create_user(username="sindico_teste", password="123")
        totais = fechar_periodo_prestacao(self.periodo, usuario)

        self.assertEqual(self.periodo.status, PeriodoPrestacao.StatusPeriodo.FECHADO)
        snapshot = SaldoPeriodo.objects.get(periodo=self.periodo)
        self.assertEqual(snapshot.saldo_anterior_total, totais["saldo_anterior_total"])
        self.assertEqual(snapshot.fechado_por, usuario)

        # Não deve permitir fechar novamente um período fechado
        with self.assertRaises(ConflitoEstadoFinanceiroError):
            fechar_periodo_prestacao(self.periodo, usuario)

    def test_exportacao_pdf_e_excel(self):
        pdf_buf = exportar_relatorio_pdf(self.periodo)
        self.assertGreater(len(pdf_buf.getvalue()), 1000)

        excel_buf = exportar_relatorio_excel(self.periodo)
        self.assertGreater(len(excel_buf.getvalue()), 1000)

    def test_validacao_valores_negativos(self):
        despesa_invalida = Despesa(
            periodo=self.periodo,
            tipo=Despesa.TipoDespesa.FIXA,
            categoria=Despesa.CategoriaDespesa.OUTRO,
            descricao="Negativa",
            valor=Decimal("-50.00"),
            data_pagamento=date(2026, 10, 5)
        )
        with self.assertRaises(ValidationError):
            despesa_invalida.clean()

    def test_isencao_mandato_sindico_na_geracao_de_cotas(self):
        # 1. Cria pessoa e vinculo de responsavel com a unidade 1
        sindico_pessoa = Pessoa.objects.create(
            nome="Síndico Isento de Teste",
            cpf="111.222.333-44",
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=sindico_pessoa,
            unidade=self.unidade1,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date(2026, 1, 1),
            responsavel=True,
        )
        # 2. Cria mandato de sindico com isenção
        CargoCondominial.objects.create(
            condominio=self.condominio,
            pessoa=sindico_pessoa,
            cargo=CargoCondominial.TipoCargo.SINDICO,
            data_inicio=date(2026, 1, 1),
            ativo=True,
            isento_condominio=True,
        )

        # 3. Gera cotas para o período
        gerar_cotas_iniciais(self.periodo)

        cota_unid1 = ReceitaCota.objects.get(periodo=self.periodo, unidade=self.unidade1)
        cota_unid2 = ReceitaCota.objects.get(periodo=self.periodo, unidade=self.unidade2)

        # Unidade 1 deve nascer como ISENTO
        self.assertTrue(cota_unid1.isento)
        self.assertEqual(cota_unid1.status, ReceitaCota.StatusCota.ISENTO)
        self.assertEqual(cota_unid1.cota, Decimal("0.00"))

        # Unidade 2 permanece regular pendente
        self.assertFalse(cota_unid2.isento)
        self.assertEqual(cota_unid2.status, ReceitaCota.StatusCota.PENDENTE)

        # Totais: cota isenta não entra em receitas
        totais = calcular_totais_periodo(self.periodo)
        self.assertEqual(totais["total_cotas_regulares"], Decimal("0.00"))

    def test_saldos_contas_mestre_detalhe(self):
        conta1 = ContaBancaria.objects.create(
            condominio=self.condominio,
            banco_nome="Banco Inter",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE,
            descricao="Inter CC",
            ordem=1
        )
        conta2 = ContaBancaria.objects.create(
            condominio=self.condominio,
            banco_nome="Caixa",
            tipo_conta=ContaBancaria.TipoConta.POUPANCA,
            descricao="Poupança Reserva",
            ordem=2
        )

        PeriodoSaldoConta.objects.create(
            periodo=self.periodo,
            conta=conta1,
            saldo_anterior=Decimal("300.00"),
            saldo_final=Decimal("700.00")
        )
        PeriodoSaldoConta.objects.create(
            periodo=self.periodo,
            conta=conta2,
            saldo_anterior=Decimal("200.00"),
            saldo_final=Decimal("500.00")
        )

        totais = calcular_totais_periodo(self.periodo)
        self.assertEqual(totais["saldo_anterior_total"], Decimal("500.00"))
        self.assertEqual(totais["total_saldo_bancario"], Decimal("1200.00"))

    def test_serializer_criar_periodo_com_saldos_contas_e_zeros(self):
        from financeiro.serializers import PeriodoPrestacaoSerializer
        conta = ContaBancaria.objects.create(
            condominio=self.condominio,
            banco_nome="Banco Inter",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE,
            descricao="Inter CC Teste",
        )
        data = {
            "condominio": self.condominio.id,
            "mes_referencia": "2026-11-30",
            "mes_referencia_rotulo": "NOVEMBRO/2026",
            "data_vencimento": "2026-12-05",
            "data_inicio_prestacao": "2026-11-01",
            "data_fim_prestacao": "2026-11-30",
            "valor_cota_padrao": "380.00",
            "cota_extra": "50.00",
            "saldos_contas": [
                {
                    "conta": conta.id,
                    "saldo_anterior": 0,
                    "saldo_final": 0,
                }
            ]
        }
        serializer = PeriodoPrestacaoSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        periodo = serializer.save()
        self.assertEqual(periodo.saldos_contas.count(), 1)
        saldo_conta = periodo.saldos_contas.first()
        self.assertEqual(saldo_conta.saldo_anterior, Decimal("0.00"))
        self.assertEqual(saldo_conta.saldo_final, Decimal("0.00"))


class Onda0FinanceiroRBACAtomicityTests(TestCase):
    def setUp(self):
        self.condo = Condominio.objects.create(nome="Tenant A", endereco="Rua A")
        self.outro = Condominio.objects.create(nome="Tenant B", endereco="Rua B")
        self.unidade = Unidade.objects.create(condominio=self.condo, identificador="A-1")
        self.unidade_outro = Unidade.objects.create(condominio=self.outro, identificador="B-1")
        self.admin = Usuario.objects.create_superuser("onda0-fin-admin", "a@example.com", "pw")
        self.manager = Usuario.objects.create_user("onda0-fin-manager", password="pw")
        sindico, _ = Perfil.objects.get_or_create(codigo="SINDICO", defaults={"nome": "Síndico"})
        conselho, _ = Perfil.objects.get_or_create(codigo="CONSELHEIRO", defaults={"nome": "Conselheiro"})
        morador, _ = Perfil.objects.get_or_create(codigo="CONDOMINO", defaults={"nome": "Condômino"})
        UsuarioCondominio.objects.create(usuario=self.manager, condominio=self.condo, perfil=sindico)
        self.conselheiro = Usuario.objects.create_user("onda0-conselho", password="pw")
        UsuarioCondominio.objects.create(usuario=self.conselheiro, condominio=self.condo, perfil=conselho)
        self.morador = Usuario.objects.create_user("onda0-residente", password="pw")
        self.pessoa = Pessoa.objects.create(nome="Residente", cpf="98765432100")
        self.morador.pessoa = self.pessoa
        self.morador.save(update_fields=["pessoa"])
        UsuarioCondominio.objects.create(usuario=self.morador, condominio=self.condo, perfil=morador)
        VinculoPessoaUnidade.objects.create(pessoa=self.pessoa, unidade=self.unidade, tipo="MORADOR", data_inicio=date.today(), responsavel=True)
        self.periodo = PeriodoPrestacao.objects.create(
            condominio=self.condo, mes_referencia=date(2026, 10, 1), mes_referencia_rotulo="OUT/2026",
            data_vencimento=date(2026, 10, 5), data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31), valor_cota_padrao=Decimal("100.00"),
        )
        self.cota = ReceitaCota.objects.create(
            periodo=self.periodo, unidade=self.unidade, mes_referencia=date(2026, 10, 1),
            data_vencimento=date(2026, 10, 5), valor_titulo=Decimal("100.00"),
        )

    def client_as(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def test_saldos_periodo_anterior_rejeita_tenant_arbitrario(self):
        response = self.client_as(self.manager).get(
            "/api/financeiro/periodos/saldos-periodo-anterior/",
            {"condominio": self.outro.id, "mes_referencia": "2026-11-01"},
            HTTP_X_CONDOMINIO_ID=str(self.condo.id),
        )
        self.assertIn(response.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND))

    def test_conselheiro_pode_ler_parametro_atual_sem_gravar_mas_nao_escrever(self):
        client = self.client_as(self.conselheiro)
        url = f"/api/financeiro/parametros-cobranca/atual/?condominio={self.condo.id}"
        response = client.get(url, HTTP_X_CONDOMINIO_ID=str(self.condo.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(ParametroCobranca.objects.filter(condominio=self.condo).exists())
        response = client.post(url, {"valor_multa": "20.00"}, format="json", HTTP_X_CONDOMINIO_ID=str(self.condo.id))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(ParametroCobranca.objects.filter(condominio=self.condo).exists())

    def test_morador_so_consulta_inadimplencia_e_nada_consta_da_propria_unidade(self):
        client = self.client_as(self.morador)
        own = client.get(f"/api/financeiro/inadimplencia/unidade/{self.unidade.id}/")
        other = client.get(f"/api/financeiro/inadimplencia/unidade/{self.unidade_outro.id}/")
        self.assertEqual(own.status_code, status.HTTP_200_OK)
        self.assertEqual(other.status_code, status.HTTP_403_FORBIDDEN)
        self.cota.status = ReceitaCota.StatusCota.PAGO
        self.cota.data_pagamento = date.today()
        self.cota.valor_pago = self.cota.valor_titulo
        self.cota.save()
        own_certificate = client.post("/api/financeiro/nada-consta/emitir/", {"unidade_id": self.unidade.id}, format="json")
        other_certificate = client.post("/api/financeiro/nada-consta/emitir/", {"unidade_id": self.unidade_outro.id}, format="json")
        self.assertIn(own_certificate.status_code, (status.HTTP_200_OK, status.HTTP_201_CREATED))
        self.assertEqual(other_certificate.status_code, status.HTTP_403_FORBIDDEN)

    def test_baixa_em_lote_reverte_cota_valida_se_outra_ja_foi_paga(self):
        paid_unit = Unidade.objects.create(condominio=self.condo, identificador="A-2")
        paid = ReceitaCota.objects.create(
            periodo=self.periodo, unidade=paid_unit, mes_referencia=date(2026, 10, 1),
            data_vencimento=date(2026, 10, 5), valor_titulo=Decimal("100.00"),
            status=ReceitaCota.StatusCota.PAGO, data_pagamento=date.today(), valor_pago=Decimal("100.00"),
        )
        client = self.client_as(self.admin)
        response = client.post(
            "/api/financeiro/cotas/dar-baixa-atrasadas-lote/",
            {"cota_ids": [self.cota.id, paid.id], "data_pagamento": date.today().isoformat()},
            format="json", HTTP_X_CONDOMINIO_ID=str(self.condo.id),
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.cota.refresh_from_db()
        self.assertNotEqual(self.cota.status, ReceitaCota.StatusCota.PAGO)
        self.assertFalse(ReceitaExtra.objects.filter(periodo=self.periodo).exists())

    def test_segundo_fechamento_de_periodo_retorna_409(self):
        client = self.client_as(self.admin)
        url = f"/api/financeiro/periodos/{self.periodo.id}/fechar/"
        first = client.post(url, {}, format="json", HTTP_X_CONDOMINIO_ID=str(self.condo.id))
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        second = client.post(url, {}, format="json", HTTP_X_CONDOMINIO_ID=str(self.condo.id))
        self.assertEqual(second.status_code, status.HTTP_409_CONFLICT)


class BaixaCotasAtrasadasTestCase(TestCase):
    def setUp(self):
        self.condominio = Condominio.objects.create(
            nome="CONDOMÍNIO HORTÊNCIAS III",
            cnpj="06.275.266/0001-23",
            cidade="Fortaleza",
            uf="CE"
        )
        self.unidade = Unidade.objects.create(
            condominio=self.condominio,
            identificador="Casa 10",
        )
        self.sindico_user = Usuario.objects.create_superuser(
            username="sindico_teste",
            email="sindico@teste.com",
            password="senha_segura"
        )

        # Período histórico FECHADO (Janeiro/2026)
        self.periodo_fechado = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 1, 1),
            mes_referencia_rotulo="JANEIRO/2026",
            data_vencimento=date(2026, 1, 5),
            data_inicio_prestacao=date(2026, 1, 1),
            data_fim_prestacao=date(2026, 1, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.FECHADO
        )

        # Cota em atraso no período fechado
        self.cota_atrasada = ReceitaCota.objects.create(
            periodo=self.periodo_fechado,
            unidade=self.unidade,
            mes_referencia=date(2026, 1, 1),
            data_vencimento=date(2026, 1, 5),
            valor_titulo=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PENDENTE
        )

        # Período ABERTO atual (Novembro/2026)
        self.periodo_aberto = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 11, 1),
            mes_referencia_rotulo="NOVEMBRO/2026",
            data_vencimento=date(2026, 11, 5),
            data_inicio_prestacao=date(2026, 11, 1),
            data_fim_prestacao=date(2026, 11, 30),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.ABERTO
        )

    def test_baixa_cota_periodo_fechado_gera_receita_extra_no_aberto(self):
        from financeiro.cobranca_services import executar_baixa_cota_atrasada

        res = executar_baixa_cota_atrasada(
            cota=self.cota_atrasada,
            data_pagamento=date(2026, 11, 14),
            valor_pago=Decimal("415.00"),
            cota_val=Decimal("380.00"),
            juros_multa_val=Decimal("35.00"),
            observacao="Pago via PIX com juros",
            usuario=self.sindico_user
        )

        self.cota_atrasada.refresh_from_db()
        self.assertEqual(self.cota_atrasada.status, ReceitaCota.StatusCota.PAGO)
        self.assertEqual(self.cota_atrasada.data_pagamento, date(2026, 11, 14))
        self.assertEqual(self.cota_atrasada.valor_pago, Decimal("415.00"))

        # Verifica se gerou as ReceitasExtras no período aberto
        extras = ReceitaExtra.objects.filter(periodo=self.periodo_aberto)
        self.assertEqual(extras.count(), 2)

        extra_principal = extras.get(tipo=ReceitaExtra.TipoReceitaExtra.COTA_ATRASADA)
        self.assertEqual(extra_principal.valor, Decimal("380.00"))
        self.assertIn("10", extra_principal.descricao)

        extra_encargos = extras.get(tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA)
        self.assertEqual(extra_encargos.valor, Decimal("35.00"))

    def test_baixa_cota_periodo_publicado_gera_receita_no_mes_do_pagamento(self):
        from financeiro.cobranca_services import executar_baixa_cota_atrasada

        periodo_publicado = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 10, 1),
            mes_referencia_rotulo="OUTUBRO/2026",
            data_vencimento=date(2026, 10, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.PUBLICADO
        )

        cota_publicada = ReceitaCota.objects.create(
            periodo=periodo_publicado,
            unidade=self.unidade,
            mes_referencia=date(2026, 10, 1),
            data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PENDENTE
        )

        # Baixa realizada com data de pagamento em Novembro/2026
        res = executar_baixa_cota_atrasada(
            cota=cota_publicada,
            data_pagamento=date(2026, 11, 14),
            valor_pago=Decimal("398.21"),
            cota_val=Decimal("380.00"),
            juros_multa_val=Decimal("18.21"),
            usuario=self.sindico_user
        )

        self.assertEqual(res["periodo_destino_id"], self.periodo_aberto.id)
        extras_nov = ReceitaExtra.objects.filter(periodo=self.periodo_aberto, unidade=self.unidade)
        self.assertTrue(extras_nov.filter(tipo=ReceitaExtra.TipoReceitaExtra.COTA_ATRASADA, valor=Decimal("380.00")).exists())
        self.assertTrue(extras_nov.filter(tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA, valor=Decimal("18.21")).exists())

    def test_api_dar_baixa_atrasada_endpoint(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.sindico_user)

        url = f"/api/financeiro/cotas/{self.cota_atrasada.id}/dar-baixa-atrasada/"
        payload = {
            "data_pagamento": "2026-11-14",
            "valor_pago": "400.00",
            "cota": "380.00",
            "juros_multa": "20.00",
            "observacao": "Acordo amigável"
        }

        resp = client.post(url, data=payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["receitas_extras_geradas"], 2)

        self.cota_atrasada.refresh_from_db()
        self.assertEqual(self.cota_atrasada.status, ReceitaCota.StatusCota.PAGO)
        self.assertIn("Acordo amigável", self.cota_atrasada.observacao)

    def test_api_dar_baixa_atrasada_lote_endpoint(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.sindico_user)

        # Período histórico FECHADO 2 (Fevereiro/2026)
        periodo_fechado_2 = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 2, 1),
            mes_referencia_rotulo="FEVEREIRO/2026",
            data_vencimento=date(2026, 2, 5),
            data_inicio_prestacao=date(2026, 2, 1),
            data_fim_prestacao=date(2026, 2, 28),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.FECHADO
        )

        cota2 = ReceitaCota.objects.create(
            periodo=periodo_fechado_2,
            unidade=self.unidade,
            mes_referencia=date(2026, 2, 1),
            data_vencimento=date(2026, 2, 5),
            valor_titulo=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PENDENTE
        )

        url = "/api/financeiro/cotas/dar-baixa-atrasadas-lote/"
        payload = {
            "cota_ids": [self.cota_atrasada.id, cota2.id],
            "data_pagamento": "2026-11-14",
            "observacao": "Baixa em lote de 2 cotas"
        }

        resp = client.post(url, data=payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["cotas_ids"]), 2)

        self.cota_atrasada.refresh_from_db()
        cota2.refresh_from_db()
        self.assertEqual(self.cota_atrasada.status, ReceitaCota.StatusCota.PAGO)
        self.assertEqual(cota2.status, ReceitaCota.StatusCota.PAGO)

    def test_geracao_pdfs_inadimplencia_e_nada_consta(self):
        from financeiro.cobranca_services import obter_extrato_inadimplencia_unidade
        from financeiro.pdf_services import (
            gerar_pdf_aviso_debito,
            gerar_pdf_nada_consta,
            gerar_pdf_nada_consta_lista,
            OBS_PADRAO_PRAZO,
            OBS_PADRAO_PROTESTO,
            OBS_PADRAO_AJUIZAMENTO,
        )
        from financeiro.models import CertidaoNadaConsta

        extrato = obter_extrato_inadimplencia_unidade(self.unidade, data_corte=date(2026, 11, 14))
        self.assertEqual(extrato["parametro"]["prazo_negociacao_info"], OBS_PADRAO_PRAZO)
        self.assertEqual(extrato["parametro"]["aviso_protesto_info"], OBS_PADRAO_PROTESTO)
        self.assertEqual(extrato["parametro"]["aviso_ajuizamento_info"], OBS_PADRAO_AJUIZAMENTO)

        pdf_aviso = gerar_pdf_aviso_debito(extrato)
        self.assertTrue(pdf_aviso.startswith(b"%PDF"))
        self.assertGreater(len(pdf_aviso), 1500)

        certidao = CertidaoNadaConsta.objects.create(
            condominio=self.condominio,
            unidade=self.unidade,
            solicitante=self.sindico_user,
            codigo_autenticacao="NC-CASA10-20261114-ABCDEF",
            data_validade=date(2026, 11, 30),
            proprietario_nome="Morador Teste",
            proprietario_cpf="123.456.789-00",
            sindico_nome="Síndico Teste",
            sindico_cpf="111.222.333-44",
            sindico_endereco="Rua Teste, 100",
            ultima_cota_referencia="OUTUBRO/2026",
            ultima_cota_vencimento=date(2026, 10, 5),
        )
        pdf_nc = gerar_pdf_nada_consta(certidao)
        self.assertTrue(pdf_nc.startswith(b"%PDF"))
        self.assertGreater(len(pdf_nc), 1500)

        pdf_nc_lista = gerar_pdf_nada_consta_lista([certidao])
        self.assertTrue(pdf_nc_lista.startswith(b"%PDF"))
        self.assertGreater(len(pdf_nc_lista), 1500)

    def test_envio_avisos_cobranca_lote_e_pdf_lote(self):
        from django.core import mail
        from rest_framework.test import APIClient
        from financeiro.models import HistoricoNotificacaoCobranca

        # Unidade 1 (self.unidade = Casa 10) com morador que possui e-mail
        p1 = Pessoa.objects.create(nome="Ana Proprietária", cpf="222.333.444-55", email="ana@teste.com")
        VinculoPessoaUnidade.objects.create(
            pessoa=p1,
            unidade=self.unidade,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date(2025, 1, 1),
            responsavel=True,
        )

        # Unidade 2 (Casa 11) inadimplente, porém SEM e-mail cadastrado
        u2 = Unidade.objects.create(condominio=self.condominio, identificador="Casa 11")
        p2 = Pessoa.objects.create(nome="Bruno Sem Email", cpf="333.444.555-66", email="")
        VinculoPessoaUnidade.objects.create(
            pessoa=p2,
            unidade=u2,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date(2025, 1, 1),
            responsavel=True,
        )
        ReceitaCota.objects.create(
            periodo=self.periodo_fechado,
            unidade=u2,
            mes_referencia=date(2026, 1, 1),
            data_vencimento=date(2026, 1, 5),
            valor_titulo=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PENDENTE,
        )

        client = APIClient()
        client.force_authenticate(user=self.sindico_user)

        # 1. Testa geração do PDF único com todos os avisos em lote (inclui as 2 unidades)
        resp_pdf = client.get(
            "/api/financeiro/inadimplencia/avisos-lote/pdf/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertTrue(resp_pdf.content.startswith(b"%PDF"))

        # 2. Testa disparo de todos os avisos por e-mail de uma só vez
        mail.outbox.clear()
        resp_lote = client.post(
            "/api/financeiro/inadimplencia/enviar-emails-lote/",
            data={
                "assunto": "[{condominio}] Cobrança - {unidade}",
                "mensagem": "Olá {nome}, sua unidade {unidade} possui {qtd_titulos} título(s) totalizando {valor_total}.",
            },
            format="json",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_lote.status_code, 200)
        self.assertEqual(resp_lote.data["enviados"], 1)
        self.assertEqual(resp_lote.data["sem_email"], 1)
        self.assertEqual(resp_lote.data["falhas"], 0)

        self.assertEqual(len(mail.outbox), 1)
        msg_enviada = mail.outbox[0]
        self.assertEqual(msg_enviada.to, ["ana@teste.com"])
        self.assertIn("CASA 10", msg_enviada.subject.upper())
        self.assertIn("Ana Proprietária", msg_enviada.body)
        self.assertEqual(len(msg_enviada.attachments), 1)
        self.assertEqual(HistoricoNotificacaoCobranca.objects.filter(condominio=self.condominio).count(), 1)

    def test_envio_boletos_agrupado_multi_unidades_com_avisos_separados(self):
        import json
        from django.core import mail
        from django.core.files.uploadedfile import SimpleUploadedFile
        from rest_framework.test import APIClient
        from financeiro.boleto_services import extrair_numero_arquivo_boleto, formatar_lista_unidades_pt

        # Valida extração do número inicial do arquivo PDF
        self.assertEqual(extrair_numero_arquivo_boleto("42_LUIRTON_JADSON_ALMEIDA_GURGEL.pdf"), 42)
        self.assertEqual(extrair_numero_arquivo_boleto("01_NOME_MORADOR.pdf"), 1)
        self.assertEqual(extrair_numero_arquivo_boleto("1 - NOME_MORADOR.pdf"), 1)
        self.assertEqual(formatar_lista_unidades_pt(["CASA 04", "CASA 07"]), "CASA 04 E CASA 07")

        # Proprietário 1 com DUAS unidades (CASA 04 e CASA 07), ambas com cota em atraso
        casa04 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 04")
        casa07 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 07")
        prop_multi = Pessoa.objects.create(nome="Luirton Gurgel", cpf="444.555.666-77", email="luirton@teste.com")
        for u_obj in (casa04, casa07):
            VinculoPessoaUnidade.objects.create(
                pessoa=prop_multi,
                unidade=u_obj,
                tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
                data_inicio=date(2025, 1, 1),
                responsavel=True,
            )
            ReceitaCota.objects.create(
                periodo=self.periodo_fechado,
                unidade=u_obj,
                mes_referencia=date(2026, 1, 1),
                data_vencimento=date(2026, 1, 5),
                valor_titulo=Decimal("380.00"),
                status=ReceitaCota.StatusCota.PENDENTE,
            )

        # Proprietário 2 com UMA unidade 100% EM DIA (CASA 42)
        casa42 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 42")
        prop_dia = Pessoa.objects.create(nome="Morador Adimplente", cpf="777.888.999-00", email="emdia@teste.com")
        VinculoPessoaUnidade.objects.create(
            pessoa=prop_dia,
            unidade=casa42,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date(2025, 1, 1),
            responsavel=True,
        )

        client = APIClient()
        client.force_authenticate(user=self.sindico_user)

        # 1. Endpoint de destinatários deve agrupar CASA 04 e CASA 07 no mesmo grupo
        resp_dest = client.get(
            "/api/financeiro/boletos/destinatarios/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_dest.status_code, 200)
        grupos = {g["grupo_id"]: g for g in resp_dest.data["destinatarios"]}
        grupo_multi = grupos[f"pessoa_{prop_multi.id}"]
        self.assertEqual(grupo_multi["unidades_rotulo"], "CASA 04 E CASA 07")
        self.assertTrue(grupo_multi["possui_inadimplencia"])
        self.assertEqual(grupo_multi["qtd_unidades_inadimplentes"], 2)

        # 2. Disparo em lote com boletos + avisos separados para cada unidade inadimplente
        mail.outbox.clear()
        payload = {
            "mes_referencia": "SETEMBRO/2026",
            "data_vencimento": "05/10/2026",
            "anexar_inadimplencia": True,
            "itens": [
                {
                    "grupo_id": f"pessoa_{prop_multi.id}",
                    "nome": prop_multi.nome,
                    "email": prop_multi.email,
                    "unidades_ids": [casa04.id, casa07.id],
                    "anexar_inadimplencia": True,
                },
                {
                    "grupo_id": f"pessoa_{prop_dia.id}",
                    "nome": prop_dia.nome,
                    "email": prop_dia.email,
                    "unidades_ids": [casa42.id],
                    "anexar_inadimplencia": True,
                },
            ],
        }
        data_multipart = {
            "payload": json.dumps(payload),
            f"boleto_unidade_{casa04.id}": SimpleUploadedFile("04_LUIRTON.pdf", b"%PDF-1.4 boleto04", content_type="application/pdf"),
            f"boleto_unidade_{casa07.id}": SimpleUploadedFile("07_LUIRTON.pdf", b"%PDF-1.4 boleto07", content_type="application/pdf"),
            f"boleto_unidade_{casa42.id}": SimpleUploadedFile("42_MORADOR_EM_DIA.pdf", b"%PDF-1.4 boleto42", content_type="application/pdf"),
        }

        resp_envio = client.post(
            "/api/financeiro/boletos/enviar-lote/",
            data=data_multipart,
            format="multipart",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_envio.status_code, 200)
        self.assertEqual(resp_envio.data["enviados"], 2)
        self.assertEqual(len(mail.outbox), 2)

        # E-mail 1 (Multi-unidades inadimplentes): 2 boletos + 2 PDFs separados de Aviso de Débito = 4 anexos!
        email_multi = mail.outbox[0]
        self.assertEqual(
            email_multi.subject,
            "BOLETO (CASA 04 E CASA 07) - CONDOMÍNIO HORTÊNCIAS III - SETEMBRO/2026",
        )
        nomes_anexos_multi = [att[0] for att in email_multi.attachments]
        self.assertEqual(len(nomes_anexos_multi), 4)
        self.assertIn("04_LUIRTON.pdf", nomes_anexos_multi)
        self.assertIn("07_LUIRTON.pdf", nomes_anexos_multi)
        self.assertIn("aviso_debito_casa_04.pdf", nomes_anexos_multi)
        self.assertIn("aviso_debito_casa_07.pdf", nomes_anexos_multi)

        # E-mail 2 (Unidade em dia): apenas 1 boleto e NENHUM aviso de débito!
        email_dia = mail.outbox[1]
        self.assertEqual(
            email_dia.subject,
            "BOLETO (CASA 42) - CONDOMÍNIO HORTÊNCIAS III - SETEMBRO/2026",
        )
        nomes_anexos_dia = [att[0] for att in email_dia.attachments]
        self.assertEqual(nomes_anexos_dia, ["42_MORADOR_EM_DIA.pdf"])

    def test_enviar_prestacao_contas_email_todos_condominos(self):
        from django.core import mail
        from rest_framework.test import APIClient

        periodo_out = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 10, 31),
            mes_referencia_rotulo="OUTUBRO/2026",
            data_vencimento=date(2026, 11, 5),
            mes_prox_vencimento="NOVEMBRO",
            data_prox_vencimento=date(2026, 12, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.PUBLICADO,
        )

        p1 = Pessoa.objects.create(nome="Ana Proprietária", cpf="222.333.444-55", email="ana@teste.com")
        VinculoPessoaUnidade.objects.create(
            pessoa=p1,
            unidade=self.unidade,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date(2025, 1, 1),
            responsavel=True,
        )

        casa20 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 20")
        p_morador = Pessoa.objects.create(nome="Carlos Morador", cpf="888.777.666-55", email="carlos@teste.com")
        VinculoPessoaUnidade.objects.create(
            pessoa=p_morador,
            unidade=casa20,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date(2025, 1, 1),
            responsavel=True,
        )

        client = APIClient()
        client.force_authenticate(user=self.sindico_user)

        # 1. GET preview com assunto e mensagem sugeridos com o mês/ano da prestação
        resp_preview = client.get(
            f"/api/financeiro/periodos/{periodo_out.id}/enviar-email-condominos/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_preview.status_code, 200)
        self.assertEqual(
            resp_preview.data["assunto_sugerido"],
            "PRESTAÇÃO DE CONTAS RESUMIDA - OUTUBRO/2026",
        )
        self.assertIn("OUTUBRO 2026", resp_preview.data["mensagem_sugerida"])
        self.assertEqual(resp_preview.data["nome_arquivo"], "Prestacao_Contas_OUTUBRO_2026.pdf")
        self.assertGreaterEqual(resp_preview.data["total_destinatarios"], 2)

        # 2. POST disparo real com HTML formatado pelo editor de texto + PDF da prestação anexado
        mail.outbox.clear()
        html_formatado = (
            "<p><strong>Boa noite</strong>, prezados condôminos.</p>"
            "<p>Segue a prestação de <u>OUTUBRO 2026</u>.</p>"
            "<script>alert(1)</script>"
        )
        resp_post = client.post(
            f"/api/financeiro/periodos/{periodo_out.id}/enviar-email-condominos/",
            data={
                "assunto": resp_preview.data["assunto_sugerido"],
                "mensagem": "",
                "mensagem_html": html_formatado,
            },
            format="json",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_post.status_code, 200)
        self.assertTrue(resp_post.data["sucesso"])
        self.assertGreaterEqual(resp_post.data["enviados"], 2)
        self.assertEqual(len(mail.outbox), resp_post.data["enviados"])

        destinatarios_enviados = [m.to[0] for m in mail.outbox]
        self.assertIn("ana@teste.com", destinatarios_enviados)
        self.assertIn("carlos@teste.com", destinatarios_enviados)

        msg_sample = mail.outbox[0]
        self.assertEqual(msg_sample.subject, "PRESTAÇÃO DE CONTAS RESUMIDA - OUTUBRO/2026")
        self.assertIn("OUTUBRO 2026", msg_sample.body)
        self.assertEqual(len(msg_sample.alternatives), 1)
        html_alt = msg_sample.alternatives[0][0]
        self.assertIn("<strong>Boa noite</strong>", html_alt)
        self.assertIn("<u>OUTUBRO 2026</u>", html_alt)
        self.assertNotIn("<script>", html_alt)
        self.assertEqual(len(msg_sample.attachments), 1)
        self.assertEqual(msg_sample.attachments[0][0], "Prestacao_Contas_OUTUBRO_2026.pdf")

    def test_links_publicos_assinados_whatsapp_boleto_e_aviso_debito(self):
        import json
        from datetime import timedelta
        from django.utils import timezone
        from django.core.files.uploadedfile import SimpleUploadedFile
        from rest_framework.test import APIClient
        from financeiro.models import BoletoTemporarioPublico

        casa42 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 42")
        prop42 = Pessoa.objects.create(
            nome="Luirton Gurgel",
            cpf="555.666.777-88",
            email="luirton42@teste.com",
            telefone="(85) 99988-7766",
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=prop42,
            unidade=casa42,
            tipo=VinculoPessoaUnidade.TipoVinculo.PROPRIETARIO,
            data_inicio=date(2025, 1, 1),
            responsavel=True,
        )
        # Cota vencida para CASA 42 gerar Aviso de Débito
        ReceitaCota.objects.create(
            periodo=self.periodo_fechado,
            unidade=casa42,
            mes_referencia=date(2026, 1, 1),
            data_vencimento=date(2026, 1, 5),
            valor_titulo=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PENDENTE,
        )

        auth_client = APIClient()
        auth_client.force_authenticate(user=self.sindico_user)

        # 1. Endpoint de destinatários deve retornar telefone e aviso_debito_public_url assinado
        resp_dest = auth_client.get(
            "/api/financeiro/boletos/destinatarios/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_dest.status_code, 200)
        grupos = {g["grupo_id"]: g for g in resp_dest.data["destinatarios"]}
        g42 = grupos[f"pessoa_{prop42.id}"]
        self.assertEqual(g42["responsavel"]["telefone"], "(85) 99988-7766")
        unid42_info = g42["unidades"][0]
        self.assertTrue(unid42_info["inadimplente"])
        self.assertIn("/api/publico/aviso-debito/", unid42_info["aviso_debito_public_url"])
        token_aviso = unid42_info["aviso_debito_token"]

        # 2. Endpoint de inadimplência geral também deve incluir aviso_debito_public_url e telefone
        resp_inad = auth_client.get(
            "/api/financeiro/inadimplencia/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_inad.status_code, 200)
        dev42 = next(d for d in resp_inad.data["devedores"] if d["unidade"]["id"] == casa42.id)
        self.assertEqual(dev42["responsavel"]["telefone"], "(85) 99988-7766")
        self.assertIn("/api/publico/aviso-debito/", dev42["aviso_debito_public_url"])

        # 3. Preparar link público temporário (15 dias) para o PDF do boleto
        conteudo_boleto = b"%PDF-1.4 conteudo_boleto_casa_42"
        resp_prep = auth_client.post(
            "/api/financeiro/boletos/preparar-links-whatsapp/",
            data={
                "payload": json.dumps(
                    {
                        "mes_referencia": "OUTUBRO/2026",
                        "data_vencimento": "05/11/2026",
                        "dias_validade": 15,
                        "unidades_inadimplentes_ids": [casa42.id],
                    }
                ),
                f"boleto_unidade_{casa42.id}": SimpleUploadedFile(
                    "42_LUIRTON.pdf", conteudo_boleto, content_type="application/pdf"
                ),
            },
            format="multipart",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_prep.status_code, 200)
        self.assertEqual(resp_prep.data["total_boletos_salvos"], 1)
        info_boleto = resp_prep.data["boletos_por_unidade"][str(casa42.id)][0]
        token_boleto = info_boleto["token"]
        self.assertIn(f"/api/publico/boleto/{token_boleto}/", info_boleto["url"])

        # 4. Cliente ANÔNIMO (sem login / sem JWT) baixa ambos os PDFs pelas URLs públicas curtas!
        anon_client = APIClient()

        resp_pub_boleto = anon_client.get(f"/api/publico/boleto/{token_boleto}/")
        self.assertEqual(resp_pub_boleto.status_code, 200)
        self.assertEqual(resp_pub_boleto["Content-Type"], "application/pdf")
        self.assertEqual(resp_pub_boleto.content, conteudo_boleto)

        # 4b. Modo Serverless (VERCEL/Turso): salva e serve o PDF direto do banco sem usar pasta media/
        import os
        from unittest.mock import patch
        with patch.dict(os.environ, {"VERCEL": "1"}):
            resp_prep_db = auth_client.post(
                "/api/financeiro/boletos/preparar-links-whatsapp/",
                data={
                    "payload": json.dumps({"mes_referencia": "NOVEMBRO/2026", "data_vencimento": "05/12/2026"}),
                    f"boleto_unidade_{casa42.id}": SimpleUploadedFile(
                        "42_SERVERLESS.pdf", b"%PDF-1.4 boleto_turso_blob", content_type="application/pdf"
                    ),
                },
                format="multipart",
                HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
            )
            self.assertEqual(resp_prep_db.status_code, 200)
            tk_db = resp_prep_db.data["boletos_por_unidade"][str(casa42.id)][0]["token"]
            reg_serverless = BoletoTemporarioPublico.objects.get(token=tk_db)
            self.assertFalse(bool(reg_serverless.arquivo_pdf))
            self.assertEqual(bytes(reg_serverless.conteudo_pdf), b"%PDF-1.4 boleto_turso_blob")

            resp_dl_db = anon_client.get(f"/api/publico/boleto/{tk_db}/")
            self.assertEqual(resp_dl_db.status_code, 200)
            self.assertEqual(resp_dl_db.content, b"%PDF-1.4 boleto_turso_blob")

        reg_db = BoletoTemporarioPublico.objects.get(token=token_boleto)
        self.assertRegex(reg_db.arquivo_pdf.name.rsplit("/", 1)[-1], r"^[0-9a-f]{32}\.pdf$")
        self.assertEqual(reg_db.nome_arquivo_original, f"boleto_unidade_{casa42.id}_outubro_2026.pdf")
        self.assertNotIn("LUIRTON", resp_pub_boleto.get("Content-Disposition", "").upper())
        self.assertNotIn("555.666.777-88", resp_pub_boleto.get("Content-Disposition", ""))
        self.assertEqual(resp_pub_boleto.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(reg_db.acessos, 1)

        resp_pub_aviso = anon_client.get(f"/api/publico/aviso-debito/{token_aviso}/")
        self.assertEqual(resp_pub_aviso.status_code, 200)
        self.assertEqual(resp_pub_aviso["Content-Type"], "application/pdf")
        self.assertTrue(resp_pub_aviso.content.startswith(b"%PDF"))

        # 5. Token adulterado ou expirado deve ser recusado com segurança
        resp_adulterado = anon_client.get(f"/api/publico/aviso-debito/{token_aviso}XYZ/")
        self.assertEqual(resp_adulterado.status_code, 400)

        reg_db.expira_em = timezone.now() - timedelta(hours=1)
        reg_db.save(update_fields=["expira_em"])
        resp_expirado = anon_client.get(f"/api/publico/boleto/{token_boleto}/")
        self.assertEqual(resp_expirado.status_code, 410)
        self.assertFalse(BoletoTemporarioPublico.objects.filter(token=token_boleto).exists())

    def test_storage_pdf_ignora_turso_em_testes_e_respeita_vercel(self):
        import os
        from unittest.mock import patch
        from financeiro.whatsapp_services import (
            _usar_banco_serverless_para_pdf,
            criar_ou_atualizar_boleto_temporario,
        )

        # Condição exata do CI: DJANGO_TESTING=1 + TURSO_DATABASE_URL definido, sem VERCEL.
        # O banco efetivo é SQLite em memória, então o PDF deve ir para o disco local.
        with patch.dict(
            os.environ,
            {
                "VERCEL": "",
                "TURSO_DATABASE_URL": "libsql://blocked-in-tests.invalid",
                "TURSO_AUTH_TOKEN": "invalid-token-must-never-be-used",
            },
        ):
            self.assertFalse(_usar_banco_serverless_para_pdf())
            reg_disco = criar_ou_atualizar_boleto_temporario(
                condominio=self.condominio,
                unidade=self.unidade,
                nome_arquivo="42_storage_disco.pdf",
                conteudo_bytes=b"%PDF-1.4 storage-disco-local",
                mes_referencia="OUTUBRO/2026",
                data_vencimento="05/11/2026",
            )
            self.assertRegex(reg_disco.arquivo_pdf.name.rsplit("/", 1)[-1], r"^[0-9a-f]{32}\.pdf$")
            self.assertFalse(bool(reg_disco.conteudo_pdf))

        # Modo serverless explícito (VERCEL=1) continua salvando no banco e servindo o PDF.
        with patch.dict(os.environ, {"VERCEL": "1"}):
            self.assertTrue(_usar_banco_serverless_para_pdf())
            reg_db = criar_ou_atualizar_boleto_temporario(
                condominio=self.condominio,
                unidade=self.unidade,
                nome_arquivo="42_storage_serverless.pdf",
                conteudo_bytes=b"%PDF-1.4 storage-serverless-db",
                mes_referencia="OUTUBRO/2026",
                data_vencimento="05/11/2026",
            )
            reg_db.refresh_from_db()
            self.assertFalse(bool(reg_db.arquivo_pdf))
            self.assertEqual(bytes(reg_db.conteudo_pdf), b"%PDF-1.4 storage-serverless-db")

            anon_client = APIClient()
            resp_download = anon_client.get(f"/api/publico/boleto/{reg_db.token}/")
            self.assertEqual(resp_download.status_code, 200)
            self.assertEqual(resp_download["Content-Type"], "application/pdf")
            self.assertEqual(resp_download.content, b"%PDF-1.4 storage-serverless-db")

    def test_lancamento_avulso_cota_e_multa_na_inadimplencia(self):
        from rest_framework.test import APIClient

        client = APIClient()
        client.force_authenticate(user=self.sindico_user)

        # 1. Lança uma cota histórica avulsa (sem período)
        resp_cota = client.post(
            "/api/financeiro/cotas/",
            data={
                "periodo": None,
                "unidade": self.unidade.id,
                "tipo_lancamento": "COTA",
                "descricao": "DEZEMBRO/2025",
                "mes_referencia": "2025-12-01",
                "data_vencimento": "2025-12-05",
                "valor_titulo": "350.00",
                "status": "PENDENTE",
            },
            format="json",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_cota.status_code, 201, resp_cota.data)
        cota_avulsa_id = resp_cota.data["id"]

        # 2. Lança uma multa aplicada avulsa (sem período)
        resp_multa = client.post(
            "/api/financeiro/cotas/",
            data={
                "periodo": None,
                "unidade": self.unidade.id,
                "tipo_lancamento": "MULTA",
                "descricao": "Multa por barulho - Art. 15",
                "mes_referencia": "2026-01-01",
                "data_vencimento": "2026-01-15",
                "valor_titulo": "200.00",
                "status": "PENDENTE",
            },
            format="json",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_multa.status_code, 201, resp_multa.data)
        multa_avulsa_id = resp_multa.data["id"]

        # 3. Ambos devem aparecer no extrato de inadimplência da unidade
        resp_extrato = client.get(
            f"/api/financeiro/inadimplencia/unidade/{self.unidade.id}/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_extrato.status_code, 200)
        itens_por_id = {it["cota_id"]: it for it in resp_extrato.data["itens"]}
        self.assertIn(cota_avulsa_id, itens_por_id)
        self.assertIn(multa_avulsa_id, itens_por_id)
        self.assertTrue(itens_por_id[multa_avulsa_id]["avulso"])
        self.assertEqual(itens_por_id[multa_avulsa_id]["tipo_lancamento"], "MULTA")
        self.assertEqual(itens_por_id[multa_avulsa_id]["periodo_rotulo"], "Multa por barulho - Art. 15")

        # 4. Dar baixa atrasada na multa avulsa cria ReceitaExtra do tipo JUROS_MULTA no período aberto
        resp_baixa = client.post(
            f"/api/financeiro/cotas/{multa_avulsa_id}/dar-baixa-atrasada/",
            data={
                "data_pagamento": "2026-02-20",
                "valor_pago": "215.00",
            },
            format="json",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_baixa.status_code, 200, resp_baixa.data)
        self.assertTrue(
            ReceitaExtra.objects.filter(
                periodo=self.periodo_aberto,
                tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA,
                descricao__icontains="Multa Aplicada",
            ).exists()
        )

        # 5. Exclusão permitida para item avulso, mas bloqueada (403) para cota vinculada a período
        resp_del_ok = client.delete(
            f"/api/financeiro/cotas/{cota_avulsa_id}/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_del_ok.status_code, 204)
        self.assertFalse(ReceitaCota.objects.filter(id=cota_avulsa_id).exists())

        resp_del_block = client.delete(
            f"/api/financeiro/cotas/{self.cota_atrasada.id}/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resp_del_block.status_code, 403)


class Onda1FinanceiroPrivacyAndCleanupTests(TestCase):
    def test_conselheiro_nao_recebe_cpf_de_sindico_ativo(self):
        condo = Condominio.objects.create(nome="Privacy Condo", endereco="Rua P")
        person = Pessoa.objects.create(nome="Sindico", cpf="123.456.789-00")
        CargoCondominial.objects.create(
            condominio=condo,
            pessoa=person,
            cargo=CargoCondominial.TipoCargo.SINDICO,
            data_inicio=date.today(),
            ativo=True,
        )
        council_profile, _ = Perfil.objects.get_or_create(
            codigo="CONSELHEIRO", defaults={"nome": "Conselheiro"},
        )
        council = Usuario.objects.create_user("onda1-privacy-council", password="pw")
        UsuarioCondominio.objects.create(
            usuario=council, condominio=condo, perfil=council_profile,
        )
        client = APIClient()
        client.force_authenticate(council)
        response = client.get(
            f"/api/financeiro/periodos/sindico-ativo/?condominio={condo.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["cpf"], "")
        self.assertEqual(response.data["sindicos"][0]["cpf"], "")

    def test_limpar_boletos_expirados_dry_run_preserva_registros(self):
        from datetime import timedelta
        from io import StringIO
        from django.core.management import call_command
        from django.utils import timezone
        from financeiro.models import BoletoTemporarioPublico

        condo = Condominio.objects.create(nome="Cleanup Condo", endereco="Rua C")
        unit = Unidade.objects.create(condominio=condo, identificador="C-1")
        boleto = BoletoTemporarioPublico.objects.create(
            token="a" * 32,
            condominio=condo,
            unidade=unit,
            nome_arquivo_original="boleto_unidade_1.pdf",
            expira_em=timezone.now() - timedelta(days=1),
        )
        output = StringIO()
        call_command("limpar_boletos_expirados", dry_run=True, stdout=output)
        self.assertIn("1 boletos tempor\u00e1rios expirados", output.getvalue())
        self.assertTrue(BoletoTemporarioPublico.objects.filter(pk=boleto.pk).exists())


class P1NadaConstaAndUploadValidationTests(TestCase):
    def setUp(self):
        self.condo = Condominio.objects.create(nome="P1 Condo", endereco="Rua P1")
        self.other_condo = Condominio.objects.create(nome="Other P1", endereco="Rua Other")
        self.primary = Unidade.objects.create(condominio=self.condo, identificador="P-1")
        self.additional = Unidade.objects.create(condominio=self.condo, identificador="P-2")
        self.unlinked = Unidade.objects.create(condominio=self.condo, identificador="P-3")
        self.cross_tenant = Unidade.objects.create(condominio=self.other_condo, identificador="X-1")
        self.owner = Pessoa.objects.create(nome="Owner P1", cpf="111.222.333-44")
        VinculoPessoaUnidade.objects.create(
            pessoa=self.owner, unidade=self.primary, tipo="PROPRIETARIO",
            data_inicio=date.today(), responsavel=True,
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=self.owner, unidade=self.additional, tipo="PROPRIETARIO",
            data_inicio=date.today(), responsavel=True,
        )
        sindico, _ = Perfil.objects.get_or_create(codigo="SINDICO", defaults={"nome": "Sindico"})
        self.manager = Usuario.objects.create_user("p1-manager", password="pw")
        UsuarioCondominio.objects.create(
            usuario=self.manager, condominio=self.condo, perfil=sindico,
        )
        self.cert = self._create_certificate()

    def _create_certificate(self):
        from datetime import timedelta
        from financeiro.models import CertidaoNadaConsta

        return CertidaoNadaConsta.objects.create(
            condominio=self.condo,
            unidade=self.primary,
            solicitante=self.manager,
            codigo_autenticacao="P1-CERT-" + str(CertidaoNadaConsta.objects.count() + 1),
            data_validade=date.today() + timedelta(days=20),
            proprietario_nome=self.owner.nome,
            proprietario_cpf=self.owner.cpf,
            sindico_nome="Manager P1",
            sindico_cpf="555.666.777-88",
            sindico_endereco="Rua Manager",
        )

    def client_as(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def test_certidao_rejeita_argumentos_livres_ids_invalidos_e_cross_tenant(self):
        client = self.client_as(self.manager)
        base_url = f"/api/financeiro/nada-consta/{self.cert.id}/pdf/"
        self.assertEqual(client.get(base_url + "?unidades_multi=P-1,P-2").status_code, 400)
        self.assertEqual(client.get(base_url + "?unidades_ids=abc").status_code, 400)
        self.assertEqual(
            client.get(base_url + f"?unidades_ids={self.cross_tenant.id}").status_code,
            400,
        )

    def test_certidao_rejeita_unidade_inadimplente_e_morador_sem_vinculo(self):
        from datetime import timedelta

        periodo = PeriodoPrestacao.objects.create(
            condominio=self.condo,
            mes_referencia=date.today().replace(day=1),
            mes_referencia_rotulo="P1",
            data_vencimento=date.today() - timedelta(days=2),
            data_inicio_prestacao=date.today().replace(day=1),
            data_fim_prestacao=date.today(),
            valor_cota_padrao=Decimal("100.00"),
        )
        ReceitaCota.objects.create(
            periodo=periodo,
            unidade=self.additional,
            mes_referencia=periodo.mes_referencia,
            data_vencimento=periodo.data_vencimento,
            valor_titulo=Decimal("100.00"),
            status=ReceitaCota.StatusCota.PENDENTE,
        )
        manager_client = self.client_as(self.manager)
        url = f"/api/financeiro/nada-consta/{self.cert.id}/pdf/?unidades_ids={self.additional.id}"
        self.assertEqual(manager_client.get(url).status_code, 400)

        resident_profile, _ = Perfil.objects.get_or_create(
            codigo="CONDOMINO", defaults={"nome": "Condomino"},
        )
        resident = Usuario.objects.create_user(
            "p1-resident", password="pw", pessoa=self.owner,
        )
        UsuarioCondominio.objects.create(
            usuario=resident, condominio=self.condo, perfil=resident_profile,
        )
        resident_client = self.client_as(resident)
        self.assertEqual(resident_client.get(
            f"/api/financeiro/nada-consta/{self.cert.id}/pdf/?unidades_ids={self.unlinked.id}"
        ).status_code, 403)

    def test_certidao_valida_ids_adimplentes_graficos_pdf(self):
        client = self.client_as(self.manager)
        response = client.get(
            f"/api/financeiro/nada-consta/{self.cert.id}/pdf/?unidades_ids={self.primary.id},{self.additional.id}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF-"))

    def test_upload_boleto_falso_e_comprovante_invalido_retorna_400(self):
        import json
        from django.core.files.uploadedfile import SimpleUploadedFile

        client = self.client_as(self.manager)
        response = client.post(
            "/api/financeiro/boletos/preparar-links-whatsapp/",
            {
                "payload": json.dumps({"condominio": self.condo.id}),
                f"boleto_unidade_{self.primary.id}": SimpleUploadedFile(
                    "fake.pdf", b"<html>not a pdf</html>", content_type="application/pdf",
                ),
            },
            format="multipart",
            HTTP_X_CONDOMINIO_ID=str(self.condo.id),
        )
        self.assertEqual(response.status_code, 400)

        periodo = PeriodoPrestacao.objects.create(
            condominio=self.condo,
            mes_referencia=date.today().replace(day=1),
            mes_referencia_rotulo="P1",
            data_vencimento=date.today() - __import__("datetime").timedelta(days=1),
            data_inicio_prestacao=date.today().replace(day=1),
            data_fim_prestacao=date.today(),
            valor_cota_padrao=Decimal("100.00"),
        )
        cota = ReceitaCota.objects.create(
            periodo=periodo, unidade=self.primary,
            mes_referencia=periodo.mes_referencia,
            data_vencimento=periodo.data_vencimento,
            valor_titulo=Decimal("100.00"),
            status=ReceitaCota.StatusCota.PENDENTE,
        )
        response = client.post(
            f"/api/financeiro/cotas/{cota.id}/dar-baixa-atrasada/",
            {"comprovante": SimpleUploadedFile("bad.png", b"<script>x</script>")},
            format="multipart",
            HTTP_X_CONDOMINIO_ID=str(self.condo.id),
        )
        self.assertEqual(response.status_code, 400)

    def test_listar_despesas_como_sindico_nao_superuser(self):
        self.assertFalse(self.manager.is_superuser)
        client = self.client_as(self.manager)
        response = client.get(
            "/api/financeiro/despesas/",
            HTTP_X_CONDOMINIO_ID=str(self.condo.id),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)


import unittest as _unittest


class Onda2AFinanceiroPerformanceO1Tests(TestCase):
    """Metas de queries O(1) da Onda 2A (Seção 1.5) nos endpoints do financeiro."""

    def setUp(self):
        self.client = APIClient()
        self.condominio = Condominio.objects.create(nome="Perf Fin", endereco="Rua Perf")
        self.unidade = Unidade.objects.create(condominio=self.condominio, identificador="PF-1")
        perfil, _ = Perfil.objects.get_or_create(codigo="SINDICO", defaults={"nome": "Síndico"})
        self.sindico = Usuario.objects.create_user("perf-fin-sindico", password="pw")
        UsuarioCondominio.objects.create(
            usuario=self.sindico, condominio=self.condominio, perfil=perfil, ativo=True,
        )
        self.conta = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco Teste",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE, descricao="Conta Corrente",
        )
        self.headers = {"HTTP_X_CONDOMINIO_ID": str(self.condominio.id)}
        ParametroCobranca.objects.create(
            condominio=self.condominio, data_inicio=date(2024, 1, 1),
        )

    def _contar_queries(self, url):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.force_authenticate(self.sindico)
        with CaptureQueriesContext(connection) as capturadas:
            resposta = self.client.get(url, **self.headers)
        self.assertEqual(
            resposta.status_code, status.HTTP_200_OK,
            f"{url} retornou {resposta.status_code}: {getattr(resposta, 'data', None)}",
        )
        return len(capturadas.captured_queries), [q["sql"] for q in capturadas.captured_queries]

    def _criar_periodos(self, inicio, fim):
        from datetime import timedelta

        for i in range(inicio, fim):
            referencia = date(2025, 1, 1) + timedelta(days=30 * i)
            periodo = PeriodoPrestacao.objects.create(
                condominio=self.condominio,
                mes_referencia=referencia,
                mes_referencia_rotulo=f"PERF {i:02d}",
                data_vencimento=referencia + timedelta(days=5),
                data_inicio_prestacao=referencia,
                data_fim_prestacao=referencia + timedelta(days=27),
                valor_cota_padrao=Decimal("380.00"),
            )
            ReceitaCota.objects.create(
                periodo=periodo,
                unidade=self.unidade,
                mes_referencia=referencia,
                data_vencimento=referencia + timedelta(days=5),
                valor_titulo=Decimal("380.00"),
                cota=Decimal("380.00"),
                data_pagamento=referencia + timedelta(days=3),
                valor_pago=Decimal("380.00"),
                status=ReceitaCota.StatusCota.PAGO,
            )
            Despesa.objects.create(
                periodo=periodo,
                tipo=Despesa.TipoDespesa.FIXA,
                categoria=Despesa.CategoriaDespesa.OUTRO,
                descricao=f"Despesa {i:02d}",
                valor=Decimal("10.00"),
                data_pagamento=referencia,
            )
            PeriodoSaldoConta.objects.create(
                periodo=periodo,
                conta=self.conta,
                saldo_anterior=Decimal("100.00"),
                saldo_final=Decimal("110.00"),
            )

    def test_periodos_listagem_mantem_queries_constantes(self):
        self._criar_periodos(0, 3)
        n3, sql3 = self._contar_queries("/api/financeiro/periodos/")
        self._criar_periodos(3, 10)
        n10, sql10 = self._contar_queries("/api/financeiro/periodos/")

        self.assertLessEqual(n3, 9, f"/api/financeiro/periodos/ N=3 usou {n3} queries: {sql3}")
        self.assertLessEqual(n10, 9, f"/api/financeiro/periodos/ N=10 usou {n10} queries: {sql10}")
        self.assertEqual(
            n3, n10,
            f"/api/financeiro/periodos/ não é O(1): N=3 -> {n3}, N=10 -> {n10}\n"
            f"N=3: {sql3}\nN=10: {sql10}",
        )

    def _criar_devedoras(self, inicio, fim):
        perfil, _ = Perfil.objects.get_or_create(codigo="CONDOMINO", defaults={"nome": "Condômino"})
        for i in range(inicio, fim):
            unidade = Unidade.objects.create(condominio=self.condominio, identificador=f"DEV-{i:02d}")
            morador = Pessoa.objects.create(nome=f"Devedor {i:02d}")
            VinculoPessoaUnidade.objects.create(
                pessoa=morador, unidade=unidade, data_inicio=date.today(), responsavel=True,
            )
            for parcela in range(3):
                ReceitaCota.objects.create(
                    unidade=unidade,
                    mes_referencia=date(2025, 1, 1),
                    data_vencimento=date(2025, 1, 5),
                    valor_titulo=Decimal("100.00"),
                    status=ReceitaCota.StatusCota.PENDENTE,
                )

    # Achado L10-Back-B: hoje N=5 -> 24 queries e N=25 -> 84 queries (3 por cota),
    # porque calcular_encargos_cota resolve cota.unidade.condominio mesmo quando o
    # parâmetro já é passado e a queryset só faz select_related("periodo", "unidade").
    # O teto de 8 é mantido; remover este marcador depois da correção do Zeff.
    def test_inadimplencia_relatorio_geral_mantem_queries_constantes(self):
        self._criar_devedoras(0, 5)
        n5, sql5 = self._contar_queries("/api/financeiro/inadimplencia/")
        self._criar_devedoras(5, 25)
        n25, sql25 = self._contar_queries("/api/financeiro/inadimplencia/")

        self.assertLessEqual(n5, 8, f"/api/financeiro/inadimplencia/ N=5 usou {n5} queries: {sql5}")
        self.assertLessEqual(n25, 8, f"/api/financeiro/inadimplencia/ N=25 usou {n25} queries: {sql25}")
        self.assertEqual(
            n5, n25,
            f"/api/financeiro/inadimplencia/ não é O(1): N=5 -> {n5}, N=25 -> {n25}\n"
            f"N=5: {sql5}\nN=25: {sql25}",
        )


class Onda2AFonteUnicaFinanceiraTests(TestCase):
    """Fonte única Decimal, paridade lote/individual e schema consolidado (Seção 2.1/2.2)."""

    def setUp(self):
        self.condominio = Condominio.objects.create(nome="Fonte Única", endereco="Rua F")
        self.unidade = Unidade.objects.create(condominio=self.condominio, identificador="F-1")
        self.periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 9, 1),
            mes_referencia_rotulo="SETEMBRO/2026",
            data_vencimento=date(2026, 10, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
        )

    def test_paridade_totais_individual_e_em_lote_com_isento_e_cota_zero(self):
        from financeiro.services import calcular_totais_periodos_em_lote

        ReceitaCota.objects.create(
            periodo=self.periodo, unidade=self.unidade,
            mes_referencia=date(2026, 9, 1), data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("380.00"), cota=Decimal("380.00"),
            data_pagamento=date(2026, 10, 5), valor_pago=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PAGO,
        )
        # Isenta com data de pagamento preenchida: deve ser excluída da soma
        unidade_isenta = Unidade.objects.create(condominio=self.condominio, identificador="F-3")
        ReceitaCota.objects.create(
            periodo=self.periodo, unidade=unidade_isenta,
            mes_referencia=date(2026, 9, 1), data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("380.00"), cota=Decimal("380.00"),
            data_pagamento=date(2026, 10, 5), valor_pago=Decimal("380.00"),
            isento=True, status=ReceitaCota.StatusCota.ISENTO,
        )
        # Cota zero com valor_titulo preenchido: soma 0.00, sem fallback
        unidade2 = Unidade.objects.create(condominio=self.condominio, identificador="F-2")
        ReceitaCota.objects.create(
            periodo=self.periodo, unidade=unidade2,
            mes_referencia=date(2026, 9, 1), data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("380.00"), cota=Decimal("0.00"),
            data_pagamento=date(2026, 10, 5), valor_pago=Decimal("0.00"),
            status=ReceitaCota.StatusCota.PAGO,
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo, tipo=ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA,
            descricao="Vaga", valor=Decimal("0.20"), data=date(2026, 10, 5),
        )
        Despesa.objects.create(
            periodo=self.periodo, tipo=Despesa.TipoDespesa.FIXA,
            categoria=Despesa.CategoriaDespesa.OUTRO, descricao="Fixa",
            valor=Decimal("10.10"), data_pagamento=date(2026, 10, 5),
        )
        Despesa.objects.create(
            periodo=self.periodo, tipo=Despesa.TipoDespesa.VARIAVEL,
            categoria=Despesa.CategoriaDespesa.OUTRO, descricao="Variável",
            valor=Decimal("5.05"), data_pagamento=date(2026, 10, 5),
        )
        conta = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco F",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE, descricao="CC F",
        )
        PeriodoSaldoConta.objects.create(
            periodo=self.periodo, conta=conta,
            saldo_anterior=Decimal("100.00"), saldo_final=Decimal("200.00"),
        )

        individual = calcular_totais_periodo(self.periodo)
        em_lote = calcular_totais_periodos_em_lote([self.periodo])[self.periodo.id]

        self.assertEqual(individual, em_lote)
        self.assertEqual(individual["total_cotas_regulares"], Decimal("380.00"))
        self.assertEqual(individual["total_receitas_extras"], Decimal("0.20"))
        self.assertEqual(individual["total_despesas"], Decimal("15.15"))
        self.assertEqual(individual["saldo_anterior_total"], Decimal("100.00"))
        self.assertEqual(individual["total_saldo_bancario"], Decimal("200.00"))

    def test_api_sincroniza_saldos_contas_em_single_write(self):
        corrente = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco F",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE, descricao="CC",
        )
        aplicacao = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco F",
            tipo_conta=ContaBancaria.TipoConta.APLICACAO, descricao="CDB",
        )
        reserva = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco F",
            tipo_conta=ContaBancaria.TipoConta.RESERVA, descricao="Reserva",
        )
        admin = Usuario.objects.create_superuser("fonte-admin", "f@example.com", "pw")
        client = APIClient()
        client.force_authenticate(admin)

        resposta = client.patch(
            f"/api/financeiro/periodos/{self.periodo.id}/",
            {
                "saldos_contas": [
                    {"conta": corrente.id, "saldo_anterior": "100.00", "saldo_final": "110.00"},
                    {"conta": aplicacao.id, "saldo_anterior": "200.00", "saldo_final": "220.00"},
                    {"conta": reserva.id, "saldo_anterior": "300.00", "saldo_final": "330.00"},
                ]
            },
            format="json",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)

        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.saldo_anterior_cc, Decimal("100.00"))
        self.assertEqual(self.periodo.saldo_anterior_aplicacao, Decimal("200.00"))
        self.assertEqual(self.periodo.saldo_anterior_porquinho, Decimal("300.00"))
        self.assertEqual(self.periodo.total_saldo_bancario, Decimal("660.00"))
        self.assertEqual(self.periodo.saldos_contas.count(), 3)

        totais = calcular_totais_periodo(self.periodo)
        self.assertEqual(totais["saldo_anterior_total"], Decimal("600.00"))
        self.assertEqual(totais["total_saldo_bancario"], Decimal("660.00"))

    def test_fechamento_popula_snapshot_de_saldos_contas(self):
        conta = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco F",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE, descricao="CC Fechamento",
        )
        PeriodoSaldoConta.objects.create(
            periodo=self.periodo, conta=conta,
            saldo_anterior=Decimal("100.00"), saldo_final=Decimal("150.00"),
        )
        usuario = Usuario.objects.create_user("fonte-fechamento", password="pw")

        fechar_periodo_prestacao(self.periodo, usuario)

        snapshot = SaldoPeriodo.objects.get(periodo=self.periodo)
        self.assertEqual(
            snapshot.saldos_contas_snapshot,
            [{
                "conta_id": conta.id,
                "banco_nome": "Banco F",
                "descricao": "CC Fechamento",
                "tipo_conta": "CORRENTE",
                "saldo_anterior": "100.00",
                "saldo_final": "150.00",
            }],
        )


class Onda2AFinanceiroAuditLogTests(TestCase):
    """Mutações do financeiro geram AuditLog com condomínio e snapshots (Seção 2.3)."""

    def setUp(self):
        from financeiro.models import AuditLog

        self.AuditLog = AuditLog
        self.client = APIClient()
        self.condominio = Condominio.objects.create(nome="Audit Fin", endereco="Rua A")
        self.unidade = Unidade.objects.create(condominio=self.condominio, identificador="A-1")
        self.periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 9, 1),
            mes_referencia_rotulo="SETEMBRO/2026",
            data_vencimento=date(2026, 10, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
        )
        self.admin = Usuario.objects.create_superuser("audit-fin-admin", "af@example.com", "pw")
        self.client.force_authenticate(self.admin)
        self.headers = {"HTTP_X_CONDOMINIO_ID": str(self.condominio.id)}

    def _cota(self, **extra):
        dados = {
            "periodo": self.periodo,
            "unidade": self.unidade,
            "mes_referencia": date(2026, 9, 1),
            "data_vencimento": date(2026, 10, 5),
            "valor_titulo": Decimal("380.00"),
            "status": ReceitaCota.StatusCota.PENDENTE,
        }
        dados.update(extra)
        return ReceitaCota.objects.create(**dados)

    def test_conta_bancaria_create_auditada(self):
        resposta = self.client.post(
            "/api/financeiro/contas-bancarias/",
            {
                "condominio": self.condominio.id,
                "banco_nome": "Banco Audit",
                "tipo_conta": "CORRENTE",
                "descricao": "Conta Auditada",
                "conta": "12345-6",
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        log = self.AuditLog.objects.get(
            entidade="ContaBancaria", acao="CREATE", registro_id=str(resposta.data["id"]),
        )
        self.assertEqual(log.condominio_id, self.condominio.id)
        self.assertEqual(log.dados_novos["banco_nome"], "Banco Audit")

    def test_receita_cota_dar_baixa_e_remover_baixa_auditadas(self):
        cota = self._cota()
        resposta = self.client.post(
            f"/api/financeiro/cotas/{cota.id}/dar-baixa/",
            {"data_pagamento": date.today().isoformat(), "cota": "380.00", "valor_pago": "390.00"},
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        resposta = self.client.post(
            f"/api/financeiro/cotas/{cota.id}/remover-baixa/", {}, format="json", **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)

        logs = list(self.AuditLog.objects.filter(
            entidade="ReceitaCota", registro_id=str(cota.id), acao="UPDATE",
        ).order_by("id"))
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[0].dados_anteriores["status"], "PENDENTE")
        self.assertEqual(logs[0].dados_novos["status"], "PAGO")
        self.assertEqual(logs[0].dados_novos["valor_pago"], "390.00")
        self.assertEqual(logs[1].dados_novos["status"], "PENDENTE")

    def test_receita_extra_e_despesa_create_auditadas(self):
        resposta = self.client.post(
            "/api/financeiro/receitas-extras/",
            {
                "periodo": self.periodo.id,
                "tipo": "ALUGUEL_VAGA",
                "descricao": "Vaga auditada",
                "valor": "50.00",
                "data": date.today().isoformat(),
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        log = self.AuditLog.objects.get(
            entidade="ReceitaExtra", acao="CREATE", registro_id=str(resposta.data["id"]),
        )
        self.assertEqual(log.condominio_id, self.condominio.id)

        resposta = self.client.post(
            "/api/financeiro/despesas/",
            {
                "periodo": self.periodo.id,
                "tipo": "FIXA",
                "categoria": "OUTRO",
                "descricao": "Despesa auditada",
                "valor": "10.00",
                "data_pagamento": date.today().isoformat(),
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        log = self.AuditLog.objects.get(
            entidade="Despesa", acao="CREATE", registro_id=str(resposta.data["id"]),
        )
        self.assertEqual(log.condominio_id, self.condominio.id)

    def test_parametro_cobranca_e_acordo_create_auditados(self):
        resposta = self.client.post(
            "/api/financeiro/parametros-cobranca/",
            {
                "condominio": self.condominio.id,
                "data_inicio": "2026-01-01",
                "tipo_multa": "FIXO",
                "valor_multa": "10.00",
                "percentual_juros_dia": "0.0024",
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        log = self.AuditLog.objects.get(
            entidade="ParametroCobranca", acao="CREATE", registro_id=str(resposta.data["id"]),
        )
        self.assertEqual(log.condominio_id, self.condominio.id)

        cota = self._cota()
        resposta = self.client.post(
            "/api/financeiro/acordos-cota/",
            {"cota": cota.id, "valor_acordado": "380.00", "desconto_juros_multa": "10.00"},
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        log = self.AuditLog.objects.get(
            entidade="AcordoDescontoCota", acao="CREATE", registro_id=str(resposta.data["id"]),
        )
        self.assertEqual(log.condominio_id, self.condominio.id)

    def test_baixa_cota_atrasada_gera_auditlog(self):
        from datetime import timedelta
        from financeiro.models import AuditLog

        periodo_fechado = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 1, 1),
            mes_referencia_rotulo="JANEIRO/2026",
            data_vencimento=date(2026, 1, 5),
            data_inicio_prestacao=date(2026, 1, 1),
            data_fim_prestacao=date(2026, 1, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.FECHADO,
        )
        cota = ReceitaCota.objects.create(
            periodo=periodo_fechado,
            unidade=self.unidade,
            mes_referencia=date(2026, 1, 1),
            data_vencimento=date(2026, 1, 5),
            valor_titulo=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PENDENTE,
        )
        PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 11, 1),
            mes_referencia_rotulo="NOVEMBRO/2026",
            data_vencimento=date(2026, 11, 5),
            data_inicio_prestacao=date(2026, 11, 1),
            data_fim_prestacao=date(2026, 11, 30),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.ABERTO,
        )

        resposta = self.client.post(
            f"/api/financeiro/cotas/{cota.id}/dar-baixa-atrasada/",
            {
                "data_pagamento": "2026-11-14",
                "valor_pago": "400.00",
                "cota": "380.00",
                "juros_multa": "20.00",
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)

        logs = AuditLog.objects.filter(
            entidade="ReceitaCota", registro_id=str(cota.id), acao="UPDATE",
        )
        self.assertTrue(
            any((log.dados_novos or {}).get("acao") == "BAIXA_COTA_ATRASADA" for log in logs),
            [log.dados_novos for log in logs],
        )









class Lote1PrestacaoContasTests(TestCase):
    """Lote 1: paridade tela/PDF, totais CDB separados e regressão da área do morador."""

    def setUp(self):
        self.condominio = Condominio.objects.create(
            nome="CONDOMÍNIO LOTE 1",
            cnpj="11.222.333/0001-81",
            endereco="Rua das Acácias",
            numero="120",
            bairro="Centro",
            cidade="Salvador",
            uf="BA",
        )
        self.unidade = Unidade.objects.create(condominio=self.condominio, identificador="A-101")
        self.periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 9, 1),
            mes_referencia_rotulo="SETEMBRO/2026",
            data_vencimento=date(2026, 10, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
            saldo_anterior_cc=Decimal("500.00"),
            saldo_anterior_aplicacao=Decimal("1000.00"),
            saldo_anterior_porquinho=Decimal("200.00"),
            total_saldo_bancario=Decimal("2080.00"),
        )

    def _criar_cota_e_extras_mistas(self):
        ReceitaCota.objects.create(
            periodo=self.periodo,
            unidade=self.unidade,
            mes_referencia=date(2026, 9, 1),
            data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("380.00"),
            cota=Decimal("380.00"),
            data_pagamento=date(2026, 10, 5),
            valor_pago=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PAGO,
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB,
            descricao="Rendimento CDB",
            valor=Decimal("20.00"),
            data=date(2026, 10, 5),
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA,
            descricao="Juros e multa",
            valor=Decimal("30.00"),
            data=date(2026, 10, 6),
        )

    def test_totais_separam_rendimento_cdb_das_demais_receitas_extras(self):
        from financeiro.services import calcular_totais_periodos_em_lote

        self._criar_cota_e_extras_mistas()
        individual = calcular_totais_periodo(self.periodo)
        em_lote = calcular_totais_periodos_em_lote([self.periodo])[self.periodo.id]

        for totais in (individual, em_lote):
            self.assertEqual(totais["total_receitas_extras"], Decimal("50.00"))
            self.assertEqual(totais["total_rendimento_cdb"], Decimal("20.00"))
            self.assertEqual(totais["total_receitas_extras_sem_cdb"], Decimal("30.00"))
            self.assertEqual(totais["total_receitas"], Decimal("430.00"))
            self.assertEqual(
                totais["total_cotas_regulares"]
                + totais["total_receitas_extras_sem_cdb"]
                + totais["total_rendimento_cdb"],
                totais["total_receitas"],
            )

    def test_endpoint_totais_e_serializer_expoem_cdb_e_dados_do_condominio(self):
        from financeiro.serializers import PeriodoPrestacaoSerializer

        self._criar_cota_e_extras_mistas()
        admin = Usuario.objects.create_superuser("lote1-admin", "lote1@example.com", "pw")
        client = APIClient()
        client.force_authenticate(admin)

        resposta = client.get(
            f"/api/financeiro/periodos/{self.periodo.id}/totais/",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        self.assertEqual(resposta.data["total_rendimento_cdb"], Decimal("20.00"))
        self.assertEqual(resposta.data["total_receitas_extras_sem_cdb"], Decimal("30.00"))

        dados = PeriodoPrestacaoSerializer(self.periodo).data
        self.assertEqual(dados["condominio_cnpj"], "11.222.333/0001-81")
        self.assertEqual(dados["condominio_endereco"], "Rua das Acácias, nº 120 – Centro - Salvador/BA")
        self.assertEqual(dados["condominio_cidade_uf"], "Salvador/BA")

    def test_helpers_de_endereco_e_cidade_sem_fallback_hardcoded(self):
        from financeiro.services import formatar_endereco_condominio, formatar_cidade_uf_condominio

        self.assertEqual(
            formatar_endereco_condominio(self.condominio),
            "Rua das Acácias, nº 120 – Centro - Salvador/BA",
        )
        self.assertEqual(formatar_cidade_uf_condominio(self.condominio), "Salvador/BA")

        self.condominio.cidade = ""
        self.condominio.uf = ""
        self.condominio.bairro = ""
        self.condominio.numero = ""
        self.condominio.endereco = ""
        self.assertEqual(formatar_endereco_condominio(self.condominio), "")
        self.assertEqual(formatar_cidade_uf_condominio(self.condominio), "")

    def test_area_morador_retorna_200_e_apenas_periodos_publicados(self):
        publicado = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 8, 1),
            mes_referencia_rotulo="AGOSTO/2026",
            data_vencimento=date(2026, 9, 5),
            data_inicio_prestacao=date(2026, 9, 1),
            data_fim_prestacao=date(2026, 9, 30),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.PUBLICADO,
        )
        aberto = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 10, 1),
            mes_referencia_rotulo="OUTUBRO/2026",
            data_vencimento=date(2026, 11, 5),
            data_inicio_prestacao=date(2026, 11, 1),
            data_fim_prestacao=date(2026, 11, 30),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.ABERTO,
        )
        fechado = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 7, 1),
            mes_referencia_rotulo="JULHO/2026",
            data_vencimento=date(2026, 8, 5),
            data_inicio_prestacao=date(2026, 8, 1),
            data_fim_prestacao=date(2026, 8, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.FECHADO,
        )
        ReceitaCota.objects.create(
            periodo=publicado, unidade=self.unidade,
            mes_referencia=date(2026, 8, 1), data_vencimento=date(2026, 9, 5),
            valor_titulo=Decimal("380.00"), cota=Decimal("380.00"),
            data_pagamento=date(2026, 9, 5), valor_pago=Decimal("380.00"),
            status=ReceitaCota.StatusCota.PAGO,
        )
        ReceitaExtra.objects.create(
            periodo=publicado, tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA,
            descricao="Multa", valor=Decimal("10.00"), data=date(2026, 9, 5),
        )

        pessoa = Pessoa.objects.create(nome="Morador Lote 1", cpf="12312312300")
        morador = Usuario.objects.create_user("lote1-morador", password="pw")
        morador.pessoa = pessoa
        morador.save(update_fields=["pessoa"])
        perfil, _ = Perfil.objects.get_or_create(codigo="CONDOMINO", defaults={"nome": "Condômino"})
        UsuarioCondominio.objects.create(usuario=morador, condominio=self.condominio, perfil=perfil)
        VinculoPessoaUnidade.objects.create(
            pessoa=pessoa, unidade=self.unidade, tipo="MORADOR",
            data_inicio=date(2026, 1, 1), responsavel=True,
        )

        admin = Usuario.objects.create_superuser("lote1-morador-admin", "lote1m@example.com", "pw")
        for usuario in (admin, morador):
            client = APIClient()
            client.force_authenticate(usuario)
            resposta = client.get(
                "/api/financeiro/morador/",
                HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
            )
            self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
            ids = [p["id"] for p in resposta.data["prestacoes_publicadas"]]
            self.assertIn(publicado.id, ids)
            self.assertNotIn(aberto.id, ids)
            self.assertNotIn(fechado.id, ids)
            item = next(p for p in resposta.data["prestacoes_publicadas"] if p["id"] == publicado.id)
            for chave in ("total_receitas", "total_cotas_regulares", "total_receitas_extras", "saldo_mes",
                          "cotas_pagas", "cotas_pendentes", "cotas_isentas", "cotas_total", "unidades_total"):
                self.assertIn(chave, item)

    def test_exportar_pdf_com_e_sem_saldos_contas_saldo_negativo_e_cidade_vazia(self):
        # Sem saldos_contas: usa o fallback dos campos legados
        self.assertTrue(exportar_relatorio_pdf(self.periodo).getvalue().startswith(b"%PDF-"))

        # Com saldos_contas
        conta = ContaBancaria.objects.create(
            condominio=self.condominio,
            banco_nome="Banco Teste",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE,
            descricao="Conta Corrente",
        )
        PeriodoSaldoConta.objects.create(
            periodo=self.periodo, conta=conta,
            saldo_anterior=Decimal("300.00"), saldo_final=Decimal("450.00"),
        )
        self.assertTrue(exportar_relatorio_pdf(self.periodo).getvalue().startswith(b"%PDF-"))

        # Saldo do mês negativo
        Despesa.objects.create(
            periodo=self.periodo, tipo=Despesa.TipoDespesa.FIXA,
            categoria=Despesa.CategoriaDespesa.OUTRO, descricao="Despesa alta",
            valor=Decimal("99999.00"), data_pagamento=date(2026, 10, 10),
        )
        self.assertLess(calcular_totais_periodo(self.periodo)["saldo_mes"], 0)
        self.assertTrue(exportar_relatorio_pdf(self.periodo).getvalue().startswith(b"%PDF-"))

        # Cidade vazia: sem fallback "Fortaleza/CE"
        self.condominio.cidade = ""
        self.condominio.save(update_fields=["cidade"])
        self.assertTrue(exportar_relatorio_pdf(self.periodo).getvalue().startswith(b"%PDF-"))

    def test_observacao_diferenca_manual_aparece_nos_totais_preserva_ao_fechar_e_no_pdf(self):
        obs = "Divergência conciliada com o extrato do banco."
        self.periodo.observacao_diferenca = obs
        self.periodo.save(update_fields=["observacao_diferenca"])

        self.assertEqual(calcular_totais_periodo(self.periodo)["observacao_diferenca"], obs)

        fechar_periodo_prestacao(self.periodo)
        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.status, PeriodoPrestacao.StatusPeriodo.FECHADO)
        self.assertEqual(self.periodo.observacao_diferenca, obs)
        self.assertEqual(calcular_totais_periodo(self.periodo)["observacao_diferenca"], obs)

        self.assertTrue(exportar_relatorio_pdf(self.periodo).getvalue().startswith(b"%PDF-"))

    def test_exportar_pdf_escapa_marcacao_html_de_texto_do_banco(self):
        Despesa.objects.create(
            periodo=self.periodo,
            tipo=Despesa.TipoDespesa.VARIAVEL,
            categoria=Despesa.CategoriaDespesa.OUTRO,
            descricao='<img src="C:/Windows/win.ini"/> & <b>teste</b>',
            valor=Decimal("150.00"),
            data_pagamento=date(2026, 10, 10),
        )
        pdf = exportar_relatorio_pdf(self.periodo).getvalue()
        self.assertTrue(pdf.startswith(b"%PDF-"))

    def test_exportar_excel_sem_cnpj_nao_usa_cnpj_hardcoded(self):
        from openpyxl import load_workbook

        self.condominio.cnpj = ""
        self.condominio.save(update_fields=["cnpj"])
        self.periodo.data_prox_vencimento = date(2026, 11, 5)
        self.periodo.save(update_fields=["data_prox_vencimento"])

        conteudo = exportar_relatorio_excel(self.periodo).getvalue()
        wb = load_workbook(io.BytesIO(conteudo))
        valores = [
            str(celula.value)
            for linha in wb.active.iter_rows()
            for celula in linha
            if celula.value is not None
        ]
        self.assertFalse(any("06.275.266/0001-23" in valor for valor in valores))
        self.assertFalse(any(valor.startswith("CNPJ:") for valor in valores))

    def test_periodo_sem_sindico_grava_campos_vazios(self):
        periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 6, 1),
            mes_referencia_rotulo="JUNHO/2026",
            data_vencimento=date(2026, 7, 5),
            data_inicio_prestacao=date(2026, 7, 1),
            data_fim_prestacao=date(2026, 7, 31),
            valor_cota_padrao=Decimal("380.00"),
        )
        periodo.refresh_from_db()
        self.assertEqual(periodo.sindico_nome, "")
        self.assertEqual(periodo.sindico_cpf, "")

    def test_saldos_contas_rejeita_conta_de_outro_condominio(self):
        outro = Condominio.objects.create(nome="OUTRO CONDOMÍNIO")
        conta_outro = ContaBancaria.objects.create(
            condominio=outro, banco_nome="Banco X",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE, descricao="CC outro",
        )
        admin = Usuario.objects.create_superuser("lote1-cross", "cross@example.com", "pw")
        client = APIClient()
        client.force_authenticate(admin)

        resposta = client.patch(
            f"/api/financeiro/periodos/{self.periodo.id}/",
            {"saldos_contas": [
                {"conta": conta_outro.id, "saldo_anterior": "10.00", "saldo_final": "10.00"}
            ]},
            format="json",
            HTTP_X_CONDOMINIO_ID=str(self.condominio.id),
        )
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST, resposta.data)
        self.assertIn("saldos_contas", resposta.data)
        self.assertEqual(PeriodoSaldoConta.objects.filter(periodo=self.periodo).count(), 0)

    def test_saldos_contas_sincroniza_remocoes_zeragem_e_patch_parcial(self):
        conta_a = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco A",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE, descricao="CC A",
        )
        conta_b = ContaBancaria.objects.create(
            condominio=self.condominio, banco_nome="Banco B",
            tipo_conta=ContaBancaria.TipoConta.APLICACAO, descricao="CDB B",
        )
        admin = Usuario.objects.create_superuser("lote1-sync", "sync@example.com", "pw")
        client = APIClient()
        client.force_authenticate(admin)
        url = f"/api/financeiro/periodos/{self.periodo.id}/"
        headers = {"HTTP_X_CONDOMINIO_ID": str(self.condominio.id)}

        # Cria as duas contas
        resposta = client.patch(
            url,
            {"saldos_contas": [
                {"conta": conta_a.id, "saldo_anterior": "100.00", "saldo_final": "110.00"},
                {"conta": conta_b.id, "saldo_anterior": "200.00", "saldo_final": "220.00"},
            ]},
            format="json", **headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.saldo_anterior_cc, Decimal("100.00"))
        self.assertEqual(self.periodo.saldo_anterior_aplicacao, Decimal("200.00"))
        self.assertEqual(self.periodo.total_saldo_bancario, Decimal("330.00"))

        # Remove conta_B
        resposta = client.patch(
            url,
            {"saldos_contas": [
                {"conta": conta_a.id, "saldo_anterior": "100.00", "saldo_final": "110.00"},
            ]},
            format="json", **headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        self.assertEqual(
            set(PeriodoSaldoConta.objects.filter(periodo=self.periodo).values_list("conta_id", flat=True)),
            {conta_a.id},
        )
        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.saldo_anterior_aplicacao, Decimal("0.00"))
        self.assertEqual(self.periodo.total_saldo_bancario, Decimal("110.00"))

        # PATCH parcial sem saldos_contas preserva os vínculos existentes
        resposta = client.patch(
            url, {"mes_referencia_rotulo": "SETEMBRO/2026-B"}, format="json", **headers,
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        self.assertEqual(PeriodoSaldoConta.objects.filter(periodo=self.periodo).count(), 1)

        # Lista vazia remove todas e zera os agregados
        resposta = client.patch(url, {"saldos_contas": []}, format="json", **headers)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        self.assertEqual(PeriodoSaldoConta.objects.filter(periodo=self.periodo).count(), 0)
        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.saldo_anterior_cc, Decimal("0.00"))
        self.assertEqual(self.periodo.saldo_anterior_aplicacao, Decimal("0.00"))
        self.assertEqual(self.periodo.saldo_anterior_porquinho, Decimal("0.00"))
        self.assertEqual(self.periodo.total_saldo_bancario, Decimal("0.00"))


class NadaConstaUltimaCotaPagaRegressionTests(TestCase):
    """
    Regressão do Nada Consta: a certidão deve registrar o último pagamento real
    da cota regular (maior data_pagamento) com o vencimento da própria cota, e
    não a cota de vencimento mais futuro que foi paga antes.
    """

    def setUp(self):
        self.condo = Condominio.objects.create(
            nome="Condomínio Nada Consta",
            cnpj="12.345.678/0001-90",
            endereco="Rua das Acácias",
            numero="120",
            bairro="Centro",
            cidade="Fortaleza",
            uf="CE",
        )
        self.unidade = Unidade.objects.create(condominio=self.condo, identificador="CASA 04")

        # Reproduz produção: o período e a cota de dezembro (id menor, vencimento
        # em 2027) foram criados antes dos de novembro (id maior, vencimento em 2026).
        self.periodo_dezembro = PeriodoPrestacao.objects.create(
            condominio=self.condo,
            mes_referencia=date(2026, 12, 1),
            mes_referencia_rotulo="DEZEMBRO/2026",
            data_vencimento=date(2027, 1, 5),
            data_inicio_prestacao=date(2026, 12, 1),
            data_fim_prestacao=date(2026, 12, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.PUBLICADO,
        )
        self.periodo_novembro = PeriodoPrestacao.objects.create(
            condominio=self.condo,
            mes_referencia=date(2026, 11, 1),
            mes_referencia_rotulo="NOVEMBRO/2026",
            data_vencimento=date(2026, 12, 5),
            data_inicio_prestacao=date(2026, 11, 1),
            data_fim_prestacao=date(2026, 11, 30),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.PUBLICADO,
        )
        self.cota_dezembro = ReceitaCota.objects.create(
            periodo=self.periodo_dezembro,
            unidade=self.unidade,
            mes_referencia=date(2026, 12, 1),
            data_vencimento=date(2027, 1, 5),
            valor_titulo=Decimal("380.00"),
            cota=Decimal("380.00"),
            valor_pago=Decimal("380.00"),
            data_pagamento=date(2026, 12, 3),
            status=ReceitaCota.StatusCota.PAGO,
        )
        self.cota_novembro = ReceitaCota.objects.create(
            periodo=self.periodo_novembro,
            unidade=self.unidade,
            mes_referencia=date(2026, 11, 1),
            data_vencimento=date(2026, 12, 5),
            valor_titulo=Decimal("380.00"),
            cota=Decimal("380.00"),
            valor_pago=Decimal("380.00"),
            data_pagamento=date(2026, 12, 4),
            status=ReceitaCota.StatusCota.PAGO,
        )

        self.pessoa = Pessoa.objects.create(nome="Maylla Teste", cpf="12345678900")
        self.morador = Usuario.objects.create_user(
            "nc-morador", password="pw", pessoa=self.pessoa,
        )
        perfil_morador, _ = Perfil.objects.get_or_create(
            codigo="CONDOMINO", defaults={"nome": "Condômino"},
        )
        UsuarioCondominio.objects.create(
            usuario=self.morador, condominio=self.condo, perfil=perfil_morador,
        )
        VinculoPessoaUnidade.objects.create(
            pessoa=self.pessoa,
            unidade=self.unidade,
            tipo="PROPRIETARIO",
            data_inicio=date(2026, 1, 1),
            responsavel=True,
        )

    def _client_as(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    @staticmethod
    def _textos_da_pagina(certidao):
        from reportlab.platypus import Paragraph
        from financeiro.pdf_services import _montar_pagina_nada_consta

        return "\n".join(
            flowable.text
            for flowable in _montar_pagina_nada_consta(certidao)
            if isinstance(flowable, Paragraph)
        )

    def test_obter_ultima_cota_paga_usa_pagamento_mais_recente_e_vencimento_da_cota(self):
        from financeiro.cobranca_services import obter_ultima_cota_paga

        # A cota de dezembro tem vencimento mais futuro, porém foi paga antes.
        self.assertLess(self.cota_dezembro.id, self.cota_novembro.id)
        ultima = obter_ultima_cota_paga(self.unidade)
        self.assertEqual(ultima["referencia"], "NOVEMBRO/2026")
        self.assertEqual(ultima["vencimento"], date(2026, 12, 5))
        self.assertEqual(ultima["data_pagamento"], date(2026, 12, 4))
        self.assertEqual(ultima["valor"], Decimal("380.00"))

    def test_ultima_cota_desempata_pelo_maior_vencimento_quando_paga_no_mesmo_dia(self):
        from financeiro.cobranca_services import obter_ultima_cota_paga

        periodo_outubro = PeriodoPrestacao.objects.create(
            condominio=self.condo,
            mes_referencia=date(2026, 10, 1),
            mes_referencia_rotulo="OUTUBRO/2026",
            data_vencimento=date(2026, 11, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.PUBLICADO,
        )
        # Paga no mesmo dia de novembro e tem id maior (criada depois).
        ReceitaCota.objects.create(
            periodo=periodo_outubro,
            unidade=self.unidade,
            mes_referencia=date(2026, 10, 1),
            data_vencimento=date(2026, 11, 5),
            valor_titulo=Decimal("380.00"),
            cota=Decimal("380.00"),
            valor_pago=Decimal("380.00"),
            data_pagamento=date(2026, 12, 4),
            status=ReceitaCota.StatusCota.PAGO,
        )

        ultima = obter_ultima_cota_paga(self.unidade)
        self.assertEqual(ultima["referencia"], "NOVEMBRO/2026")
        self.assertEqual(ultima["vencimento"], date(2026, 12, 5))

    def test_vencimento_exibido_e_o_da_cota_mesmo_quando_periodo_tem_outra_data(self):
        from financeiro.cobranca_services import obter_ultima_cota_paga

        # O período de novembro foi reajustado para 10/12, mas a cota paga
        # continua com vencimento em 05/12/2026.
        self.periodo_novembro.data_vencimento = date(2026, 12, 10)
        self.periodo_novembro.save(update_fields=["data_vencimento"])

        ultima = obter_ultima_cota_paga(self.unidade)
        self.assertEqual(ultima["referencia"], "NOVEMBRO/2026")
        self.assertEqual(ultima["vencimento"], date(2026, 12, 5))

    def test_ultima_cota_ignora_multa_cota_extra_e_outro_debito_pagos_depois(self):
        from financeiro.cobranca_services import obter_ultima_cota_paga

        for tipo, descricao in (
            (ReceitaCota.TipoLancamento.MULTA, "Multa por barulho"),
            (ReceitaCota.TipoLancamento.COTA_EXTRA, "Cota extra pintura"),
            (ReceitaCota.TipoLancamento.OUTRO, "Outro débito"),
        ):
            ReceitaCota.objects.create(
                unidade=self.unidade,
                tipo_lancamento=tipo,
                descricao=descricao,
                mes_referencia=date(2026, 12, 1),
                data_vencimento=date(2026, 12, 20),
                valor_titulo=Decimal("50.00"),
                valor_pago=Decimal("50.00"),
                data_pagamento=date(2026, 12, 10),
                status=ReceitaCota.StatusCota.PAGO,
            )

        ultima = obter_ultima_cota_paga(self.unidade)
        self.assertEqual(ultima["referencia"], "NOVEMBRO/2026")
        self.assertEqual(ultima["vencimento"], date(2026, 12, 5))
        self.assertEqual(ultima["data_pagamento"], date(2026, 12, 4))

    def test_ultima_cota_considera_pagamento_de_periodo_ainda_nao_publicado(self):
        from financeiro.cobranca_services import obter_ultima_cota_paga

        periodo_aberto = PeriodoPrestacao.objects.create(
            condominio=self.condo,
            mes_referencia=date(2027, 1, 1),
            mes_referencia_rotulo="JANEIRO/2027",
            data_vencimento=date(2027, 2, 5),
            data_inicio_prestacao=date(2027, 1, 1),
            data_fim_prestacao=date(2027, 1, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.ABERTO,
        )
        ReceitaCota.objects.create(
            periodo=periodo_aberto,
            unidade=self.unidade,
            mes_referencia=date(2027, 1, 1),
            data_vencimento=date(2027, 2, 5),
            valor_titulo=Decimal("380.00"),
            cota=Decimal("380.00"),
            valor_pago=Decimal("380.00"),
            data_pagamento=date(2026, 12, 15),
            status=ReceitaCota.StatusCota.PAGO,
        )

        ultima = obter_ultima_cota_paga(self.unidade)
        self.assertEqual(ultima["referencia"], "JANEIRO/2027")
        self.assertEqual(ultima["vencimento"], date(2027, 2, 5))
        self.assertEqual(ultima["data_pagamento"], date(2026, 12, 15))

    def test_referencia_usa_mes_da_cota_quando_periodo_aponta_para_outro_mes(self):
        from financeiro.cobranca_services import obter_ultima_cota_paga

        # Cota de janeiro/2027 vinculada por engano a um período de outubro/2026.
        periodo_inconsistente = PeriodoPrestacao.objects.create(
            condominio=self.condo,
            mes_referencia=date(2026, 10, 1),
            mes_referencia_rotulo="OUTUBRO/2026",
            data_vencimento=date(2026, 11, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
            status=PeriodoPrestacao.StatusPeriodo.ABERTO,
        )
        ReceitaCota.objects.create(
            periodo=periodo_inconsistente,
            unidade=self.unidade,
            mes_referencia=date(2027, 1, 1),
            data_vencimento=date(2027, 2, 5),
            valor_titulo=Decimal("380.00"),
            cota=Decimal("380.00"),
            valor_pago=Decimal("380.00"),
            data_pagamento=date(2026, 12, 20),
            status=ReceitaCota.StatusCota.PAGO,
        )

        ultima = obter_ultima_cota_paga(self.unidade)
        self.assertEqual(ultima["referencia"], "JANEIRO/2027")
        self.assertEqual(ultima["vencimento"], date(2027, 2, 5))

    def test_emissao_individual_usa_ultimo_pagamento_e_pdf_mostra_referencia_e_vencimento(self):
        from financeiro.models import CertidaoNadaConsta
        from financeiro.pdf_services import gerar_pdf_nada_consta

        # O período foi reajustado para 10/12; vale o vencimento da cota (05/12).
        self.periodo_novembro.data_vencimento = date(2026, 12, 10)
        self.periodo_novembro.save(update_fields=["data_vencimento"])

        client = self._client_as(self.morador)
        resposta = client.post(
            "/api/financeiro/nada-consta/emitir/",
            {"unidade_id": self.unidade.id},
            format="json",
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        certidao = CertidaoNadaConsta.objects.get(id=resposta.data["certidao"]["id"])
        self.assertEqual(certidao.ultima_cota_referencia, "NOVEMBRO/2026")
        self.assertEqual(certidao.ultima_cota_vencimento, date(2026, 12, 5))

        texto = self._textos_da_pagina(certidao)
        self.assertIn("cota condominial referente ao mês de <b>NOVEMBRO/2026</b>", texto)
        self.assertIn("vencimento em <b>05/12/2026</b>", texto)
        self.assertNotIn("DEZEMBRO/2026", texto)
        self.assertNotIn("05/01/2027", texto)
        self.assertNotIn("10/12/2026", texto)

        pdf = gerar_pdf_nada_consta(certidao)
        self.assertTrue(pdf.startswith(b"%PDF-"))
        download = client.get(resposta.data["download_url"])
        self.assertEqual(download.status_code, status.HTTP_200_OK)
        self.assertTrue(download.content.startswith(b"%PDF-"))

    def test_emissao_consolidada_do_morador_usa_ultimo_pagamento_e_pdf_consolidado(self):
        from financeiro.models import CertidaoNadaConsta

        client = self._client_as(self.morador)
        resposta = client.post(
            "/api/financeiro/nada-consta/morador/consolidado/", {}, format="json",
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED, resposta.data)
        certidao = CertidaoNadaConsta.objects.get(unidade=self.unidade)
        self.assertEqual(resposta.data["ids"], [certidao.id])
        self.assertEqual(certidao.ultima_cota_referencia, "NOVEMBRO/2026")
        self.assertEqual(certidao.ultima_cota_vencimento, date(2026, 12, 5))

        texto = self._textos_da_pagina(certidao)
        self.assertIn("cota condominial referente ao mês de <b>NOVEMBRO/2026</b>", texto)
        self.assertIn("vencimento em <b>05/12/2026</b>", texto)
        self.assertNotIn("DEZEMBRO/2026", texto)
        self.assertNotIn("05/01/2027", texto)

        download = client.get(resposta.data["download_url"])
        self.assertEqual(download.status_code, status.HTTP_200_OK)
        self.assertTrue(download.content.startswith(b"%PDF-"))


class Lote7AContasPorPeriodoTests(TestCase):
    """Lote 7A: exclusão/re-inclusão de contas por período, auditoria, PDF e RBAC."""

    def setUp(self):
        from financeiro.models import AuditLog

        self.AuditLog = AuditLog
        self.condominio = Condominio.objects.create(
            nome="CONDOMÍNIO LOTE 7A",
            endereco="Rua das Contas",
            numero="10",
            bairro="Centro",
            cidade="Salvador",
            uf="BA",
        )
        self.periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 9, 1),
            mes_referencia_rotulo="SETEMBRO/2026",
            data_vencimento=date(2026, 10, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            valor_cota_padrao=Decimal("380.00"),
            saldo_anterior_cc=Decimal("100.00"),
            saldo_anterior_aplicacao=Decimal("200.00"),
            saldo_anterior_porquinho=Decimal("50.00"),
            total_saldo_bancario=Decimal("330.00"),
        )
        self.outro_periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 8, 1),
            mes_referencia_rotulo="AGOSTO/2026",
            data_vencimento=date(2026, 9, 5),
            data_inicio_prestacao=date(2026, 9, 1),
            data_fim_prestacao=date(2026, 9, 30),
            valor_cota_padrao=Decimal("380.00"),
        )
        self.conta_a = ContaBancaria.objects.create(
            condominio=self.condominio,
            banco_nome="Banco A",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE,
            descricao="CC A",
            agencia="0001",
            conta="12345-6",
            ativo=True,
        )
        self.conta_b = ContaBancaria.objects.create(
            condominio=self.condominio,
            banco_nome="Banco B",
            tipo_conta=ContaBancaria.TipoConta.APLICACAO,
            descricao="CDB B",
            agencia="0002",
            conta="98765-4",
            ativo=True,
        )
        self.vinculo_a = PeriodoSaldoConta.objects.create(
            periodo=self.periodo,
            conta=self.conta_a,
            saldo_anterior=Decimal("100.00"),
            saldo_final=Decimal("110.00"),
        )
        self.vinculo_b = PeriodoSaldoConta.objects.create(
            periodo=self.periodo,
            conta=self.conta_b,
            saldo_anterior=Decimal("200.00"),
            saldo_final=Decimal("220.00"),
        )
        self.vinculo_outro = PeriodoSaldoConta.objects.create(
            periodo=self.outro_periodo,
            conta=self.conta_a,
            saldo_anterior=Decimal("90.00"),
            saldo_final=Decimal("100.00"),
        )
        self.admin = Usuario.objects.create_superuser("lote7a-admin", "lote7a@example.com", "pw")
        self.headers = {"HTTP_X_CONDOMINIO_ID": str(self.condominio.id)}

    def _client_as(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def _patch_periodo(self, user, payload, periodo=None):
        periodo = periodo or self.periodo
        return self._client_as(user).patch(
            f"/api/financeiro/periodos/{periodo.id}/",
            payload,
            format="json",
            **self.headers,
        )

    def _textos_pdf(self, periodo):
        from financeiro.services import exportacao_pdf as pdf_module

        textos = []
        tabela_original = pdf_module.Table

        class TabelaSpy(tabela_original):
            def __init__(self, data, *args, **kwargs):
                for linha in data:
                    for celula in linha:
                        if isinstance(celula, str):
                            textos.append(celula)
                        elif hasattr(celula, "text"):
                            textos.append(str(celula.text))
                        elif isinstance(celula, list):
                            for sub in celula:
                                if hasattr(sub, "text"):
                                    textos.append(str(sub.text))
                super().__init__(data, *args, **kwargs)

        with patch.object(pdf_module, "Table", TabelaSpy):
            pdf = exportar_relatorio_pdf(periodo).getvalue()
        self.assertTrue(pdf.startswith(b"%PDF-"))
        return textos

    def test_remover_uma_conta_exclui_apenas_vinculo_do_periodo_e_audita_snapshot(self):
        resposta = self._patch_periodo(
            self.admin,
            {
                "saldos_contas": [
                    {"conta": self.conta_a.id, "saldo_anterior": "100.00", "saldo_final": "110.00"},
                ]
            },
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)

        # Apenas o vínculo do período foi removido; contas e outro período permanecem.
        self.assertFalse(
            PeriodoSaldoConta.objects.filter(periodo=self.periodo, conta=self.conta_b).exists()
        )
        self.assertEqual(
            set(PeriodoSaldoConta.objects.filter(periodo=self.periodo).values_list("conta_id", flat=True)),
            {self.conta_a.id},
        )
        self.assertTrue(ContaBancaria.objects.filter(pk=self.conta_a.id, ativo=True).exists())
        self.assertTrue(ContaBancaria.objects.filter(pk=self.conta_b.id, ativo=True).exists())
        self.assertTrue(
            PeriodoSaldoConta.objects.filter(
                pk=self.vinculo_outro.id,
                periodo=self.outro_periodo,
                conta=self.conta_a,
            ).exists()
        )

        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.saldo_anterior_cc, Decimal("100.00"))
        self.assertEqual(self.periodo.saldo_anterior_aplicacao, Decimal("0.00"))
        self.assertEqual(self.periodo.saldo_anterior_porquinho, Decimal("0.00"))
        self.assertEqual(self.periodo.total_saldo_bancario, Decimal("110.00"))

        log = self.AuditLog.objects.filter(
            entidade="PeriodoPrestacao",
            registro_id=str(self.periodo.id),
            acao="UPDATE",
        ).latest("id")
        self.assertEqual(len(log.dados_anteriores["saldos_contas"]), 2)
        self.assertEqual(
            {item["conta"] for item in log.dados_anteriores["saldos_contas"]},
            {self.conta_a.id, self.conta_b.id},
        )
        self.assertEqual(len(log.dados_novos["saldos_contas"]), 1)
        self.assertEqual(log.dados_novos["saldos_contas"][0]["conta"], self.conta_a.id)

    def test_reincluir_conta_removida_recria_vinculo_sem_erro_de_unicidade(self):
        resposta = self._patch_periodo(
            self.admin,
            {
                "saldos_contas": [
                    {"conta": self.conta_a.id, "saldo_anterior": "100.00", "saldo_final": "110.00"},
                ]
            },
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        self.assertFalse(
            PeriodoSaldoConta.objects.filter(periodo=self.periodo, conta=self.conta_b).exists()
        )

        resposta = self._patch_periodo(
            self.admin,
            {
                "saldos_contas": [
                    {"conta": self.conta_a.id, "saldo_anterior": "100.00", "saldo_final": "110.00"},
                    {"conta": self.conta_b.id, "saldo_anterior": "200.00", "saldo_final": "220.00"},
                ]
            },
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        vinculos = PeriodoSaldoConta.objects.filter(periodo=self.periodo)
        self.assertEqual(vinculos.count(), 2)
        self.assertEqual(
            set(vinculos.values_list("conta_id", flat=True)),
            {self.conta_a.id, self.conta_b.id},
        )
        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.saldo_anterior_cc, Decimal("100.00"))
        self.assertEqual(self.periodo.saldo_anterior_aplicacao, Decimal("200.00"))
        self.assertEqual(self.periodo.total_saldo_bancario, Decimal("330.00"))

    def test_remover_todas_contas_zera_agregados_e_pdf_nao_mostra_linhas_legadas_fake(self):
        resposta = self._patch_periodo(self.admin, {"saldos_contas": []})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK, resposta.data)
        self.assertEqual(PeriodoSaldoConta.objects.filter(periodo=self.periodo).count(), 0)

        self.periodo.refresh_from_db()
        self.assertEqual(self.periodo.saldo_anterior_cc, Decimal("0.00"))
        self.assertEqual(self.periodo.saldo_anterior_aplicacao, Decimal("0.00"))
        self.assertEqual(self.periodo.saldo_anterior_porquinho, Decimal("0.00"))
        self.assertEqual(self.periodo.total_saldo_bancario, Decimal("0.00"))
        self.assertTrue(ContaBancaria.objects.filter(pk=self.conta_a.id, ativo=True).exists())
        self.assertTrue(ContaBancaria.objects.filter(pk=self.conta_b.id, ativo=True).exists())

        textos = self._textos_pdf(self.periodo)
        self.assertTrue(
            any("Nenhuma conta bancária vinculada a este período" in t for t in textos),
            textos,
        )
        self.assertFalse(any("INTER (CONTA CORRENTE)" in t for t in textos), textos)
        self.assertFalse(any("PORQUINHO" in t for t in textos), textos)
        self.assertTrue(any("SALDO ANTERIOR TOTAL" in t for t in textos), textos)

        # Período legado sem PeriodoSaldoConta mas com saldo_anterior_cc > 0 mantém o fallback.
        legado = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 5, 1),
            mes_referencia_rotulo="MAIO/2026",
            data_vencimento=date(2026, 6, 5),
            data_inicio_prestacao=date(2026, 6, 1),
            data_fim_prestacao=date(2026, 6, 30),
            valor_cota_padrao=Decimal("380.00"),
            saldo_anterior_cc=Decimal("500.00"),
            saldo_anterior_aplicacao=Decimal("0.00"),
            saldo_anterior_porquinho=Decimal("0.00"),
            total_saldo_bancario=Decimal("500.00"),
        )
        textos_legado = self._textos_pdf(legado)
        self.assertTrue(
            any("SALDO ANTERIOR INTER (CONTA CORRENTE)" in t for t in textos_legado),
            textos_legado,
        )
        self.assertTrue(
            any("SALDO ANTERIOR INTER (APLICAÇÃO CDB)" in t for t in textos_legado),
            textos_legado,
        )
        self.assertTrue(any("SALDO PORQUINHO (FÉRIAS/13º)" in t for t in textos_legado), textos_legado)
        self.assertFalse(
            any("Nenhuma conta bancária vinculada a este período" in t for t in textos_legado),
            textos_legado,
        )

    def test_patch_em_periodo_fechado_ou_publicado_bloqueia_gestores_e_conselheiro(self):
        perfis = {}
        for codigo, nome in (("SINDICO", "Síndico"), ("SUBSINDICO", "Subsíndico"), ("CONSELHEIRO", "Conselheiro")):
            perfis[codigo], _ = Perfil.objects.get_or_create(codigo=codigo, defaults={"nome": nome})
        usuarios = {}
        for codigo in ("SINDICO", "SUBSINDICO", "CONSELHEIRO"):
            usuario = Usuario.objects.create_user(f"lote7a-{codigo.lower()}", password="pw")
            UsuarioCondominio.objects.create(usuario=usuario, condominio=self.condominio, perfil=perfis[codigo])
            usuarios[codigo] = usuario

        periodos_bloqueados = [
            (
                PeriodoPrestacao.StatusPeriodo.FECHADO,
                date(2026, 7, 1),
                "JULHO/2026",
                date(2026, 8, 5),
                date(2026, 8, 1),
                date(2026, 8, 31),
            ),
            (
                PeriodoPrestacao.StatusPeriodo.PUBLICADO,
                date(2026, 6, 1),
                "JUNHO/2026",
                date(2026, 7, 5),
                date(2026, 7, 1),
                date(2026, 7, 31),
            ),
        ]
        for status_periodo, mes, rotulo, venc, inicio, fim in periodos_bloqueados:
            periodo = PeriodoPrestacao.objects.create(
                condominio=self.condominio,
                mes_referencia=mes,
                mes_referencia_rotulo=rotulo,
                data_vencimento=venc,
                data_inicio_prestacao=inicio,
                data_fim_prestacao=fim,
                valor_cota_padrao=Decimal("380.00"),
                status=status_periodo,
            )
            for codigo in ("SINDICO", "SUBSINDICO"):
                resposta = self._patch_periodo(
                    usuarios[codigo],
                    {"mes_referencia_rotulo": f"{rotulo}-ALTERADO"},
                    periodo=periodo,
                )
                self.assertEqual(
                    resposta.status_code,
                    status.HTTP_400_BAD_REQUEST,
                    (status_periodo, codigo, resposta.data),
                )
                periodo.refresh_from_db()
                self.assertEqual(periodo.mes_referencia_rotulo, rotulo)

            resposta = self._patch_periodo(
                usuarios["CONSELHEIRO"],
                {"mes_referencia_rotulo": f"{rotulo}-ALTERADO"},
                periodo=periodo,
            )
            self.assertEqual(
                resposta.status_code,
                status.HTTP_403_FORBIDDEN,
                (status_periodo, resposta.data),
            )
            periodo.refresh_from_db()
            self.assertEqual(periodo.mes_referencia_rotulo, rotulo)

    def test_periodo_saldo_conta_serializer_expoe_agencia_e_numero_conta(self):
        from financeiro.serializers import PeriodoPrestacaoSerializer, PeriodoSaldoContaSerializer

        dados = PeriodoSaldoContaSerializer(self.vinculo_a).data
        self.assertEqual(dados["conta_agencia"], "0001")
        self.assertEqual(dados["conta_numero"], "12345-6")

        self.periodo.refresh_from_db()
        dados_periodo = PeriodoPrestacaoSerializer(self.periodo).data
        item = next(s for s in dados_periodo["saldos_contas"] if s["conta"] == self.conta_a.id)
        self.assertEqual(item["conta_agencia"], "0001")
        self.assertEqual(item["conta_numero"], "12345-6")


class Lote8AAntecipacoesSaldoConciliadoTests(TestCase):
    """Lote 8A: antecipações (vagas/cotas), saldo conciliado, validações, PDF e Excel."""

    def setUp(self):
        self.condominio = Condominio.objects.create(
            nome="CONDOMÍNIO LOTE 8A",
            cnpj="12.345.678/0001-90",
            endereco="Rua das Antecipações",
            numero="88",
            bairro="Centro",
            cidade="Fortaleza",
            uf="CE",
        )
        self.outro_condominio = Condominio.objects.create(
            nome="OUTRO CONDOMÍNIO 8A",
            endereco="Rua Externa",
        )
        self.unidade_1 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 01")
        self.unidade_2 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 02")
        self.unidade_3 = Unidade.objects.create(condominio=self.condominio, identificador="CASA 03")
        self.unidade_outro = Unidade.objects.create(condominio=self.outro_condominio, identificador="CASA 99")

        self.periodo = PeriodoPrestacao.objects.create(
            condominio=self.condominio,
            mes_referencia=date(2026, 9, 1),
            mes_referencia_rotulo="SETEMBRO/2026",
            data_vencimento=date(2026, 10, 5),
            mes_prox_vencimento="OUTUBRO/2026",
            data_prox_vencimento=date(2026, 11, 5),
            data_inicio_prestacao=date(2026, 10, 1),
            data_fim_prestacao=date(2026, 10, 31),
            data_saldo_bancario=date(2026, 10, 31),
            valor_cota_padrao=Decimal("400.00"),
        )
        self.conta = ContaBancaria.objects.create(
            condominio=self.condominio,
            banco_nome="Banco Inter",
            tipo_conta=ContaBancaria.TipoConta.CORRENTE,
            descricao="Conta Corrente Principal",
        )
        PeriodoSaldoConta.objects.create(
            periodo=self.periodo,
            conta=self.conta,
            saldo_anterior=Decimal("1000.00"),
            saldo_final=Decimal("1900.00"),
        )
        ReceitaCota.objects.create(
            periodo=self.periodo,
            unidade=self.unidade_1,
            numero_ordem=1,
            mes_referencia=date(2026, 9, 1),
            data_vencimento=date(2026, 10, 5),
            valor_titulo=Decimal("400.00"),
            cota=Decimal("400.00"),
            valor_pago=Decimal("400.00"),
            data_pagamento=date(2026, 10, 4),
            status=ReceitaCota.StatusCota.PAGO,
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB,
            descricao="Rendimento CDB Outubro",
            valor=Decimal("50.00"),
            data=date(2026, 10, 15),
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA,
            descricao="Multa atraso regular",
            unidade=self.unidade_1,
            valor=Decimal("30.00"),
            data=date(2026, 10, 16),
        )
        Despesa.objects.create(
            periodo=self.periodo,
            tipo=Despesa.TipoDespesa.FIXA,
            categoria=Despesa.CategoriaDespesa.ENEL,
            descricao="Energia elétrica",
            valor=Decimal("200.00"),
            data_pagamento=date(2026, 10, 10),
        )
        self.admin = Usuario.objects.create_superuser("lote8a-admin", "lote8a@example.com", "pw")
        self.client = APIClient()
        self.client.force_authenticate(self.admin)
        self.headers = {"HTTP_X_CONDOMINIO_ID": str(self.condominio.id)}

    def _textos_pdf(self, periodo):
        from financeiro.services import exportacao_pdf as pdf_module

        linhas = []
        tabela_original = pdf_module.Table

        class TabelaSpy(tabela_original):
            def __init__(self, data, *args, **kwargs):
                for linha in data:
                    textos_linha = []
                    for celula in linha:
                        if isinstance(celula, str):
                            textos_linha.append(celula)
                        elif hasattr(celula, "text"):
                            textos_linha.append(str(celula.text))
                        elif isinstance(celula, list):
                            for sub in celula:
                                if hasattr(sub, "text"):
                                    textos_linha.append(str(sub.text))
                    if textos_linha:
                        linhas.append(textos_linha)
                super().__init__(data, *args, **kwargs)

        with patch.object(pdf_module, "Table", TabelaSpy):
            pdf = exportar_relatorio_pdf(periodo).getvalue()
        self.assertTrue(pdf.startswith(b"%PDF-"))
        return linhas

    def test_sem_antecipacoes_saldo_conciliado_iguala_saldo_mes_individual_e_lote(self):
        from financeiro.services import calcular_totais_periodos_em_lote

        totais = calcular_totais_periodo(self.periodo)
        lote = calcular_totais_periodos_em_lote([self.periodo])[self.periodo.id]
        self.assertEqual(totais, lote)

        # saldo_anterior=1000, cotas=400, extras=80 (CDB 50 + multa 30), despesas=200 => saldo_mes=1280
        self.assertEqual(totais["total_receitas_extras"], Decimal("80.00"))
        self.assertEqual(totais["total_rendimento_cdb"], Decimal("50.00"))
        self.assertEqual(totais["total_receitas_extras_sem_cdb"], Decimal("30.00"))
        self.assertEqual(totais["saldo_mes"], Decimal("1280.00"))
        self.assertEqual(totais["total_aluguel_vaga_antecipada"], Decimal("0.00"))
        self.assertEqual(totais["total_cotas_antecipadas"], Decimal("0.00"))
        self.assertEqual(totais["total_antecipacoes"], Decimal("0.00"))
        self.assertEqual(totais["qtd_aluguel_vaga_antecipada"], 0)
        self.assertEqual(totais["qtd_cotas_antecipadas"], 0)
        self.assertEqual(totais["total_saldo_conciliado"], totais["saldo_mes"])
        self.assertEqual(
            totais["diferenca_saldo"],
            totais["saldo_mes"] - totais["total_saldo_bancario"],
        )

    def test_com_antecipacoes_mantem_saldo_mes_e_concilia_individual_lote_e_endpoint(self):
        from financeiro.services import calcular_totais_periodos_em_lote

        base = calcular_totais_periodo(self.periodo)

        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
            descricao="Vaga antecipada Casa 01",
            unidade=self.unidade_1,
            valor=Decimal("100.00"),
            data=date(2026, 10, 20),
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
            descricao="Vaga antecipada Casa 02",
            unidade=self.unidade_2,
            valor=Decimal("120.00"),
            data=date(2026, 10, 21),
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.COTA_ANTECIPADA,
            descricao="Cota antecipada Nov/2026 Casa 03",
            unidade=self.unidade_3,
            valor=Decimal("400.00"),
            data=date(2026, 10, 25),
        )

        totais = calcular_totais_periodo(self.periodo)
        lote = calcular_totais_periodos_em_lote([self.periodo])[self.periodo.id]
        self.assertEqual(totais, lote)

        # Bloco contábil do mês permanece inalterado
        for campo in (
            "total_receitas_extras",
            "total_rendimento_cdb",
            "total_receitas_extras_sem_cdb",
            "total_receitas",
            "subtotal",
            "saldo_mes",
        ):
            self.assertEqual(totais[campo], base[campo], campo)

        self.assertEqual(totais["total_aluguel_vaga_antecipada"], Decimal("220.00"))
        self.assertEqual(totais["qtd_aluguel_vaga_antecipada"], 2)
        self.assertEqual(totais["total_cotas_antecipadas"], Decimal("400.00"))
        self.assertEqual(totais["qtd_cotas_antecipadas"], 1)
        self.assertEqual(totais["total_antecipacoes"], Decimal("620.00"))
        self.assertEqual(totais["total_saldo_conciliado"], Decimal("1900.00"))
        self.assertEqual(
            totais["total_saldo_conciliado"],
            totais["saldo_mes"] + totais["total_antecipacoes"],
        )
        self.assertEqual(
            totais["diferenca_saldo"],
            totais["total_saldo_conciliado"] - totais["total_saldo_bancario"],
        )
        self.assertEqual(totais["diferenca_saldo"], Decimal("0.00"))
        self.assertEqual(totais["diferenca_em_cotas"], Decimal("0.00"))

        # Endpoint /api/financeiro/periodos/{id}/totais/ espelha exatamente o cálculo
        resp = self.client.get(
            f"/api/financeiro/periodos/{self.periodo.id}/totais/",
            **self.headers,
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.data)
        for chave, valor_esperado in totais.items():
            if isinstance(valor_esperado, Decimal):
                self.assertEqual(Decimal(str(resp.data[chave])), valor_esperado, chave)
            else:
                self.assertEqual(resp.data[chave], valor_esperado, chave)

    def test_api_receitas_extras_valida_antecipacoes_e_preserva_regulares_sem_unidade(self):
        url = "/api/financeiro/receitas-extras/"

        # Antecipação sem unidade -> 400
        for tipo_ant in ReceitaExtra.TIPOS_ANTECIPACAO:
            r = self.client.post(
                url,
                {
                    "periodo": self.periodo.id,
                    "tipo": tipo_ant,
                    "descricao": f"Teste {tipo_ant}",
                    "valor": "100.00",
                    "data": "2026-10-20",
                },
                format="json",
                **self.headers,
            )
            self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST, (tipo_ant, r.data))
            self.assertIn("unidade", r.data)

        # Antecipação com valor <= 0 -> 400
        for valor_invalido in ("0.00", "-10.00"):
            r = self.client.post(
                url,
                {
                    "periodo": self.periodo.id,
                    "tipo": ReceitaExtra.TipoReceitaExtra.COTA_ANTECIPADA,
                    "descricao": "Cota zero ou negativa",
                    "unidade": self.unidade_1.id,
                    "valor": valor_invalido,
                    "data": "2026-10-20",
                },
                format="json",
                **self.headers,
            )
            self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST, (valor_invalido, r.data))
            self.assertIn("valor", r.data)

        # Unidade de outro condomínio -> 400
        r = self.client.post(
            url,
            {
                "periodo": self.periodo.id,
                "tipo": ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
                "descricao": "Unidade externa",
                "unidade": self.unidade_outro.id,
                "valor": "150.00",
                "data": "2026-10-20",
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST, r.data)
        self.assertIn("unidade", r.data)

        # Múltiplas antecipações válidas no mesmo período -> 201
        r1 = self.client.post(
            url,
            {
                "periodo": self.periodo.id,
                "tipo": ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
                "descricao": "Vaga antecipada 1",
                "unidade": self.unidade_1.id,
                "valor": "100.00",
                "data": "2026-10-20",
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED, r1.data)
        r2 = self.client.post(
            url,
            {
                "periodo": self.periodo.id,
                "tipo": ReceitaExtra.TipoReceitaExtra.COTA_ANTECIPADA,
                "descricao": "Cota antecipada 2",
                "unidade": self.unidade_2.id,
                "valor": "400.00",
                "data": "2026-10-21",
            },
            format="json",
            **self.headers,
        )
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED, r2.data)

        # PATCH tentando remover unidade ou zerar valor em antecipação -> 400
        ant_id = r1.data["id"]
        p1 = self.client.patch(f"{url}{ant_id}/", {"unidade": None}, format="json", **self.headers)
        self.assertEqual(p1.status_code, status.HTTP_400_BAD_REQUEST, p1.data)
        self.assertIn("unidade", p1.data)
        p2 = self.client.patch(f"{url}{ant_id}/", {"valor": "0.00"}, format="json", **self.headers)
        self.assertEqual(p2.status_code, status.HTTP_400_BAD_REQUEST, p2.data)
        self.assertIn("valor", p2.data)
        p3 = self.client.patch(
            f"{url}{ant_id}/", {"unidade": self.unidade_outro.id}, format="json", **self.headers
        )
        self.assertEqual(p3.status_code, status.HTTP_400_BAD_REQUEST, p3.data)
        self.assertIn("unidade", p3.data)

        # Tipos regulares sem unidade continuam aceitos (201)
        for tipo_regular in (
            ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA,
            ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB,
            ReceitaExtra.TipoReceitaExtra.OUTRO,
        ):
            rr = self.client.post(
                url,
                {
                    "periodo": self.periodo.id,
                    "tipo": tipo_regular,
                    "descricao": f"Regular {tipo_regular}",
                    "unidade": None,
                    "valor": "25.00",
                    "data": "2026-10-22",
                },
                format="json",
                **self.headers,
            )
            self.assertEqual(rr.status_code, status.HTTP_201_CREATED, (tipo_regular, rr.data))

        # PATCH convertendo regular sem unidade para antecipação sem informar unidade -> 400
        regular_sem_unidade_id = rr.data["id"]
        p_conv = self.client.patch(
            f"{url}{regular_sem_unidade_id}/",
            {"tipo": ReceitaExtra.TipoReceitaExtra.COTA_ANTECIPADA},
            format="json",
            **self.headers,
        )
        self.assertEqual(p_conv.status_code, status.HTTP_400_BAD_REQUEST, p_conv.data)
        self.assertIn("unidade", p_conv.data)

    def test_pdf_e_excel_sem_e_com_antecipacoes_espelham_saldo_conciliado(self):
        from openpyxl import load_workbook

        # --- Cenário 1: sem antecipações ---
        totais_sem = calcular_totais_periodo(self.periodo)
        linhas_pdf_sem = self._textos_pdf(self.periodo)
        textos_pdf_sem = [" | ".join(linha) for linha in linhas_pdf_sem]
        self.assertTrue(
            any("COTAS – (RECEBIMENTO EM ATRASO / ACORDO / OUTROS)" in t for t in textos_pdf_sem),
            textos_pdf_sem,
        )
        self.assertFalse(any("ANTECIPAÇÃO" in t for t in textos_pdf_sem), textos_pdf_sem)
        self.assertFalse(any("ALUGUEL DE VAGAS ANTECIPADAS" in t for t in textos_pdf_sem), textos_pdf_sem)
        self.assertFalse(any("COTAS ANTECIPADAS" in t for t in textos_pdf_sem), textos_pdf_sem)
        self.assertTrue(
            any(
                "TOTAL DO SALDO BANCÁRIO CONCILIADO EM 31/10/2026" in linha[0]
                and "1.280,00" in linha[1]
                for linha in linhas_pdf_sem
                if len(linha) >= 2
            ),
            linhas_pdf_sem,
        )

        wb_sem = load_workbook(io.BytesIO(exportar_relatorio_excel(self.periodo).getvalue()))
        rows_prest_sem = [
            [c.value for c in row] for row in wb_sem["PRESTAÇÃO"].iter_rows()
        ]
        labels_prest_sem = [str(r[0]) for r in rows_prest_sem if r and r[0] is not None]
        self.assertIn("COTAS – (RECEBIMENTO EM ATRASO / ACORDO / OUTROS)", labels_prest_sem)
        self.assertFalse(any("ALUGUEL DE VAGAS ANTECIPADAS" in lbl for lbl in labels_prest_sem))
        self.assertFalse(any("COTAS ANTECIPADAS" in lbl for lbl in labels_prest_sem))
        linha_conc_sem = next(
            r for r in rows_prest_sem
            if r and r[0] == "TOTAL DO SALDO BANCÁRIO CONCILIADO EM 31/10/2026"
        )
        self.assertAlmostEqual(linha_conc_sem[1], float(totais_sem["saldo_mes"]), places=2)
        rows_pag_sem = [[c.value for c in row] for row in wb_sem["PAGAMENTOS"].iter_rows()]
        self.assertFalse(
            any(r and r[0] == "TOTAL ANTECIPAÇÕES" for r in rows_pag_sem),
            rows_pag_sem,
        )

        # --- Cenário 2: com antecipações (2 vagas + 1 cota) ---
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
            descricao="Vaga antecipada Casa 01",
            unidade=self.unidade_1,
            valor=Decimal("100.00"),
            data=date(2026, 10, 20),
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
            descricao="Vaga antecipada Casa 02",
            unidade=self.unidade_2,
            valor=Decimal("120.00"),
            data=date(2026, 10, 21),
        )
        ReceitaExtra.objects.create(
            periodo=self.periodo,
            tipo=ReceitaExtra.TipoReceitaExtra.COTA_ANTECIPADA,
            descricao="Cota antecipada Casa 03",
            unidade=self.unidade_3,
            valor=Decimal("400.00"),
            data=date(2026, 10, 22),
        )

        totais_com = calcular_totais_periodo(self.periodo)
        self.assertEqual(totais_com["total_saldo_conciliado"], Decimal("1900.00"))

        linhas_pdf_com = self._textos_pdf(self.periodo)
        rotulos_pdf_com = [linha[0] for linha in linhas_pdf_com if linha]
        idx_saldo = rotulos_pdf_com.index("SALDO CONTÁBIL DO MÊS")
        idx_vaga = rotulos_pdf_com.index("ALUGUEL DE VAGAS ANTECIPADAS (2 UN.) (+)")
        idx_cota = rotulos_pdf_com.index("COTAS ANTECIPADAS (1 UN.) (+)")
        idx_conc = rotulos_pdf_com.index("TOTAL DO SALDO BANCÁRIO CONCILIADO EM 31/10/2026")
        self.assertTrue(idx_saldo < idx_vaga < idx_cota < idx_conc)
        self.assertIn("220,00", linhas_pdf_com[idx_vaga][1])
        self.assertIn("400,00", linhas_pdf_com[idx_cota][1])
        self.assertIn("1.900,00", linhas_pdf_com[idx_conc][1])

        wb_com = load_workbook(io.BytesIO(exportar_relatorio_excel(self.periodo).getvalue()))
        rows_prest_com = [
            [c.value for c in row] for row in wb_com["PRESTAÇÃO"].iter_rows()
        ]
        rotulos_excel = [r[0] for r in rows_prest_com if r]
        ix_saldo_x = rotulos_excel.index("SALDO MÊS")
        ix_vaga_x = rotulos_excel.index("ALUGUEL DE VAGAS ANTECIPADAS (2 UN.) (+)")
        ix_cota_x = rotulos_excel.index("COTAS ANTECIPADAS (1 UN.) (+)")
        ix_conc_x = rotulos_excel.index("TOTAL DO SALDO BANCÁRIO CONCILIADO EM 31/10/2026")
        self.assertTrue(ix_saldo_x < ix_vaga_x < ix_cota_x < ix_conc_x)
        self.assertAlmostEqual(rows_prest_com[ix_vaga_x][1], 220.00, places=2)
        self.assertAlmostEqual(rows_prest_com[ix_cota_x][1], 400.00, places=2)
        self.assertAlmostEqual(
            rows_prest_com[ix_conc_x][1], float(totais_com["total_saldo_conciliado"]), places=2
        )

        # Aba PAGAMENTOS separa TOTAL OUTRAS RECEITAS de TOTAL ANTECIPAÇÕES
        rows_pag_com = [[c.value for c in row] for row in wb_com["PAGAMENTOS"].iter_rows()]
        linha_outras = next(r for r in rows_pag_com if r and r[0] == "TOTAL OUTRAS RECEITAS")
        linha_ant_hdr = next(
            r for r in rows_pag_com if r and r[0] == "ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA)"
        )
        linha_ant_tot = next(r for r in rows_pag_com if r and r[0] == "TOTAL ANTECIPAÇÕES")
        self.assertAlmostEqual(linha_outras[5], float(totais_com["total_receitas_extras"]), places=2)
        self.assertEqual(linha_ant_hdr[:3], ["ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA)", "TIPO", "UNIDADE"])
        self.assertAlmostEqual(linha_ant_tot[5], float(totais_com["total_antecipacoes"]), places=2)
        descricoes_pag = [r[0] for r in rows_pag_com if r and r[0]]
        self.assertIn("Vaga antecipada Casa 01", descricoes_pag)
        self.assertIn("Cota antecipada Casa 03", descricoes_pag)
        self.assertLess(
            descricoes_pag.index("TOTAL OUTRAS RECEITAS"),
            descricoes_pag.index("ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA)"),
        )
        self.assertLess(
            descricoes_pag.index("ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA)"),
            descricoes_pag.index("TOTAL ANTECIPAÇÕES"),
        )
