<template>
  <EmptyErrorState
    v-if="loading"
    type="loading"
    title="Consolidando balancete do período..."
  />

  <EmptyErrorState
    v-else-if="loadError"
    type="error"
    title="Não foi possível carregar o relatório"
    :description="loadError"
    action-label="Tentar novamente"
    @action="emit('retry')"
  />

  <EmptyErrorState
    v-else-if="!currentPeriodo"
    type="empty"
    title="Nenhuma prestação de contas disponível"
    :description="descricaoVazio"
  />
</template>

<script setup>
import { computed } from "vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

const props = defineProps({
  loading: { type: Boolean, default: false },
  loadError: { type: String, default: "" },
  currentPeriodo: { type: Object, default: null },
  podeGerenciar: { type: Boolean, default: false },
})

const emit = defineEmits(["retry"])

const descricaoVazio = computed(() =>
  props.podeGerenciar
    ? "Não encontramos prestações de contas cadastradas para este condomínio."
    : "As prestações de contas deste condomínio ainda estão em fase de fechamento e serão disponibilizadas assim que forem publicadas pela administração."
)
</script>
