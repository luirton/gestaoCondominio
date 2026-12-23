<template>
  <EmptyErrorState
    v-if="carregando"
    type="loading"
    title="Consultando pendências financeiras no sistema..."
  />

  <EmptyErrorState
    v-else-if="erroUnidades"
    type="error"
    title="Não foi possível carregar suas unidades"
    :description="erroUnidades"
    action-label="Tentar novamente"
    @action="$emit('retry-unidades')"
  />

  <EmptyErrorState
    v-else-if="semUnidade"
    type="empty"
    title="Nenhuma unidade vinculada"
    description="Seu cadastro não possui nenhuma casa ou unidade vinculada. Procure o síndico."
  />

  <EmptyErrorState
    v-else-if="mostrarErroExtrato"
    type="error"
    title="Não foi possível carregar o extrato da unidade"
    :description="erroExtrato || 'Tente novamente em instantes.'"
    action-label="Tentar novamente"
    @action="$emit('retry-extrato')"
  />
</template>

<script setup>
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

defineProps({
  carregando: { type: Boolean, default: false },
  erroUnidades: { type: String, default: "" },
  semUnidade: { type: Boolean, default: false },
  mostrarErroExtrato: { type: Boolean, default: false },
  erroExtrato: { type: String, default: "" },
})

defineEmits(["retry-unidades", "retry-extrato"])
</script>
