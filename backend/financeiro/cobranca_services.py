"""
Serviços de cálculo de encargos de inadimplência (multa e juros)
e consolidação de débitos por unidade condominial.
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from django.db import transaction
from django.utils import timezone
from django.db.models import Q, Prefetch
from django.core.exceptions import ValidationError
from financeiro.models import (
    ReceitaCota,
    ParametroCobranca,
    ReceitaExtra,
    PeriodoPrestacao,
    AuditLog
)
from financeiro.models import AcordoDescontoCota
from core.models import Unidade, Condominio, VinculoPessoaUnidade, CargoCondominial, ConfiguracaoSMTP
from core.audit import registrar_auditoria
from .exceptions import ConflitoEstadoFinanceiroError


def obter_parametro_para_vencimento(condominio, data_vencimento):
    """
    Busca o parâmetro de cobrança que estava em vigor na data de vencimento informada (Opção A).
    Critério: data_inicio <= data_vencimento AND (data_fim >= data_vencimento OR data_fim IS NULL).
    Caso não exista parâmetro específico para a data, busca o mais antigo ou mais recente, ou cria padrão.
    """
    # 1. Tenta vigência exata
    param = ParametroCobranca.objects.filter(
        condominio=condominio,
        data_inicio__lte=data_vencimento
    ).filter(
        Q(data_fim__gte=data_vencimento) | Q(data_fim__isnull=True)
    ).order_by("-data_inicio").first()

    if param:
        return param

    # 2. Se a data for mais antiga que a primeira vigência cadastrada, pega a mais antiga
    param_antigo = ParametroCobranca.objects.filter(
        condominio=condominio
    ).order_by("data_inicio").first()

    if param_antigo:
        return param_antigo

    # 3. Fallback: cria o primeiro parâmetro padrão
    param_padrao, _ = ParametroCobranca.objects.get_or_create(
        condominio=condominio,
        data_inicio=date(2024, 1, 1),
        defaults={
            "tipo_multa": ParametroCobranca.TipoMulta.FIXO,
            "valor_multa": Decimal("10.00"),
            "percentual_juros_dia": Decimal("0.0024"),
        }
    )
    return param_padrao


def _resolver_parametro_em_memoria(parametros_ordenados_desc, data_ref):
    for parametro in parametros_ordenados_desc:
        if parametro.data_inicio <= data_ref and (parametro.data_fim is None or parametro.data_fim >= data_ref):
            return parametro
    return parametros_ordenados_desc[-1] if parametros_ordenados_desc else None


def calcular_encargos_cota(cota, data_corte=None, parametro=None, acordos_prefetched=None):
    """
    Calcula multa e juros atualizados para uma ReceitaCota até a data_corte.
    Utiliza o parâmetro em vigor na DATA DE VENCIMENTO da cota (Opção A).
    Retorna um dicionário com os detalhes calculados.
    """
    if data_corte is None:
        data_corte = date.today()

    vencimento = cota.periodo.data_vencimento if cota.periodo_id else cota.data_vencimento
    rotulo_periodo = cota.rotulo_referencia
    dias_atraso = (data_corte - vencimento).days

    if dias_atraso <= 0:
        return {
            "cota_id": cota.id,
            "periodo_rotulo": rotulo_periodo,
            "tipo_lancamento": cota.tipo_lancamento,
            "tipo_lancamento_display": cota.get_tipo_lancamento_display(),
            "avulso": cota.periodo_id is None,
            "vencimento": vencimento,
            "data_atualizacao": data_corte,
            "dias_atraso": 0,
            "taxa": cota.valor_titulo,
            "multa": Decimal("0.00"),
            "juros": Decimal("0.00"),
            "total": cota.valor_titulo,
            "tem_acordo": False,
            "valor_acordo": None,
            "observacao": cota.observacao or "",
        }

    if parametro is None:
        condominio = cota.periodo.condominio if cota.periodo_id else cota.unidade.condominio
        parametro = obter_parametro_para_vencimento(condominio, vencimento)

    # Verifica se há acordo pendente ou quitado
    if acordos_prefetched is not None:
        acordo_ativo = acordos_prefetched[0] if acordos_prefetched else None
    else:
        prefetched = getattr(cota, "acordos_ativos_prefetched", None)
        acordo_ativo = prefetched[0] if prefetched else None
        if prefetched is None:
            acordo_ativo = cota.acordos.exclude(status="CANCELADO").order_by("-created_at").first()

    taxa = cota.valor_titulo

    # Multa baseada no parâmetro histórico da cota
    if parametro.tipo_multa == ParametroCobranca.TipoMulta.FIXO:
        multa = parametro.valor_multa
    else:
        multa = (taxa * (parametro.valor_multa / Decimal("100.00"))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    # Juros pro-rata die: taxa * (fator_dia * dias)
    fator_juros = parametro.percentual_juros_dia * Decimal(str(dias_atraso))
    juros = (taxa * fator_juros).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    total_calculado = taxa + multa + juros

    obs = cota.observacao or ""
    if acordo_ativo:
        total_a_pagar = acordo_ativo.valor_acordado
        obs_acordo = f"Acordo #{acordo_ativo.id}: R$ {acordo_ativo.valor_acordado} ({acordo_ativo.get_status_display()})"
        obs = f"{obs} | {obs_acordo}" if obs else obs_acordo
    else:
        total_a_pagar = total_calculado

    return {
        "cota_id": cota.id,
        "periodo_rotulo": rotulo_periodo,
        "tipo_lancamento": cota.tipo_lancamento,
        "tipo_lancamento_display": cota.get_tipo_lancamento_display(),
        "avulso": cota.periodo_id is None,
        "vencimento": vencimento,
        "data_atualizacao": data_corte,
        "dias_atraso": dias_atraso,
        "taxa": taxa,
        "multa": multa,
        "juros": juros,
        "total_calculado": total_calculado,
        "total": total_a_pagar,
        "tem_acordo": bool(acordo_ativo),
        "valor_acordo": acordo_ativo.valor_acordado if acordo_ativo else None,
        "observacao": obs,
        "parametro_utilizado": {
            "id": parametro.id,
            "data_inicio": parametro.data_inicio,
            "data_fim": parametro.data_fim,
            "tipo_multa": parametro.tipo_multa,
            "valor_multa": parametro.valor_multa,
            "percentual_juros_dia": parametro.percentual_juros_dia,
        }
    }


def obter_responsaveis_unidade(unidade, vinculos_list=None):
    """
    Retorna o nome, CPF e e-mail dos responsáveis/proprietários da unidade.
    """
    if vinculos_list is not None:
        vinculos = vinculos_list
    else:
        vinculos = list(VinculoPessoaUnidade.objects.filter(
            unidade=unidade,
            data_fim__isnull=True
        ).select_related("pessoa").order_by("-responsavel", "tipo"))

    if not vinculos:
        return {
            "nome": f"Proprietário da {unidade.identificador}",
            "cpf": "",
            "email": "",
            "telefone": "",
            "vinculos": [],
        }

    # Prioriza o responsável financeiro ou proprietário
    principal = next((v for v in vinculos if v.responsavel), None) or next((v for v in vinculos if v.tipo == "PROPRIETARIO"), None) or vinculos[0]
    pessoa = principal.pessoa

    emails = [v.pessoa.email for v in vinculos if v.pessoa.email]
    telefones = [v.pessoa.telefone.strip() for v in vinculos if v.pessoa.telefone and v.pessoa.telefone.strip()]
    
    return {
        "nome": pessoa.nome,
        "cpf": pessoa.cpf or "",
        "email": pessoa.email or (emails[0] if emails else ""),
        "emails_todos": list(set(emails)),
        "telefone": (pessoa.telefone or "").strip() or (telefones[0] if telefones else ""),
        "telefones_todos": list(dict.fromkeys(telefones)),
        "vinculos": [
            {
                "nome": v.pessoa.nome,
                "cpf": v.pessoa.cpf or "",
                "email": v.pessoa.email or "",
                "telefone": v.pessoa.telefone or "",
                "tipo": v.get_tipo_display(),
                "responsavel": v.responsavel,
            }
            for v in vinculos
        ],
    }


def obter_extrato_inadimplencia_unidade(unidade, data_corte=None):
    """
    Gera o extrato de débitos vencidos de uma unidade até a data_corte.
    """
    if data_corte is None:
        data_corte = date.today()

    # Busca parâmetro de comunicação vigente atual para textos padrão
    parametro_atual = ParametroCobranca.objects.filter(
        condominio=unidade.condominio,
        data_inicio__lte=data_corte
    ).filter(
        Q(data_fim__gte=data_corte) | Q(data_fim__isnull=True)
    ).order_by("-data_inicio").first()

    if not parametro_atual:
        parametro_atual = ParametroCobranca.objects.filter(
            condominio=unidade.condominio
        ).order_by("-data_inicio").first()

    # Busca cotas/débitos PENDENTES vencidos (tanto vinculados a período quanto avulsos/multas)
    cotas_pendentes = ReceitaCota.objects.filter(
        unidade=unidade,
        status="PENDENTE",
        isento=False,
    ).filter(
        Q(periodo__isnull=False, periodo__data_vencimento__lt=data_corte)
        | Q(periodo__isnull=True, data_vencimento__lt=data_corte)
    ).select_related("periodo").order_by("data_vencimento", "id")

    itens = []
    total_taxa = Decimal("0.00")
    total_multa = Decimal("0.00")
    total_juros = Decimal("0.00")
    total_geral = Decimal("0.00")

    for i, cota in enumerate(cotas_pendentes, start=1):
        # Cada cota calcula encargos com base no parâmetro histórico do seu vencimento
        detalhe = calcular_encargos_cota(cota, data_corte=data_corte)
        detalhe["item"] = i
        itens.append(detalhe)

        total_taxa += detalhe["taxa"]
        total_multa += detalhe["multa"]
        total_juros += detalhe["juros"]
        total_geral += detalhe["total"]

    responsavel = obter_responsaveis_unidade(unidade)
    esta_em_dia = len(itens) == 0
    limite_aj = parametro_atual.qtd_parcelas_ajuizamento if parametro_atual else 6

    DEFAULT_OBS_PRAZO = "O PRAZO PARA NEGOCIAÇÃO OU RENEGOCIAÇÃO DE DÍVIDAS ENCERRA-SE NO FINAL DESTE MÊS."
    DEFAULT_OBS_PROTESTO = "OS TÍTULOS VENCIDOS E NÃO PAGOS SERÃO PROTESTADOS."
    DEFAULT_OBS_AJUIZAMENTO = "DÉBITOS COM 6 (SEIS) OU MAIS PARCELAS EM ATRASO ESTÃO SUJEITOS A AJUIZAMENTO."

    partes_end = [p for p in [unidade.condominio.endereco, f"nº {unidade.condominio.numero}" if unidade.condominio.numero else ""] if p]
    end_completo = ", ".join(partes_end)
    if unidade.condominio.bairro:
        end_completo += f" – {unidade.condominio.bairro}"
    if unidade.condominio.cidade:
        uf_part = f"/{unidade.condominio.uf}" if unidade.condominio.uf else ""
        end_completo += f" - {unidade.condominio.cidade}{uf_part}"

    return {
        "condominio": {
            "id": unidade.condominio.id,
            "nome": unidade.condominio.nome,
            "cnpj": unidade.condominio.cnpj or "",
            "endereco": end_completo.strip(" -–,"),
        },
        "unidade": {
            "id": unidade.id,
            "identificador": unidade.identificador,
            "bloco_torre": unidade.bloco_torre or "",
        },
        "responsavel": responsavel,
        "data_atualizacao": data_corte,
        "esta_em_dia": esta_em_dia,
        "qtd_titulos": len(itens),
        "sujeito_ajuizamento": len(itens) >= limite_aj,
        "itens": itens,
        "totais": {
            "taxa": total_taxa,
            "multa": total_multa,
            "juros": total_juros,
            "total_geral": total_geral,
        },
        "parametro": {
            "prazo_negociacao_info": (parametro_atual.prazo_negociacao_info if parametro_atual and parametro_atual.prazo_negociacao_info else DEFAULT_OBS_PRAZO),
            "aviso_protesto_info": (parametro_atual.aviso_protesto_info if parametro_atual and parametro_atual.aviso_protesto_info else DEFAULT_OBS_PROTESTO),
            "aviso_ajuizamento_info": (parametro_atual.aviso_ajuizamento_info if parametro_atual and parametro_atual.aviso_ajuizamento_info else DEFAULT_OBS_AJUIZAMENTO),
            "email_cobranca": (parametro_atual.email_cobranca if parametro_atual else "") or getattr(getattr(unidade.condominio, "configuracao_smtp", None), "email_remetente", "") or "",
            "telefone_cobranca": parametro_atual.telefone_cobranca if parametro_atual else "",
            "mensagem_email_padrao": parametro_atual.mensagem_email_padrao if parametro_atual else "",
        }
    }


def obter_extrato_consolidado_unidades(unidades, data_corte=None):
    """
    Gera o extrato de débitos consolidado ('Tudo Junto') para um conjunto de unidades de um mesmo morador.
    """
    if data_corte is None:
        data_corte = date.today()

    if not unidades:
        return None

    primeira_unidade = unidades[0]
    condominio = primeira_unidade.condominio
    responsavel = obter_responsaveis_unidade(primeira_unidade)

    # Busca parâmetro de comunicação vigente atual
    parametro_atual = ParametroCobranca.objects.filter(
        condominio=condominio,
        data_inicio__lte=data_corte
    ).filter(
        Q(data_fim__gte=data_corte) | Q(data_fim__isnull=True)
    ).order_by("-data_inicio").first()

    todas_unidades = list(unidades)
    condominio_ids = {u.condominio_id for u in todas_unidades}
    parametros_por_condominio = {}
    for parametro in ParametroCobranca.objects.filter(condominio_id__in=condominio_ids).order_by("-data_inicio"):
        parametros_por_condominio.setdefault(parametro.condominio_id, []).append(parametro)
    unidade_ids = [u.id for u in todas_unidades]
    cotas = list(ReceitaCota.objects.filter(
        unidade_id__in=unidade_ids, status="PENDENTE", isento=False
    ).filter(
        Q(periodo__isnull=False, periodo__data_vencimento__lt=data_corte)
        | Q(periodo__isnull=True, data_vencimento__lt=data_corte)
    ).select_related("periodo", "unidade", "unidade__condominio").prefetch_related(Prefetch(
        "acordos", queryset=AcordoDescontoCota.objects.exclude(status="CANCELADO").order_by("-created_at"),
        to_attr="acordos_ativos_prefetched"
    )).order_by("unidade__identificador", "data_vencimento", "id"))
    vinculos_por_unidade = {}
    if unidade_ids:
        for vinculo in VinculoPessoaUnidade.objects.filter(
            unidade_id__in=unidade_ids, data_fim__isnull=True
        ).select_related("pessoa").order_by("-responsavel", "tipo"):
            vinculos_por_unidade.setdefault(vinculo.unidade_id, []).append(vinculo)
    cotas_por_unidade = {}
    for cota in cotas:
        cotas_por_unidade.setdefault(cota.unidade_id, []).append(cota)

    itens_consolidados = []
    total_taxa = Decimal("0.00")
    total_multa = Decimal("0.00")
    total_juros = Decimal("0.00")
    total_geral = Decimal("0.00")
    item_idx = 1
    unidades_com_debito = []
    unidades_em_dia = []
    parametro_atual = _resolver_parametro_em_memoria(parametros_por_condominio.get(condominio.id, []), data_corte)
    for u in todas_unidades:
        parametro_u = _resolver_parametro_em_memoria(parametros_por_condominio.get(u.condominio_id, []), data_corte)
        cotas_u = cotas_por_unidade.get(u.id, [])
        responsavel_u = obter_responsaveis_unidade(u, vinculos_list=vinculos_por_unidade.get(u.id, []))
        itens_u = []
        for cota in cotas_u:
            venc = cota.periodo.data_vencimento if cota.periodo_id else cota.data_vencimento
            detalhe = calcular_encargos_cota(cota, data_corte=data_corte, parametro=_resolver_parametro_em_memoria(parametros_por_condominio.get(u.condominio_id, []), venc))
            detalhe["item"] = len(itens_u) + 1
            itens_u.append(detalhe)
        if not itens_u:
            unidades_em_dia.append(u)
            continue
        unidades_com_debito.append(u)
        for it in itens_u:
            it_copia = dict(it)
            it_copia["item"] = item_idx
            it_copia["observacao"] = f"{u.identificador} | {it.get('observacao') or ''}".strip(" |")
            itens_consolidados.append(it_copia)
            item_idx += 1
            total_taxa += it_copia["taxa"]
            total_multa += it_copia["multa"]
            total_juros += it_copia["juros"]
            total_geral += it_copia["total"]
    responsavel = obter_responsaveis_unidade(primeira_unidade, vinculos_list=vinculos_por_unidade.get(primeira_unidade.id, []))

    nomes_todas_unidades = ", ".join(u.identificador for u in unidades)
    nomes_devedoras = ", ".join(u.identificador for u in unidades_com_debito) if unidades_com_debito else "Nenhuma"
    nomes_em_dia = ", ".join(u.identificador for u in unidades_em_dia) if unidades_em_dia else "Nenhuma"

    limite_aj = parametro_atual.qtd_parcelas_ajuizamento if parametro_atual else 6

    DEFAULT_OBS_PRAZO = "O PRAZO PARA NEGOCIAÇÃO OU RENEGOCIAÇÃO DE DÍVIDAS ENCERRA-SE NO FINAL DESTE MÊS."
    DEFAULT_OBS_PROTESTO = "OS TÍTULOS VENCIDOS E NÃO PAGOS SERÃO PROTESTADOS."
    DEFAULT_OBS_AJUIZAMENTO = "DÉBITOS COM 6 (SEIS) OU MAIS PARCELAS EM ATRASO ESTÃO SUJEITOS A AJUIZAMENTO."

    partes_end = [p for p in [condominio.endereco, f"nº {condominio.numero}" if condominio.numero else ""] if p]
    end_completo = ", ".join(partes_end)
    if condominio.bairro:
        end_completo += f" – {condominio.bairro}"
    if condominio.cidade:
        uf_part = f"/{condominio.uf}" if condominio.uf else ""
        end_completo += f" - {condominio.cidade}{uf_part}"

    return {
        "condominio": {
            "id": condominio.id,
            "nome": condominio.nome,
            "cnpj": condominio.cnpj or "",
            "endereco": end_completo.strip(" -–,"),
        },
        "unidade": {
            "id": None,
            "identificador": nomes_todas_unidades,
            "bloco_torre": "",
        },
        "multi_unidades": True,
        "unidades_com_debito_nomes": nomes_devedoras,
        "unidades_em_dia_nomes": nomes_em_dia,
        "qtd_unidades_total": len(unidades),
        "qtd_unidades_com_debito": len(unidades_com_debito),
        "qtd_unidades_em_dia": len(unidades_em_dia),
        "responsavel": responsavel,
        "data_atualizacao": data_corte,
        "esta_em_dia": len(itens_consolidados) == 0,
        "qtd_titulos": len(itens_consolidados),
        "sujeito_ajuizamento": len(itens_consolidados) >= limite_aj,
        "itens": itens_consolidados,
        "totais": {
            "taxa": total_taxa,
            "multa": total_multa,
            "juros": total_juros,
            "total_geral": total_geral,
        },
        "parametro": {
            "prazo_negociacao_info": (parametro_atual.prazo_negociacao_info if parametro_atual and parametro_atual.prazo_negociacao_info else DEFAULT_OBS_PRAZO),
            "aviso_protesto_info": (parametro_atual.aviso_protesto_info if parametro_atual and parametro_atual.aviso_protesto_info else DEFAULT_OBS_PROTESTO),
            "aviso_ajuizamento_info": (parametro_atual.aviso_ajuizamento_info if parametro_atual and parametro_atual.aviso_ajuizamento_info else DEFAULT_OBS_AJUIZAMENTO),
            "email_cobranca": (parametro_atual.email_cobranca if parametro_atual else "") or getattr(getattr(condominio, "configuracao_smtp", None), "email_remetente", "") or "",
            "telefone_cobranca": parametro_atual.telefone_cobranca if parametro_atual else "",
            "mensagem_email_padrao": parametro_atual.mensagem_email_padrao if parametro_atual else "",
        }
    }


def obter_relatorio_geral_inadimplencia(condominio, data_corte=None):
    """Gera o relat?rio de inadimpl?ncia de todo o condom?nio com resumo por unidade."""
    if data_corte is None:
        data_corte = date.today()

    total_unidades = Unidade.objects.filter(condominio=condominio).count()
    parametros_lista = list(
        ParametroCobranca.objects.filter(condominio=condominio).order_by("-data_inicio")
    )
    smtp_email = ConfiguracaoSMTP.objects.filter(condominio=condominio).values_list(
        "email_remetente", flat=True
    ).first() or ""
    cotas_vencidas = list(
        ReceitaCota.objects.filter(
            unidade__condominio=condominio, status="PENDENTE", isento=False
        ).filter(
            Q(periodo__isnull=False, periodo__data_vencimento__lt=data_corte)
            | Q(periodo__isnull=True, data_vencimento__lt=data_corte)
        ).select_related("periodo", "unidade", "unidade__condominio").prefetch_related(
            Prefetch(
                "acordos",
                queryset=AcordoDescontoCota.objects.exclude(status="CANCELADO").order_by("-created_at"),
                to_attr="acordos_ativos_prefetched",
            )
        ).order_by("unidade__identificador", "data_vencimento", "id")
    )

    if cotas_vencidas and not parametros_lista:
        parametros_lista = [obter_parametro_para_vencimento(condominio, data_corte)]

    cotas_por_unidade = {}
    for cota in cotas_vencidas:
        cotas_por_unidade.setdefault(cota.unidade_id, []).append(cota)
    unidades_devedoras_ids = set(cotas_por_unidade)
    vinculos_por_unidade = {}
    if unidades_devedoras_ids:
        vinculos = VinculoPessoaUnidade.objects.filter(
            unidade_id__in=unidades_devedoras_ids, data_fim__isnull=True
        ).select_related("pessoa").order_by("-responsavel", "tipo")
        for vinculo in vinculos:
            vinculos_por_unidade.setdefault(vinculo.unidade_id, []).append(vinculo)

    devedores = []
    total_geral_taxas = Decimal("0.00")
    total_geral_multas = Decimal("0.00")
    total_geral_juros = Decimal("0.00")
    total_geral_saldo = Decimal("0.00")
    total_titulos_geral = 0
    unidades = {c.unidade_id: c.unidade for c in cotas_vencidas}
    for unidade_id, cotas in cotas_por_unidade.items():
        unidade = unidades[unidade_id]
        parametro_atual = _resolver_parametro_em_memoria(parametros_lista, data_corte)
        itens = []
        taxas = multas = juros = saldo = Decimal("0.00")
        for i, cota in enumerate(cotas, start=1):
            vencimento = cota.periodo.data_vencimento if cota.periodo_id else cota.data_vencimento
            parametro = _resolver_parametro_em_memoria(parametros_lista, vencimento)
            detalhe = calcular_encargos_cota(cota, data_corte=data_corte, parametro=parametro)
            detalhe["item"] = i
            itens.append(detalhe)
            taxas += detalhe["taxa"]
            multas += detalhe["multa"]
            juros += detalhe["juros"]
            saldo += detalhe["total"]
        responsavel = obter_responsaveis_unidade(unidade, vinculos_list=vinculos_por_unidade.get(unidade_id, []))
        limite_aj = parametro_atual.qtd_parcelas_ajuizamento if parametro_atual else 6
        endereco = ", ".join(p for p in [condominio.endereco, f"n? {condominio.numero}" if condominio.numero else ""] if p)
        if condominio.bairro:
            endereco += f" ? {condominio.bairro}"
        if condominio.cidade:
            endereco += f" - {condominio.cidade}{f'/{condominio.uf}' if condominio.uf else ''}"
        devedores.append({
            "condominio": {"id": condominio.id, "nome": condominio.nome, "cnpj": condominio.cnpj or "", "endereco": endereco.strip(" -?,")},
            "unidade": {"id": unidade.id, "identificador": unidade.identificador, "bloco_torre": unidade.bloco_torre or ""},
            "responsavel": responsavel, "data_atualizacao": data_corte,
            "esta_em_dia": False, "qtd_titulos": len(itens), "sujeito_ajuizamento": len(itens) >= limite_aj,
            "itens": itens, "totais": {"taxa": taxas, "multa": multas, "juros": juros, "total_geral": saldo},
            "parametro": {
                "prazo_negociacao_info": parametro_atual.prazo_negociacao_info if parametro_atual and parametro_atual.prazo_negociacao_info else "O PRAZO PARA NEGOCIA??O OU RENEGOCIA??O DE D?VIDAS ENCERRA-SE NO FINAL DESTE M?S.",
                "aviso_protesto_info": parametro_atual.aviso_protesto_info if parametro_atual and parametro_atual.aviso_protesto_info else "OS T?TULOS VENCIDOS E N?O PAGOS SER?O PROTESTADOS.",
                "aviso_ajuizamento_info": parametro_atual.aviso_ajuizamento_info if parametro_atual and parametro_atual.aviso_ajuizamento_info else "D?BITOS COM 6 (SEIS) OU MAIS PARCELAS EM ATRASO EST?O SUJEITOS A AJUIZAMENTO.",
                "email_cobranca": (parametro_atual.email_cobranca if parametro_atual else "") or smtp_email,
                "telefone_cobranca": parametro_atual.telefone_cobranca if parametro_atual else "",
                "mensagem_email_padrao": parametro_atual.mensagem_email_padrao if parametro_atual else "",
            },
        })
        total_geral_taxas += taxas; total_geral_multas += multas; total_geral_juros += juros
        total_geral_saldo += saldo; total_titulos_geral += len(itens)

    return {
        "condominio": {"id": condominio.id, "nome": condominio.nome, "cnpj": condominio.cnpj or ""},
        "data_atualizacao": data_corte,
        "total_unidades": total_unidades,
        "total_inadimplentes": len(devedores),
        "taxa_inadimplencia_percentual": round((len(devedores) / total_unidades) * 100, 2) if total_unidades else 0,
        "devedores": devedores,
        "totais_consolidados": {"total_taxas": total_geral_taxas, "total_multas": total_geral_multas, "total_juros": total_geral_juros, "total_saldo_devedor": total_geral_saldo, "total_titulos": total_titulos_geral},
    }


def obter_sindico_ativo(condominio):
    """
    Retorna os dados do síndico ativo para a assinatura e emissão da certidão.
    """
    cargo = CargoCondominial.objects.filter(
        condominio=condominio,
        cargo=CargoCondominial.TipoCargo.SINDICO,
        ativo=True,
        data_fim__isnull=True
    ).select_related("pessoa").first()

    if not cargo:
        return {
            "nome": "ADMINISTRAÇÃO DO CONDOMÍNIO",
            "cpf": "",
            "endereco": f"{condominio.endereco}, {condominio.numero}",
        }

    pessoa = cargo.pessoa
    # Tenta descobrir a unidade onde o síndico mora
    vinculo = VinculoPessoaUnidade.objects.filter(
        pessoa=pessoa,
        unidade__condominio=condominio,
        data_fim__isnull=True
    ).select_related("unidade").first()

    casa_info = f", {vinculo.unidade.identificador}" if vinculo else ""
    endereco_sindico = f"{condominio.endereco}, {condominio.numero}{casa_info}"

    return {
        "nome": pessoa.nome,
        "cpf": pessoa.cpf or "",
        "endereco": endereco_sindico,
    }


_MESES_REFERENCIA = (
    "JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO",
    "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO",
)


def _rotulo_mes_referencia(data_ref):
    """Formata a data de referência da cota como MÊS/ANO (ex.: NOVEMBRO/2026)."""
    return f"{_MESES_REFERENCIA[data_ref.month - 1]}/{data_ref.year}"


def _referencia_cota_paga(cota):
    """
    Monta a referência exibida no Nada Consta a partir da cota efetivamente paga.

    Usa a descrição própria da cota quando existe. Sem descrição, aproveita o
    rótulo do período somente se o período aponta para o mesmo mês/ano do
    mes_referencia da cota; se o período divergir (ou não existir), gera o
    rótulo a partir do mes_referencia da própria cota.
    """
    if cota.descricao:
        return cota.descricao
    if cota.periodo_id and cota.periodo.mes_referencia and cota.mes_referencia:
        ref_periodo = cota.periodo.mes_referencia
        ref_cota = cota.mes_referencia
        if (ref_periodo.year, ref_periodo.month) == (ref_cota.year, ref_cota.month):
            rotulo_periodo = (cota.periodo.mes_referencia_rotulo or "").strip()
            if rotulo_periodo:
                return rotulo_periodo
    if cota.mes_referencia:
        return _rotulo_mes_referencia(cota.mes_referencia)
    return cota.rotulo_referencia


def obter_ultima_cota_paga(unidade):
    """
    Busca a última cota condominial paga da unidade para constar no Nada Consta.

    Critério: maior data de pagamento (o pagamento mais recente). Em empate,
    vence a cota de vencimento mais recente e, por fim, o maior id. O vencimento
    retornado é sempre o da própria cota, nunca o do período.

    Considera apenas lançamentos do tipo COTA: a declaração cita a cota
    condominial, então multas, cotas extras e outros débitos pagos depois não
    substituem a cota. Não exige período PUBLICADO: o Nada Consta registra o
    último pagamento real da unidade, mesmo de período ainda em conferência.
    """
    cota_paga = ReceitaCota.objects.filter(
        unidade=unidade,
        tipo_lancamento=ReceitaCota.TipoLancamento.COTA,
        status=ReceitaCota.StatusCota.PAGO,
        data_pagamento__isnull=False,
    ).select_related("periodo").order_by(
        "-data_pagamento", "-data_vencimento", "-id"
    ).first()

    if cota_paga:
        return {
            "referencia": _referencia_cota_paga(cota_paga),
            "vencimento": cota_paga.data_vencimento,
            "data_pagamento": cota_paga.data_pagamento,
            "valor": cota_paga.valor_pago or cota_paga.valor_titulo,
        }
    return None


def obter_periodo_para_data(condominio, data_alvo):
    """
    Localiza o período de prestação de contas do condomínio correspondente à data informada (regime de caixa).
    Critérios de busca:
    1. Intervalo do período: data_inicio_prestacao <= data_alvo <= data_fim_prestacao.
    2. Pelo mês e ano de mes_referencia (ex: se mes_referencia for novembro/2026 e data_alvo for 14/11/2026).
    3. Período com status ABERTO mais recente.
    4. Período mais recente existente no condomínio.
    """
    p = PeriodoPrestacao.objects.filter(
        condominio=condominio,
        data_inicio_prestacao__lte=data_alvo,
        data_fim_prestacao__gte=data_alvo
    ).order_by("-mes_referencia").first()
    if p:
        return p

    p = PeriodoPrestacao.objects.filter(
        condominio=condominio,
        mes_referencia__year=data_alvo.year,
        mes_referencia__month=data_alvo.month
    ).order_by("-mes_referencia").first()
    if p:
        return p

    p = PeriodoPrestacao.objects.filter(
        condominio=condominio,
        status=PeriodoPrestacao.StatusPeriodo.ABERTO
    ).order_by("-mes_referencia").first()
    if p:
        return p

    return PeriodoPrestacao.objects.filter(
        condominio=condominio
    ).order_by("-mes_referencia").first()


@transaction.atomic
def executar_baixa_cota_atrasada(
    cota: ReceitaCota,
    data_pagamento: date,
    valor_pago: Decimal,
    cota_val: Decimal = None,
    juros_multa_val: Decimal = None,
    observacao: str = "",
    comprovante_file=None,
    usuario=None,
    request=None,
):
    """
    Executa a baixa de uma cota condominial em atraso aplicando a Abordagem A:
    1. Marca a cota original como PAGO para efeito cadastral e liberação de Nada Consta.
    2. Localiza o período de prestação correspondente ao mês da DATA DE PAGAMENTO (regime de caixa).
    3. Se a cota for de período diferente daquele onde o dinheiro entra (meses anteriores,
       fechados, publicados ou históricos), lança automaticamente em ReceitaExtra (COTA_ATRASADA
       para o principal e JUROS_MULTA para os encargos).
    4. Registra log de auditoria.
    """
    if cota.isento:
        raise ValidationError("Cota isenta não permite baixa de pagamento.")

    # Se cota_val (principal) não foi especificado, usa o valor original do título
    if cota_val is None:
        cota_val = cota.valor_titulo

    cota_val = Decimal(str(cota_val))
    valor_pago = Decimal(str(valor_pago))

    # Se juros_multa_val não foi informado, calcula a diferença ou 0
    if juros_multa_val is None:
        if valor_pago > cota_val:
            juros_multa_val = valor_pago - cota_val
        else:
            juros_multa_val = Decimal("0.00")
    else:
        juros_multa_val = Decimal(str(juros_multa_val))

    # Consolida a observação antes do claim otimista para preservar o histórico já existente
    obs_anterior = (cota.observacao or "").strip()
    nova_obs = observacao.strip() if observacao else ""
    if nova_obs and obs_anterior and obs_anterior != nova_obs:
        obs_final = f"{obs_anterior} | {nova_obs}"
    else:
        obs_final = nova_obs or obs_anterior

    # Localiza o período da prestação de contas correspondente ao mês da DATA DE PAGAMENTO
    condominio_cota = cota.periodo.condominio if cota.periodo_id else cota.unidade.condominio
    dados_anteriores = {
        "status": cota.status,
        "valor_pago": cota.valor_pago,
        "data_pagamento": cota.data_pagamento,
        "periodo_id": cota.periodo_id,
    }
    rotulo_origem = cota.rotulo_referencia
    periodo_destino = obter_periodo_para_data(condominio_cota, data_pagamento)

    @transaction.atomic
    def _inner():
        # Executa claim otimista atômico ANTES de criar ReceitaExtra/AuditLog
        updated = ReceitaCota.objects.filter(
            pk=cota.pk,
            isento=False,
        ).exclude(
            status=ReceitaCota.StatusCota.PAGO,
        ).update(
            data_pagamento=data_pagamento,
            cota=cota_val,
            juros_multa=juros_multa_val,
            valor_pago=valor_pago,
            status=ReceitaCota.StatusCota.PAGO,
            observacao=obs_final,
            updated_at=timezone.now(),
        )
        if updated != 1:
            raise ConflitoEstadoFinanceiroError(
                f"A cota #{cota.id} ({cota.unidade.identificador}) já foi baixada ou não está mais elegível."
            )
        cota.refresh_from_db()

        # Apenas após updated == 1: cria ReceitaExtra e AuditLog
        receitas_extras_criadas = []

        if periodo_destino:
            obs_extra = f"Baixa débito atrasado #{cota.id} ({cota.get_tipo_lancamento_display()}). {nova_obs}".strip()

            # Caso 1: Cota/Débito é avulso (periodo=None) ou de um período diferente daquele em que o pagamento foi realizado
            if cota.periodo_id != periodo_destino.id:
                if cota.tipo_lancamento == ReceitaCota.TipoLancamento.MULTA:
                    tipo_receita_principal = ReceitaExtra.TipoReceitaExtra.JUROS_MULTA
                    descricao_principal = f"Recebimento Multa Aplicada - {cota.unidade.identificador} - {rotulo_origem}"
                else:
                    tipo_receita_principal = ReceitaExtra.TipoReceitaExtra.COTA_ATRASADA
                    descricao_principal = f"Recuperação {cota.get_tipo_lancamento_display()} - {cota.unidade.identificador} - Ref. {rotulo_origem}"

                re_cota = ReceitaExtra.objects.create(
                    periodo=periodo_destino,
                    tipo=tipo_receita_principal,
                    descricao=descricao_principal,
                    unidade=cota.unidade,
                    valor=cota_val,
                    data=data_pagamento,
                    observacao=obs_extra
                )
                receitas_extras_criadas.append(re_cota)

                # 1.2 Encargos (Multa/Juros) em ReceitaExtra JUROS_MULTA
                if juros_multa_val > Decimal("0.00"):
                    descricao_encargos = f"Encargos/Juros/Multa - {cota.unidade.identificador} - Ref. {rotulo_origem}"
                    re_encargos = ReceitaExtra.objects.create(
                        periodo=periodo_destino,
                        tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA,
                        descricao=descricao_encargos,
                        unidade=cota.unidade,
                        valor=juros_multa_val,
                        data=data_pagamento,
                        observacao=obs_extra
                    )
                    receitas_extras_criadas.append(re_encargos)
            else:
                # Caso 2: Cota é do PRÓPRIO período da data de pagamento, mas foi paga com juros/multa de atraso
                if juros_multa_val > Decimal("0.00"):
                    descricao_encargos = f"Multa/Juros Cota - {cota.unidade.identificador} - Ref. {rotulo_origem}"
                    re_encargos = ReceitaExtra.objects.create(
                        periodo=periodo_destino,
                        tipo=ReceitaExtra.TipoReceitaExtra.JUROS_MULTA,
                        descricao=descricao_encargos,
                        unidade=cota.unidade,
                        valor=juros_multa_val,
                        data=data_pagamento,
                        observacao=obs_extra
                    )
                    receitas_extras_criadas.append(re_encargos)

        # Atualiza a cota original apos o claim bem-sucedido
        cota.data_pagamento = data_pagamento
        cota.cota = cota_val
        cota.juros_multa = juros_multa_val
        cota.valor_pago = valor_pago
        cota.status = ReceitaCota.StatusCota.PAGO

        # Mantém a observação consolidada já gravada no claim (histórico preservado)
        cota.observacao = obs_final

        if comprovante_file:
            cota.comprovante = comprovante_file

        cota.save()

        # Log de Auditoria APENAS após claim bem-sucedido
        if (usuario and getattr(usuario, "is_authenticated", False)) or request is not None:
            registrar_auditoria(
                entidade="ReceitaCota",
                registro_id=str(cota.id),
                acao=AuditLog.AcaoAudit.UPDATE,
                request=request,
                usuario=usuario,
                condominio=condominio_cota,
                dados_anteriores=dados_anteriores,
                dados_novos={
                    "acao": "BAIXA_COTA_ATRASADA",
                    "cota_id": cota.id,
                    "status": cota.status,
                    "unidade": cota.unidade.identificador,
                    "valor_pago": str(valor_pago),
                    "principal": str(cota_val),
                    "juros_multa": str(juros_multa_val),
                    "data_pagamento": str(data_pagamento),
                    "periodo_origem_id": cota.periodo_id,
                    "periodo_destino_id": periodo_destino.id if periodo_destino else None,
                    "observacao": observacao,
                },
                detalhes=f"Baixa de cota atrasada #{cota.id} registrada.",
            )

        return {
            "cota": cota,
            "receitas_extras": receitas_extras_criadas,
            "periodo_destino_id": periodo_destino.id if periodo_destino else None
        }

    return _inner()

