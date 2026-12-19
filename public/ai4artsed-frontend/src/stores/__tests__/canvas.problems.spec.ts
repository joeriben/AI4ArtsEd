/**
 * What keeps a board from running, one entry per cause (workflowProblems).
 * The header of the Canvas names each entry (views/canvas_workflow.vue), so an
 * entry has to say which node it is on.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from "vitest"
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

  describe("the images at a generation node", () => {
    const at = (key: string) => [{ key, nodeId: "g", nodeType: "generation" }]
    const configs = [
      { id: "flux3", pictures: 0 }, { id: "flux3_multi", pictures: 10 },
      { id: "wan22_i2v_video", pictures: 1 }, { id: "sd35_large" },
    ]
    beforeEach(() => vi.stubGlobal("fetch", async () => ({ ok: true, json: async () => ({ configs }) })))
    afterEach(() => vi.unstubAllGlobals())

    async function problems(configId: string, sources: string[]) {
      const store = useCanvasStore()
      await store.loadOutputConfigs()
      const picture = { image_id: "a", image_path: "/a.png", preview_url: "", original_size: [1, 1], resized_size: [1, 1] }
      store.loadWorkflow({
        ...board([
          { id: "c", type: "collector", x: 0, y: 0, config: {} },
          { id: "input", type: "input", x: 0, y: 0, config: {} },
          { id: "seed", type: "seed", x: 0, y: 0, config: {} },
          { id: "image_input", type: "image_input", x: 0, y: 0, config: {}, imageData: picture },
          { id: "image_2", type: "image_input", x: 0, y: 0, config: {}, imageData: picture },
          { id: "g", type: "generation", x: 0, y: 0, config: {}, configId },
        ]),
        connections: sources.map((sourceId) => ({ sourceId, targetId: "g" })),
      } as unknown as CanvasWorkflow)
      return store.workflowProblems
    }

    it("lets a model that reads images have an image and a text", async () => {
      expect(await problems("flux3_multi", ["input", "image_input", "image_2", "seed"])).toEqual([])
    })
    it("names a model that reads images and has none", async () => {
      expect(await problems("flux3_multi", ["input", "seed"])).toEqual(at("noImageConnected"))
    })
    it("names an image at a model that reads none", async () => {
      expect(await problems("flux3", ["input", "image_input"])).toEqual(at("readsNoImage"))
    })
    it("names more images than the model reads", async () => {
      expect(await problems("wan22_i2v_video", ["input", "image_input", "image_2"])).toEqual(at("tooManyImages"))
    })
    it("names an image with no text beside it; a seed is none", async () => {
      expect(await problems("flux3_multi", ["image_input", "seed"])).toEqual(at("noTextConnected"))
    })
    it("says nothing about a config whose images it does not know", async () => {
      expect(await problems("sd35_large", ["input", "image_input"])).toEqual([])
      expect(await problems("elsewhere", ["input"])).toEqual([])
    })
  })

  it("takes images at an input that holds a text, and no second text", () => {
    const store = useCanvasStore()
    store.loadWorkflow(board([
      { id: "t1", type: "input", x: 0, y: 0, config: {} },
      { id: "t2", type: "interception", x: 0, y: 0, config: {} },
      { id: "p1", type: "image_input", x: 0, y: 0, config: {} },
      { id: "p2", type: "generation", x: 0, y: 0, config: {} },
      { id: "g", type: "generation", x: 0, y: 0, config: {} },
    ]))
    const connect = (from: string) => {
      store.startConnection(from)
      return store.completeConnectionToInput("g", "input-1")
    }
    expect(["p1", "t1", "p2", "t2", "p1"].map(connect)).toEqual([true, true, true, false, false])
    expect(store.workflow.connections.map(c => [c.sourceId, c.label])).toEqual([
      ["p1", "input-1"], ["t1", "input-1"], ["p2", "input-1"],
    ])
  })
})
