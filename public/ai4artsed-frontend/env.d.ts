/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}

// three ships no types and `@types/three` is not installed. The modules that
// draw with it (composables/useScene3dStage.ts, composables/useScene3dView.ts,
// lib/scene3dSolids.ts) keep it behind their own types.
declare module 'three'
declare module 'three/examples/jsm/controls/OrbitControls.js'
declare module 'three/examples/jsm/controls/TransformControls.js'
declare module 'three/examples/jsm/loaders/GLTFLoader.js'
declare module 'three/examples/jsm/exporters/GLTFExporter.js'
declare module 'three/examples/jsm/environments/RoomEnvironment.js'
declare module 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
declare module 'three/examples/jsm/utils/BufferGeometryUtils.js'

// Google model-viewer web component
declare module '@google/model-viewer' {}
declare namespace JSX {
  interface IntrinsicElements {
    'model-viewer': any
  }
}
