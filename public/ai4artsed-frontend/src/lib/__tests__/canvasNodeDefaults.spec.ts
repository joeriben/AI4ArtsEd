import { describe, it, expect } from "vitest"
import { nodeDefaults } from "@/lib/canvasNodeDefaults"
import type { LLMModelSummary } from "@/types/canvas"

const llm: LLMModelSummary[] = [{ id: "mistral/a", name: "A", provider: "mistral", isDefault: true }]
const readers: LLMModelSummary[] = [
  { id: "local/qwen3.5:4b", name: "qwen3.5:4b (Vision)", provider: "local", isDefault: false },
  { id: "local/qwen3.8:27b", name: "qwen3.8:27b (Vision)", provider: "local", isDefault: true },
]

describe("nodeDefaults", () => {
  it("gives an image analysis node the configured image reader", () => {
    expect(nodeDefaults("image_evaluation", llm, readers).visionModel).toBe("local/qwen3.8:27b")
  })

  it("names no reader where the list flags none", () => {
    const unflagged = readers.map(m => ({ ...m, isDefault: false }))
    expect(nodeDefaults("image_evaluation", llm, unflagged).visionModel).toBeUndefined()
  })

  it("names no reader where the list is empty", () => {
    expect(nodeDefaults("image_evaluation", llm, []).visionModel).toBeUndefined()
  })

  it("gives a writing node no reader", () => {
    expect(nodeDefaults("interception", llm, readers).visionModel).toBeUndefined()
  })
})
