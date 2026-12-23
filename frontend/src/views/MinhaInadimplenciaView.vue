<template>
  <div class="space-y-6">
    <MinhaInadimplenciaHeader
      v-model:unidade-selecionada-id="unidadeSelecionadaId"
      :unidades="unidades"
      @change="carregarExtrato"
    />

    <MinhaInadimplenciaEstados
      :carregando="carregando"
      :erro-unidades="erroUnidades"
      :sem-unidade="unidades.length === 0"
      :mostrar-erro-extrato="!carregando && !erroUnidades && unidades.length > 0 && !extrato"
      :erro-extrato="erroExtrato"
      @retry-unidades="carregarUnidades"
      @retry-extrato="carregarExtrato"
    />

    <div v-if="!carregando && !erroUnidades && unidades.length > 0 && extrato" class="space-y-6">
      <MinhaInadimplenciaStatusCard
        :extrato="extrato"
        :emitindo-nada-consta="emitindoNadaConsta"
        :baixando-pdf="baixandoPdf"
        @emitir-nada-consta="emitirNadaConsta"
        @baixar-aviso="baixarAvisoDebito"
      />

      <MinhaInadimplenciaDemonstrativo :extrato="extrato" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue"
import authApi from "@/api/auth"
import { financeiroApi } from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import MinhaInadimplenciaHeader from "@/components/prestacao/MinhaInadimplenciaHeader.vue"
import MinhaInadimplenciaEstados from "@/components/prestacao/MinhaInadimplenciaEstados.vue"
import MinhaInadimplenciaStatusCard from "@/components/prestacao/MinhaInadimplenciaStatusCard.vue"
import MinhaInadimplenciaDemonstrativo from "@/components/prestacao/MinhaInadimplenciaDemonstrativo.vue"

const toast = useToast()
const unidades = ref([])
const unidadeSelecionadaId = ref(null)
const extrato = ref(null)
const carregando = ref(false)
const baixandoPdf = ref(false)
const emitindoNadaConsta = ref(false)
const erroUnidades = ref("")
const erroExtrato = ref("")

const carregarUnidades = async () => {
  carregando.value = true
  erroUnidades.value = ""
  try {
    const res = await authApi.getMe()
    unidades.value = res.data.unidades_vinculadas || []
    if (unidades.value.length > 0) {
      unidadeSelecionadaId.value = unidades.value[0].unidade_id
      await carregarExtrato()
    } else {
      extrato.value = null
    }
  } catch (err) {
    console.error("Erro ao carregar unidades do morador:", err)
    erroUnidades.value = err.response?.data?.detail || "Não foi possível carregar suas unidades. Tente novamente."
  } finally {
    carregando.value = false
  }
}

const carregarExtrato = async () => {
  if (!unidadeSelecionadaId.value) return
  carregando.value = true
  erroExtrato.value = ""
  try {
    const res = await financeiroApi.getInadimplenciaUnidade(unidadeSelecionadaId.value)
    extrato.value = res.data
  } catch (err) {
    console.error("Erro ao carregar extrato da unidade:", err)
    extrato.value = null
    erroExtrato.value = err.response?.data?.detail || "Não foi possível consultar a situação financeira da unidade. Tente novamente."
  } finally {
    carregando.value = false
  }
}

const baixarAvisoDebito = async () => {
  if (!unidadeSelecionadaId.value) return
  baixandoPdf.value = true
  try {
    const res = await financeiroApi.getAvisoDebitoPdf(unidadeSelecionadaId.value)
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = `aviso_debito_${extrato.value?.unidade?.identificador?.replace(/\s+/g, '_')?.toLowerCase() || 'unidade'}.pdf`
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 10000)
  } catch (err) {
    console.error("Erro ao baixar PDF:", err)
    toast.error("Erro ao gerar o PDF de aviso de débito.")
  } finally {
    baixandoPdf.value = false
  }
}

const emitirNadaConsta = async () => {
  if (!unidadeSelecionadaId.value) return
  emitindoNadaConsta.value = true
  try {
    const res = await financeiroApi.emitirNadaConsta(unidadeSelecionadaId.value)
    if (res.data.sucesso) {
      const pdfRes = await financeiroApi.getNadaConstaPdf(res.data.certidao.id)
      const blob = new Blob([pdfRes.data], { type: "application/pdf" })
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `nada_consta_${extrato.value?.unidade?.identificador?.replace(/\s+/g, '_')?.toLowerCase() || 'certidao'}.pdf`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 10000)
    }
  } catch (err) {
    console.error("Erro ao emitir nada consta:", err)
    toast.error(err.response?.data?.detail || "Não foi possível emitir a Certidão de Nada Consta.")
  } finally {
    emitindoNadaConsta.value = false
  }
}

onMounted(() => {
  carregarUnidades()
})
</script>
