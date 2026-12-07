/**
 * What keeps a board from running, one entry per cause (workflowProblems).
 * The header of the Canvas names each entry (views/canvas_workflow.vue), so an
 * entry has to say which node it is on.
 */
import { describe, it, expect, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useCanvasStore } from "@/stores/canvas"
import type { CanvasWorkflow } from "@/types/canvas"

function board(nodes: Record<string, unknown>[]): CanvasWorkflow {
  return { id: "w", name: "", type: "canvas_workflow", nodes, connections: [] } as unknown as CanvasWorkflow
}

describe("workflowProblems", () => {
  beforeEach(() => setActivePinia(createPinia()))

  it("names the image analysis node that has no vision model, and only that one", () => {
    const store = useCanvasStore()
    store.loadWorkflow(board([
      { id: "c", type: "collector", x: 0, y: 0, config: {} },
      { id: "r", type: "random_prompt", x: 0, y: 0, config: {}, randomPromptModel: "m/a", randomPromptPreset: "clean_image" },
      { id: "g", type: "generation", x: 0, y: 0, config: {}, configId: "flux3" },
      { id: "ia1", type: "image_evaluation", x: 0, y: 0, config: {}, visionModel: "local/qwen3.5:4b" },
      { id: "ia2", type: "image_evaluation", x: 0, y: 0, config: {} },
    ]))
    expect(store.workflowProblems).toEqual([{ key: "noVisionModel", nodeId: "ia2", nodeType: "image_evaluation" }])
    expect(store.isWorkflowValid).toBe(false)
  })

  it("names what the board as a whole lacks without a node", () => {
    const store = useCanvasStore()
    store.loadWorkflow(board([]))
    expect(store.workflowProblems).toEqual([{ key: "noSource" }, { key: "noCollector" }])
  })

  it("gives one entry per missing thing on a node", () => {
    const store = useCanvasStore()
    store.loadWorkflow(board([
      { id: "c", type: "collector", x: 0, y: 0, config: {} },
      { id: "r", type: "random_prompt", x: 0, y: 0, config: {} },
      { id: "t", type: "translation", x: 0, y: 0, config: {}, llmModel: "m/a", translationLanguage: "  " },
    ]))
    expect(store.workflowProblems.map(p => [p.nodeId, p.key])).toEqual([
      ["t", "noTargetLanguage"],
      ["r", "noLlm"],
    ])
  })

  it("lets a random prompt node stand without a preset, as it runs with clean_image", () => {
    const store = useCanvasStore()
    store.loadWorkflow(board([
      { id: "c", type: "collector", x: 0, y: 0, config: {} },
      { id: "r", type: "random_prompt", x: 0, y: 0, config: {}, randomPromptModel: "m/a" },
    ]))
    expect(store.workflowProblems).toEqual([])
  })

  it("lets an evaluation node stand without a model", () => {
    const store = useCanvasStore()
    store.loadWorkflow(board([
      { id: "c", type: "collector", x: 0, y: 0, config: {} },
      { id: "i", type: "input", x: 0, y: 0, config: {} },
      { id: "e", type: "evaluation", x: 0, y: 0, config: {} },
    ]))
    expect(store.workflowProblems).toEqual([])
    expect(store.isWorkflowValid).toBe(true)
  })
})
