<template>
  <article :class="['relative overflow-hidden rounded-2xl border p-5 transition-shadow', variant === 'hero' ? 'bg-shell-900 text-white border-shell-700/70 shadow-hero-kpi' : 'bg-surface-card text-ink-primary border-surface-border shadow-card hover:shadow-card-hover']">
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0"><p :class="['text-xs font-semibold uppercase tracking-wider', variant === 'hero' ? 'text-slate-200' : 'text-ink-muted']">{{ label }}</p><p class="mt-2 text-2xl font-extrabold tracking-tight tabular-nums-money">{{ value }}</p><p v-if="subtitle" :class="['mt-1 text-xs', variant === 'hero' ? 'text-slate-200' : 'text-ink-muted']">{{ subtitle }}</p></div>
      <div v-if="$slots.icon" :class="['flex h-10 w-10 shrink-0 items-center justify-center rounded-xl', iconClasses]"><slot name="icon" /></div>
      <svg v-if="sparkline.length >= 2" width="76" height="32" viewBox="0 0 76 32" aria-hidden="true" class="shrink-0"><defs><linearGradient :id="gradientId" x1="0" y1="0" x2="0" y2="1"><stop offset="0" :stop-color="sparkColor" stop-opacity=".35"/><stop offset="1" :stop-color="sparkColor" stop-opacity="0"/></linearGradient></defs><path :d="areaPath" :fill="`url(#${gradientId})`"/><path :d="linePath" fill="none" :stroke="sparkColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
    </div>
    <div v-if="trendText || (progress !== null && progress !== undefined)" class="mt-4 flex items-center justify-between gap-3 text-xs">
      <span v-if="trendText" :class="trendClass">{{ trendText }}</span>
      <div v-if="progress !== null && progress !== undefined" class="flex min-w-0 flex-1 items-center gap-2"><div role="progressbar" :aria-valuenow="clampedProgress" aria-valuemin="0" aria-valuemax="100" :aria-label="label" class="h-2 flex-1 overflow-hidden rounded-full bg-slate-200/70"><div class="h-full rounded-full bg-brand-600" :style="{ width: `${clampedProgress}%` }"/></div><span v-if="progressLabel" class="shrink-0">{{ progressLabel }}</span></div>
    </div>
    <div v-if="$slots.action" class="mt-4"><slot name="action" /></div>
  </article>
</template>
<script setup>
import { computed } from 'vue'
const props = defineProps({ label:{type:String,required:true}, value:{type:String,required:true}, subtitle:{type:String,default:''}, variant:{type:String,default:'default'}, tone:{type:String,default:'brand'}, trendText:{type:String,default:''}, trendDirection:{type:String,default:'neutral'}, sparkline:{type:Array,default:()=>[]}, progress:{type:Number,default:null}, progressLabel:{type:String,default:''} })
const gradientId = `kpi-gradient-${Math.random().toString(36).slice(2)}`
const colors={brand:'#2563EB',success:'#10B981',danger:'#F43F5E',warning:'#F59E0B',accent:'#FBBF24'}
const sparkColor=computed(()=>props.variant==='hero'||props.tone==='accent'?'#FBBF24':colors[props.tone]||colors.brand)
const points=computed(()=>{const vals=props.sparkline.map(Number);if(vals.length<2)return[];const lo=Math.min(...vals),hi=Math.max(...vals),span=hi-lo||1;return vals.map((v,i)=>[i*76/(vals.length-1),28-((v-lo)/span)*24])})
const linePath=computed(()=>points.value.map(([x,y],i)=>`${i?'L':'M'} ${x.toFixed(1)} ${y.toFixed(1)}`).join(' '))
const areaPath=computed(()=>points.value.length?`${linePath.value} L 76 32 L 0 32 Z`:'')
const clampedProgress=computed(()=>Math.min(100,Math.max(0,Number(props.progress)||0)))
const iconClasses=computed(()=>props.variant==='hero'?'bg-white/10 text-amber-300':({brand:'bg-brand-50 text-brand-700',success:'bg-emerald-50 text-emerald-700',danger:'bg-rose-50 text-rose-700',warning:'bg-amber-50 text-amber-700',accent:'bg-accent-50 text-amber-800'}[props.tone]||'bg-brand-50 text-brand-700'))
const trendClass=computed(()=>props.variant==='hero'?(props.trendDirection==='up'?'font-semibold text-emerald-200':props.trendDirection==='down'?'font-semibold text-rose-200':'font-semibold text-slate-200'):(props.trendDirection==='up'?'font-semibold text-emerald-700':props.trendDirection==='down'?'font-semibold text-rose-700':'font-semibold text-ink-muted'))
</script>
