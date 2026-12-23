<template>
  <EmptyErrorState
    v-if="loading"
    type="loading"
    title="Carregando prestações publicadas..."
  />

  <EmptyErrorState
    v-else-if="loadError"
    type="error"
    title="Não foi possível carregar as prestações"
    :description="loadError"
    action-label="Tentar novamente"
    @action="$emit('retry')"
  />

  <EmptyErrorState
    v-else-if="isEmpty"
    type="empty"
    title="Nenhuma prestação publicada disponível"
    description="As prestações aparecerão aqui assim que forem fechadas e publicadas pela administração."
  />
</template>

<script setup>
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

defineProps({
  loading: { type: Boolean, default: false },
  loadError: { type: String, default: "" },
  isEmpty: { type: Boolean, default: false },
})

defineEmits(["retry"])
</script>
