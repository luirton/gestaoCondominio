import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { useToast } from "./useToast"

describe("useToast", () => {
  const toast = useToast()
  beforeEach(() => { vi.useFakeTimers(); toast.clear() })
  afterEach(() => { toast.clear(); vi.useRealTimers() })

  it("adiciona sucesso e erro", () => {
    toast.success("ok")
    toast.error("falhou")
    expect(toast.toasts.value.map(t => t.type)).toEqual(["success", "error"])
  })

  it("suporta warning e info com as durações padrão", () => {
    const warningId = toast.warning("Atenção")
    const infoId = toast.info("Informação")
    expect(toast.toasts.value.map(t => t.type)).toEqual(["warning", "info"])
    expect(toast.toasts.value[0]).toMatchObject({ id: warningId, type: "warning", message: "Atenção", duration: 6500 })
    expect(toast.toasts.value[1]).toMatchObject({ id: infoId, type: "info", message: "Informação", duration: 4500 })

    vi.advanceTimersByTime(4499)
    expect(toast.toasts.value.map(t => t.id)).toEqual([warningId, infoId])
    vi.advanceTimersByTime(1)
    expect(toast.toasts.value.map(t => t.id)).toEqual([warningId])
    vi.advanceTimersByTime(1999)
    expect(toast.toasts.value.map(t => t.id)).toEqual([warningId])
    vi.advanceTimersByTime(1)
    expect(toast.toasts.value).toHaveLength(0)
  })

  it("limita em quatro e descarta o mais antigo", () => {
    const first = toast.info("1")
    ;[2, 3, 4, 5].forEach(n => toast.info(String(n)))
    expect(toast.toasts.value).toHaveLength(4)
    expect(toast.toasts.value.some(t => t.id === first)).toBe(false)
  })

  it("remove automaticamente na duração padrão", () => {
    toast.success("ok")
    vi.advanceTimersByTime(4499)
    expect(toast.toasts.value).toHaveLength(1)
    vi.advanceTimersByTime(1)
    expect(toast.toasts.value).toHaveLength(0)
  })

  it("pausa e retoma o timer", () => {
    const id = toast.success("ok")
    vi.advanceTimersByTime(2000)
    toast.pause(id)
    vi.advanceTimersByTime(5000)
    expect(toast.toasts.value).toHaveLength(1)
    toast.resume(id)
    vi.advanceTimersByTime(2500)
    expect(toast.toasts.value).toHaveLength(0)
  })

  it("fecha manualmente e limpa todos", () => {
    toast.info("a")
    const id = toast.info("b")
    toast.dismiss(id)
    expect(toast.toasts.value).toHaveLength(1)
    toast.clear()
    expect(toast.toasts.value).toHaveLength(0)
  })
})
