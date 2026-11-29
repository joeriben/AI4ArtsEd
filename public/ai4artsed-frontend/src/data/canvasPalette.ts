/**
 * Canvas's module catalogue: the node types the palette offers, in its groups and
 * order. Read by the palette (components/canvas/ModulePalette.vue) and by the
 * Canvas guide in the documentation (components/docs/DocGuideCanvas.vue), so the
 * guide lists what the palette shows and cannot drift from it.
 *
 * NOTE: Safety is NOT shown here - DevServer handles it automatically
 * The unified evaluation node replaces 5 eval + 2 fork nodes
 */
import { NODE_TYPE_DEFINITIONS, type StageType, type NodeTypeDefinition } from '@/types/canvas'

export interface CanvasCategory {
  id: string
  labelKey: string
  types: StageType[]
}

export const CANVAS_CATEGORIES: CanvasCategory[] = [
  { id: 'input', labelKey: 'canvas.palette.input',
    types: ['input', 'image_input', 'random_prompt'] },
  { id: 'interception', labelKey: 'canvas.palette.interception',
    types: ['interception', 'evaluation', 'image_evaluation', 'comparison_evaluator'] },
  { id: 'adaption', labelKey: 'canvas.palette.adaption',
    types: ['translation', 'model_adaption'] },
  { id: 'generate', labelKey: 'canvas.palette.generate',
    types: ['generation'] },
  // Parameter nodes (seed, resolution, quality) + display under Tools
  { id: 'tools', labelKey: 'canvas.palette.tools',
    types: ['seed', 'resolution', 'quality', 'display'] },
]

export function getNodeDef(type: StageType): NodeTypeDefinition | undefined {
  return NODE_TYPE_DEFINITIONS.find(n => n.type === type)
}
