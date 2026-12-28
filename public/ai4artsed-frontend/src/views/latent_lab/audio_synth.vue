<!--
  Latent Audio Synth — the sound is made from the VECTOR a prompt becomes, not
  from the prompt. Stable Audio conditions on a t5gemma embedding; this surface
  holds that embedding still and lets it be moved: between two prompts, along
  learned axes, dimension by dimension. What comes back is loaded into a player
  with a keyboard under it, so a made sound can be played rather than only heard
  once.

  Split out of views/latent_lab/crossmodal_lab.vue on 2026-09-05, where it stood
  with MMAudio and ImageBind Guidance in one file. Until 2026-11-02 the SURFACE
  was the one that file carried at a50054bc, laid out as ARCHITECTURE PART 30
  then described it: prompts, sliders, parameters and the trigger, then the
  Dimension Explorer, the looper, the preset box and MIDI, one under another. A
  two-column frame was put here on 2026-09-05 and taken out the same day.

  Since 2026-11-02 it stands in the frame of the instruments as MMAudio and
  ImageBind Guidance do (assets/flow-stage.css): the trigger in the bar; in the
  preparing column the two prompts, the three sliders that move the embedding,
  the numbers of the request in the klappe, and the axes and the Dimension
  Explorer with the strip of 768 dimensions, which open one at a time; on the
  right side, which scrolls on its own, the looper with everything that plays
  the sound, saving and MIDI.
-->
<template>
  <div class="lab-page">
    <ShellRun
      :ready="canRun"
      :running="generating"
      :title="t('latentLab.crossmodal.generate')"
      cancellable
      :stopping="stopping"
      @run="runSynth"
      @cancel="cancel"
    />

    <div class="lab-main">
      <div class="lab-stage">
        <div class="lab-work" :class="{ folded }">
          <section ref="prepEl" class="cmp-column lab-prep lab-col col-fold-host" :class="{ folded }">
            <ColumnFold v-model:folded="folded" />

            <!-- Why a run did not come back, at the head of the column, where
                 the eye is after a press. The line keeps its room whether or
                 not it has anything to say (`at-head`): a failure of the drift
                 lands on a bar boundary under a hand on a slider, and a line
                 appearing there would push every control below it down. -->
            <p ref="errLine" class="lab-prep-err at-head">{{ error }}</p>

            <!-- Prompt A -->
            <PromptExamples
              :items="synthExamples"
              :current="[synth.promptA, synth.promptB]"
              @pick="applySynthExample"
            />
            <MediaInputBox
              chrome="bare"
              icon="lightbulb"
              :label="t('latentLab.crossmodal.synth.promptA')"
              :placeholder="t('mediaInput.freePromptPlaceholder')"
              :value="synth.promptA"
              @update:value="synth.promptA = $event"
              :rows="2"
              :isEmpty="!synth.promptA"
              :isFilled="!!synth.promptA"
              :is-loading="readingPicture"
              :disabled="readingPicture"
              @copy="copySynthPromptA"
              @paste="pasteSynthPromptA"
              @clear="clearSynthPromptA"
              @image-uploaded="handlePicture"
              @image-removed="dropPicture"
              :show-preset-button="true"
              :preset-busy="enriching === 'a'"
              @open-preset-selector="openPreset('a')"
            />
            <!-- The reading of a dropped picture, where it did not come back. -->
            <p v-if="readingFailedKey" class="lab-prep-err">{{ t(readingFailedKey) }}</p>

            <!-- Prompt B (optional) -->
            <MediaInputBox
              chrome="bare"
              icon="lightbulb"
              :label="t('latentLab.crossmodal.synth.promptB')"
              :placeholder="t('mediaInput.freePromptPlaceholder')"
              :value="synth.promptB"
              @update:value="synth.promptB = $event"
              :rows="2"
              :isEmpty="!synth.promptB"
              :isFilled="!!synth.promptB"
              @copy="copySynthPromptB"
              @paste="pasteSynthPromptB"
              @clear="clearSynthPromptB"
              :show-preset-button="true"
              :preset-busy="enriching === 'b'"
              @open-preset-selector="openPreset('b')"
            />
            <p v-if="perspectiveError" class="lab-prep-err">{{ perspectiveError }}</p>

            <!-- Sliders -->
            <div>
              <div class="xm-slider-item">
                <div class="xm-slider-header">
                  <label>{{ t('latentLab.crossmodal.synth.alpha') }}</label>
                  <span class="xm-slider-value">{{ synth.alpha.toFixed(2) }}</span>
                </div>
                <div class="xm-slider-drift-track">
                  <input type="range" v-model.number="synth.alpha" min="-2" max="2" step="0.01" />
                  <div v-if="driftMarkerPct('alpha', synth.alpha, -2, 2) >= 0" class="drift-marker" :style="{ left: driftMarkerPct('alpha', synth.alpha, -2, 2) + '%' }" />
                </div>
              </div>

              <div class="xm-slider-item">
                <div class="xm-slider-header">
                  <label>{{ t('latentLab.crossmodal.synth.magnitude') }}</label>
                  <span class="xm-slider-value">{{ synth.magnitude.toFixed(2) }}</span>
                </div>
                <input type="range" v-model.number="synth.magnitude" min="0.1" max="5" step="0.1" />
              </div>

              <div class="xm-slider-item">
                <div class="xm-slider-header">
                  <label>{{ t('latentLab.crossmodal.synth.noise') }}</label>
                  <span class="xm-slider-value">{{ synth.noise.toFixed(2) }}</span>
                </div>
                <input type="range" v-model.number="synth.noise" min="0" max="1" step="0.05" />
              </div>
            </div>

            <!-- The numbers of the request that are rarely touched. Their
                 ranges are the ones the fields had in the parameter row. -->
            <details class="advanced-settings" :open="settingsOpen" @toggle="onSettingsToggle">
              <summary>{{ t('latentLab.crossmodal.synth.advancedLabel') }}</summary>
              <div class="settings-grid">
                <label class="setting-full">
                  <span class="xm-slider-header">
                    {{ t('latentLab.crossmodal.synth.duration') }}
                    <span class="xm-slider-value">{{ synth.duration.toFixed(1) }}s</span>
                  </span>
                  <input type="range" :value="durationToSlider(synth.duration)" min="0" max="1" step="0.002" @input="synth.duration = sliderToDuration(Number(($event.target as HTMLInputElement).value))" />
                </label>
                <label>
                  {{ t('latentLab.crossmodal.synth.steps') }}
                  <!-- step=1: SA3 is distilled for 8, which is not on a grid of 5 —
                       the field was :invalid at its own default and the spinner
                       snapped away from the only value the model was trained for. -->
                  <input v-model.number="synth.steps" type="number" min="1" max="100" step="1" class="setting-input setting-small" />
                </label>
                <label>
                  {{ t('latentLab.crossmodal.synth.cfg') }}
                  <input v-model.number="synth.cfg" type="number" min="1" max="15" step="0.5" class="setting-input setting-small" />
                </label>
                <SeedControl v-model:seed="synth.seed" v-model:manual="seedIsManual" />
              </div>
            </details>

            <!-- The axes and the Dimension Explorer move the embedding of the
                 next run. They open one at a time: opening one closes the
                 other (`onSemanticAxesToggled`, `onDimExplorerToggled`). -->
            <!-- Semantic Axes (collapsible, modifies prompt embedding) -->
            <details v-if="availableAxes.length > 0" class="semantic-axes-section lab-section" :open="semanticAxesOpen" @toggle="onSemanticAxesToggled">
              <summary>{{ t('latentLab.crossmodal.synth.semanticAxes.modeToggle') }}</summary>
              <div class="semantic-axes-content">
                <div class="semantic-axes-slots">
                  <div
                    v-for="(slot, idx) in axisSlots"
                    :key="idx"
                    class="axis-slot"
                  >
                    <span class="axis-color-dot" :style="{ background: axisColors[idx] }" />
                    <select
                      :value="slot.axis"
                      class="axis-select"
                      @change="onAxisSelectChange(idx, ($event.target as HTMLSelectElement).value)"
                    >
                      <option value="">{{ t('latentLab.crossmodal.synth.semanticAxes.slotNone') }}</option>
                      <optgroup :label="t('latentLab.crossmodal.synth.semanticAxes.groupSemantic')">
                        <option
                          v-for="ax in semanticAxisList"
                          :key="ax.name"
                          :value="ax.name"
                        >
                          {{ ax.pole_b }} ↔ {{ ax.pole_a }}
                          <template v-if="ax.d !== null"> (d={{ ax.d }})</template>
                          <template v-if="ax.level === 'experimental'"> *</template>
                        </option>
                      </optgroup>
                      <optgroup v-if="pcaAxisList.length" :label="t('latentLab.crossmodal.synth.semanticAxes.groupPCA')">
                        <option
                          v-for="ax in pcaAxisList"
                          :key="ax.name"
                          :value="ax.name"
                        >
                          {{ ax.pole_b }} ↔ {{ ax.pole_a }}
                        </option>
                      </optgroup>
                    </select>
                    <div v-if="slot.axis" class="axis-slider-row">
                      <span class="axis-pole-label pole-b" :title="getAxisMeta(slot.axis)?.pole_b">{{ getAxisMeta(slot.axis)?.pole_b }}</span>
                      <div class="xm-slider-drift-track axis-drift-track">
                        <input
                          type="range"
                          :value="axisValueToSlider(slot.value)"
                          min="0"
                          max="1"
                          step="0.002"
                          class="axis-range"
                          :style="{ accentColor: axisColors[idx] }"
                          @input="slot.value = sliderToAxisValue(Number(($event.target as HTMLInputElement).value))"
                        />
                        <div v-if="axisDriftMarkerPct(idx) >= 0" class="drift-marker" :style="{ left: axisDriftMarkerPct(idx) + '%', backgroundColor: axisColors[idx] }" />
                      </div>
                      <span class="axis-pole-label pole-a" :title="getAxisMeta(slot.axis)?.pole_a">{{ getAxisMeta(slot.axis)?.pole_a }}</span>
                      <span class="axis-value" :style="{ color: axisColors[idx] }">{{ slot.value.toFixed(2) }}</span>
                    </div>
                  </div>
                </div>

                <div class="section-action-bar">
                  <button class="dim-btn dim-btn-generate" :disabled="generating" @click="runSynth">
                    {{ t('latentLab.crossmodal.synth.dimensions.applyAndGenerate') }}
                  </button>
                  <button class="dim-btn dim-btn-reset" @click="resetAxesToCenter">
                    {{ t('latentLab.crossmodal.synth.semanticAxes.resetAll') }}
                  </button>
                </div>
              </div>
            </details>

            <!-- Dimension Explorer Section (open by default) -->
            <details class="dim-explorer-section lab-section" :open="dimExplorerOpen" @toggle="onDimExplorerToggled">
              <summary>{{ t('latentLab.crossmodal.synth.dimensions.section') }}</summary>
              <div class="dim-explorer-content">
                <!-- Mode toggle: Relative / Absolute -->
                <div class="section-toggle dim-mode-toggle">
                  <label class="inline-toggle" :class="{ active: spectralMode === 'relative' }">
                    <input type="radio" value="relative" :checked="spectralMode === 'relative'" @change="onSpectralModeChange('relative')" :disabled="!hasABReference" />
                    {{ t('latentLab.crossmodal.synth.dimensions.modeRelative') }}
                  </label>
                  <label class="inline-toggle" :class="{ active: spectralMode === 'absolute' }">
                    <input type="radio" value="absolute" :checked="spectralMode === 'absolute'" @change="onSpectralModeChange('absolute')" />
                    {{ t('latentLab.crossmodal.synth.dimensions.modeAbsolute') }}
                  </label>
                </div>

                <!-- Spectral Strip Canvas -->
                <div class="spectral-strip-container">
                  <canvas
                    ref="spectralCanvasRef"
                    class="spectral-canvas"
                    @mousedown="onSpectralMouseDown"
                    @mousemove="onSpectralMouseMove"
                    @mouseup="onSpectralMouseUp"
                    @mouseleave="onSpectralMouseUp"
                    @contextmenu="onSpectralContextMenu"
                    @touchstart="onSpectralTouchStart"
                    @touchmove="onSpectralTouchMove"
                    @touchend="onSpectralTouchEnd"
                  />
                  <div v-if="!embeddingStats?.all_activations" class="spectral-empty">
                    {{ t('latentLab.crossmodal.synth.dimensions.hint') }}
                  </div>
                </div>

                <!-- Hover info + sort mode -->
                <div class="dim-info-row">
                  <span v-if="hoveredDim" class="dim-hover-info">
                    d{{ hoveredDim.dim }}:
                    {{ t('latentLab.crossmodal.synth.dimensions.hoverActivation') }}={{ hoveredDim.activation.toFixed(4) }}
                    <template v-if="spectralMode === 'relative' && hasABReference">
                      {{ t('latentLab.crossmodal.synth.dimensions.hoverMix') }}={{ (hoveredDim.offset * 100).toFixed(0) }}%
                    </template>
                    <template v-else>
                      {{ t('latentLab.crossmodal.synth.dimensions.hoverOffset') }}={{ hoveredDim.offset.toFixed(2) }}
                    </template>
                  </span>
                  <span v-if="embeddingStats?.sort_mode" class="dim-sort-mode">
                    {{ embeddingStats.sort_mode === 'diff'
                      ? t('latentLab.crossmodal.synth.dimensions.sortDiff')
                      : t('latentLab.crossmodal.synth.dimensions.sortMagnitude') }}
                  </span>
                </div>

                <!-- Controls Row (always visible, disabled when inactive) -->
                <div class="section-action-bar">
                  <button
                    class="dim-btn dim-btn-generate"
                    :disabled="generating || activeOffsetCount === 0"
                    @click="runSynth"
                  >
                    {{ t('latentLab.crossmodal.synth.dimensions.applyAndGenerate') }}
                  </button>
                  <button class="dim-btn dim-btn-undo" :disabled="!canUndo" @click="undo" :title="t('latentLab.crossmodal.synth.dimensions.undo')">
                    <img src="@/assets/icons/undo_24dp_E3E3E3_FILL0_wght400_GRAD0_opsz24.svg" alt="Undo" class="action-icon" />
                  </button>
                  <button class="dim-btn dim-btn-undo" :disabled="!canRedo" @click="redo" :title="t('latentLab.crossmodal.synth.dimensions.redo')">
                    <img src="@/assets/icons/redo_24dp_E3E3E3_FILL0_wght400_GRAD0_opsz24.svg" alt="Redo" class="action-icon" />
                  </button>
                  <span v-if="activeOffsetCount > 0" class="dim-offset-status">
                    {{ t('latentLab.crossmodal.synth.dimensions.activeOffsets', { count: activeOffsetCount }) }}
                  </span>
                  <button class="dim-btn dim-btn-reset" :disabled="activeOffsetCount === 0" @click="resetAllOffsets">
                    {{ t('latentLab.crossmodal.synth.dimensions.resetAll') }}
                  </button>
                </div>
              </div>
            </details>

            <!-- The explanation of the instrument, read in the quick guide
                 (InstrumentNote, docs/ELEMENT_STRUCTURE_REGISTRY.md). Its
                 heading is the menu title of this surface, its text is
                 `latentLab.crossmodal.synth.noteBody`, cut into paragraphs at the blank line,
                 and the titles it cites stand under it in LabReferences. -->
            <InstrumentNote :label="t('latentLab.crossmodal.synth.referencesTitle')">
              <h3>{{ t('latentLab.crossmodal.tabs.synth.label') }}</h3>
              <p
                v-for="(para, i) in t('latentLab.crossmodal.synth.noteBody').split('\n\n')"
                :key="i"
              >{{ para }}</p>
              <LabReferences
                :title="t('latentLab.crossmodal.synth.referencesTitle')"
                :items="REFERENCES"
                flat
              />
            </InstrumentNote>
          </section>

          <!-- The instrument that plays what the run came back with: the
               looper with its engine, modulation, filter, effects and
               sequencer, saving and MIDI. This side scrolls on its own
               (`.as-plot`). -->
          <section ref="plotEl" class="lab-plot as-plot">
            <!-- Looper Widget (collapsible, disabled when no audio) -->
            <details class="looper-widget lab-section" :open="looperOpen" @toggle="onLooperToggled"
                     :class="{ disabled: !looper.hasAudio.value }">
              <summary>{{ t('latentLab.crossmodal.synth.looperSection') }}</summary>
              <div class="looper-status">
                <span class="looper-indicator" :class="{ pulsing: transport === 'playing' }" />
                <span class="looper-label">
                  {{ transport === 'playing'
                    ? (engineMode === 'wavetable'
                      ? t('latentLab.crossmodal.synth.oscillating')
                      : (sequencer.isPlaying.value
                        ? t('latentLab.crossmodal.synth.sequencing')
                        : (loopMode !== 'oneshot' ? t('latentLab.crossmodal.synth.looping') : t('latentLab.crossmodal.synth.playing'))))
                    : (transport === 'generating' ? t('latentLab.crossmodal.generating') : t('latentLab.crossmodal.synth.stopped')) }}
                </span>
                <span v-if="looper.bufferDuration.value > 0" class="looper-duration">
                  {{ looper.bufferDuration.value.toFixed(2) }}s
                </span>
                <button class="test-btn" :disabled="!hasLoadedAudio || generating" @click="testNote">
                  {{ t('latentLab.crossmodal.synth.testNote') }}
                </button>
              </div>
              <!-- Waveform + region selection (visible in both engine modes) -->
              <div v-if="looper.hasAudio.value" class="loop-interval">
                <div class="xm-slider-header">
                  <label>{{ engineMode === 'wavetable' ? t('latentLab.crossmodal.synth.extractionRegion') : t('latentLab.crossmodal.synth.loopInterval') }}</label>
                  <span class="xm-slider-value">
                    {{ (looper.loopStartFrac.value * looper.bufferDuration.value).toFixed(3) }}s
                    – {{ (looper.loopEndFrac.value * looper.bufferDuration.value).toFixed(3) }}s
                  </span>
                </div>
                <div class="waveform-loop-container">
                  <canvas ref="waveformCanvasRef" class="waveform-canvas" />
                  <div class="dual-range">
                    <input
                      type="range"
                      :value="looper.loopStartFrac.value"
                      min="0"
                      max="1"
                      step="0.001"
                      class="range-start"
                      :disabled="!looper.hasAudio.value"
                      @input="onLoopStartInput"
                    />
                    <input
                      type="range"
                      :value="looper.loopEndFrac.value"
                      min="0"
                      max="1"
                      step="0.001"
                      class="range-end"
                      :disabled="!looper.hasAudio.value"
                      @input="onLoopEndInput"
                    />
                  </div>
                </div>
              </div>

              <!-- ═══════ BOX 1: ENGINE ═══════ -->
              <div class="synth-box">
                <!-- Engine Switch: Looper vs Wavetable -->
                <div class="section-toggle engine-switch-row">
                  <label class="inline-toggle" :class="{ active: engineMode === 'looper' }">
                    <input type="radio" value="looper" :checked="engineMode === 'looper'" @change="setEngineMode('looper')" />
                    {{ t('latentLab.crossmodal.synth.engineLooper') }}
                  </label>
                  <label class="inline-toggle" :class="{ active: engineMode === 'wavetable' }" :title="!wavetableOsc.hasFrames.value ? 'Generate first' : ''">
                    <input type="radio" value="wavetable" :checked="engineMode === 'wavetable'" :disabled="!wavetableOsc.hasFrames.value" @change="setEngineMode('wavetable')" />
                    {{ t('latentLab.crossmodal.synth.engineWavetable') }}
                    <span v-if="wavetableOsc.hasFrames.value" class="frame-badge">{{ wavetableOsc.frameCount.value }}</span>
                  </label>
                </div>

                <!-- Looper options -->
                <div v-if="engineMode === 'looper'" class="looper-options">
                  <div class="loop-mode-row">
                    <label class="inline-toggle" :class="{ active: loopMode === 'oneshot' }">
                      <input type="radio" value="oneshot" :checked="loopMode === 'oneshot'" @change="setLoopMode('oneshot')" />
                      {{ t('latentLab.crossmodal.synth.loopOff') }}
                    </label>
                    <label class="inline-toggle" :class="{ active: loopMode === 'loop' }">
                      <input type="radio" value="loop" :checked="loopMode === 'loop'" @change="setLoopMode('loop')" />
                      {{ t('latentLab.crossmodal.synth.loopToggle') }}
                    </label>
                    <label class="inline-toggle" :class="{ active: loopMode === 'pingpong' }">
                      <input type="radio" value="pingpong" :checked="loopMode === 'pingpong'" @change="setLoopMode('pingpong')" />
                      {{ t('latentLab.crossmodal.synth.loopPingPong') }}
                    </label>
                  </div>
                  <div v-if="loopMode !== 'oneshot'" class="loop-options">
                    <label class="inline-toggle">
                      <input type="checkbox" :checked="looper.loopOptimize.value" :disabled="!looper.hasAudio.value" @change="onOptimizeChange" />
                      {{ t('latentLab.crossmodal.synth.loopOptimize') }}
                    </label>
                    <span v-if="looper.loopOptimize.value" class="optimized-hint">
                      → {{ (looper.optimizedEndFrac.value * looper.bufferDuration.value).toFixed(3) }}s
                    </span>
                  </div>
                  <!-- Crossfade -->
                  <div v-if="!sequencerOn" class="transpose-row">
                    <label>{{ t('latentLab.crossmodal.synth.crossfade') }}</label>
                    <input type="range" :value="looper.crossfadeMs.value" min="0" max="500" step="10" :disabled="!looper.hasAudio.value" @input="onCrossfadeInput" />
                    <span class="transpose-value">{{ looper.crossfadeMs.value }}ms</span>
                  </div>
                </div>

                <!-- Wavetable controls -->
                <div v-if="wavetableOn" class="wavetable-controls">
                  <div class="wavetable-mode-row">
                    <label class="inline-toggle" :class="{ active: wtMode === 'extract' }" @click="wtMode = 'extract'">
                      <input type="radio" value="extract" :checked="wtMode === 'extract'" />
                      {{ t('latentLab.crossmodal.synth.wavetableExtract') }}
                    </label>
                    <label class="inline-toggle" :class="{ active: wtMode === 'semantic' }" @click="wtMode = 'semantic'">
                      <input type="radio" value="semantic" :checked="wtMode === 'semantic'" />
                      {{ t('latentLab.crossmodal.synth.wavetableSemantic') }}
                    </label>
                    <button v-if="wtMode === 'extract' && looper.hasAudio.value" class="wt-reextract-btn" @click="reextractFromRegion">
                      {{ t('latentLab.crossmodal.synth.wtReextract') }}
                    </button>
                  </div>
                  <div v-if="wtMode === 'semantic'" class="wt-build-section" v-memo="[wtBuildAxis, wtBuildFrameCount, wtBuilding, wtStopping, wtBuildProgress, wtBuildProgressCurrent]">
                    <div class="wt-build-row">
                      <select v-model="wtBuildAxis" class="wt-axis-select">
                        <option value="">{{ t('latentLab.crossmodal.synth.wtSelectAxis') }}</option>
                        <optgroup :label="t('latentLab.crossmodal.synth.semanticAxes.groupSemantic')">
                          <option v-for="ax in semanticAxisList" :key="ax.name" :value="ax.name">
                            {{ ax.pole_b }} ↔ {{ ax.pole_a }}
                          </option>
                        </optgroup>
                        <optgroup v-if="pcaAxisList.length" :label="t('latentLab.crossmodal.synth.semanticAxes.groupPCA')">
                          <option v-for="ax in pcaAxisList" :key="ax.name" :value="ax.name">
                            {{ ax.pole_b }} ↔ {{ ax.pole_a }}
                          </option>
                        </optgroup>
                      </select>
                      <select v-model.number="wtBuildFrameCount" class="wt-frame-select">
                        <option :value="8">8</option>
                        <option :value="16">16</option>
                        <option :value="32">32</option>
                      </select>
                      <!-- While the sweep runs this button stops it (UCD-771). -->
                      <button class="wt-build-btn" :disabled="!wtBuildAxis || wtStopping" @click="wtBuilding ? wtCancel() : buildSemanticWavetable()">
                        {{ wtBuilding ? t(wtStopping ? 'common.stopping' : 'common.stop') : t('latentLab.crossmodal.synth.wtBuild') }}
                      </button>
                    </div>
                    <div v-if="wtBuilding" class="wt-progress">
                      <div class="wt-progress-bar" :style="{ width: `${wtBuildProgress}%` }" />
                      <span class="wt-progress-label">{{ wtBuildProgressCurrent }}/{{ wtBuildFrameCount }}</span>
                    </div>
                  </div>
                  <!-- Scan position with range brackets -->
                  <div class="xm-slider-header">
                    <label>{{ t('latentLab.crossmodal.synth.wavetableScan') }}</label>
                    <span class="xm-slider-value">
                      {{ scanDisplayFrame }} / {{ wavetableOsc.frameCount.value }}
                      <template v-if="wavetableOsc.detectedPitch.value > 0">
                        @ {{ Math.round(wavetableOsc.detectedPitch.value) }} Hz
                      </template>
                    </span>
                  </div>
                  <div class="wt-scan-track" ref="scanTrackEl">
                    <div class="wt-range-band" :style="rangeBandStyle" />
                    <div class="wt-bracket wt-bracket-start" :style="{ left: `${rangeStartPct}%` }" @pointerdown.prevent="startBracketDrag('start', $event)" />
                    <div class="wt-bracket wt-bracket-end" :style="{ left: `${rangeEndPct}%` }" @pointerdown.prevent="startBracketDrag('end', $event)" />
                    <div class="wt-scan-marker" :style="{ left: `${scanMarkerPct}%` }" />
                    <div v-if="driftMarkerPct('wt_scan', wavetableScan, 0, 1) >= 0" class="drift-marker drift-marker-wt" :style="{ left: driftMarkerPct('wt_scan', wavetableScan, 0, 1) + '%' }" />
                    <input type="range" :value="wavetableScan" min="0" max="1" step="0.01" @input="onScanInput" />
                  </div>
                  <label class="inline-toggle" :class="{ active: wtInterpolate }">
                    <input type="checkbox" :checked="wtInterpolate" @change="onWtInterpolateChange" />
                    {{ t('latentLab.crossmodal.synth.wtInterpolate') }}
                  </label>
                  <!-- Frame waveform visualizer -->
                  <canvas v-if="wavetableOsc.hasFrames.value" ref="wtFrameCanvasRef" class="wt-frame-canvas" />
                </div>

                <!-- Normalize + Peak -->
                <div class="normalize-row">
                  <label class="normalize-toggle">
                    <input type="checkbox" :checked="looper.normalizeOn.value" :disabled="!looper.hasAudio.value" @change="onNormalizeChange" />
                    {{ t('latentLab.crossmodal.synth.normalize') }}
                  </label>
                  <span v-if="looper.peakAmplitude.value > 0" class="peak-display">
                    {{ t('latentLab.crossmodal.synth.peak') }}: {{ looper.peakAmplitude.value.toFixed(3) }}
                  </span>
                </div>
              </div>

              <!-- ═══════ BOX 2: ENVELOPES ═══════ -->
              <!-- ═══════ BOX 2: MODULATION (3 Envelopes + 2 LFOs) ═══════ -->
              <div class="synth-box">
                <!-- 3 ADSR Envelopes -->
                <div v-for="(env, idx) in modulation.envs" :key="'env'+idx" v-memo="[env.target.value, env.loop.value, env.attackMs.value, env.decayMs.value, env.sustain.value, env.releaseMs.value, env.amount.value]" class="adsr-section">
                  <div class="mod-header">
                    <h5>ENV {{ idx + 1 }}</h5>
                    <select class="mod-target-select" :value="env.target.value" @change="modulation.setEnvParam(idx, 'target', ($event.target as HTMLSelectElement).value as ModTarget)">
                      <option v-for="t in MOD_TARGETS" :key="t" :value="t">{{ t === 'none' ? '—' : t.toUpperCase() }}</option>
                    </select>
                    <label class="inline-toggle loop-toggle">
                      <input type="checkbox" :checked="env.loop.value" @change="modulation.setEnvParam(idx, 'loop', ($event.target as HTMLInputElement).checked)" />
                      Loop
                    </label>
                  </div>
                  <div v-if="env.target.value !== 'none'" class="adsr-grid">
                    <div class="adsr-slider">
                      <label>A</label>
                      <input type="range" v-model.number="env.attackMs.value" min="0" max="2000" step="1" />
                      <span class="adsr-value">{{ env.attackMs.value }}ms</span>
                    </div>
                    <div class="adsr-slider">
                      <label>D</label>
                      <input type="range" v-model.number="env.decayMs.value" min="0" max="2000" step="1" />
                      <span class="adsr-value">{{ env.decayMs.value }}ms</span>
                    </div>
                    <div class="adsr-slider">
                      <label>S</label>
                      <input type="range" v-model.number="env.sustain.value" min="0" max="1" step="0.01" />
                      <span class="adsr-value">{{ env.sustain.value.toFixed(2) }}</span>
                    </div>
                    <div class="adsr-slider">
                      <label>R</label>
                      <input type="range" v-model.number="env.releaseMs.value" min="0" max="3000" step="1" />
                      <span class="adsr-value">{{ env.releaseMs.value }}ms</span>
                    </div>
                    <div class="adsr-slider">
                      <label>Amt</label>
                      <input type="range" v-model.number="env.amount.value" min="0" max="1" step="0.01" />
                      <span class="adsr-value">{{ env.amount.value.toFixed(2) }}</span>
                    </div>
                  </div>
                </div>

                <!-- 2 LFOs -->
                <div v-for="(lfo, idx) in modulation.lfos" :key="'lfo'+idx" v-memo="[lfo.target.value, lfo.rate.value, lfo.depth.value, lfo.waveform.value, lfo.mode.value]" class="adsr-section">
                  <div class="mod-header">
                    <h5>LFO {{ idx + 1 }}</h5>
                    <select class="mod-target-select" :value="lfo.target.value" @change="modulation.setLfoParam(idx, 'target', ($event.target as HTMLSelectElement).value)">
                      <option v-for="t in MOD_TARGETS" :key="t" :value="t">{{ t === 'none' ? '—' : t.toUpperCase() }}</option>
                    </select>
                    <select v-if="lfo.target.value !== 'none'" class="lfo-select" :value="lfo.waveform.value" @change="modulation.setLfoParam(idx, 'waveform', ($event.target as HTMLSelectElement).value)">
                      <option value="sine">Sine</option>
                      <option value="triangle">Tri</option>
                      <option value="square">Sq</option>
                      <option value="sawtooth">Saw</option>
                    </select>
                    <select v-if="lfo.target.value !== 'none'" class="lfo-select" :value="lfo.mode.value" @change="modulation.setLfoParam(idx, 'mode', ($event.target as HTMLSelectElement).value)">
                      <option value="free">Free</option>
                      <option value="trigger">Trig</option>
                    </select>
                  </div>
                  <div v-if="lfo.target.value !== 'none'" class="adsr-grid">
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.filter.lfoRate') }}</label>
                      <input type="range" :value="lfoRateToSlider(lfo.rate.value)" min="0" max="1" step="0.001" @input="modulation.setLfoParam(idx, 'rate', sliderToLfoRate(Number(($event.target as HTMLInputElement).value)))" />
                      <span class="adsr-value">{{ lfo.rate.value.toFixed(1) }} Hz</span>
                    </div>
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.filter.lfoDepth') }}</label>
                      <input type="range" :value="lfo.depth.value" min="0" max="1" step="0.01" @input="modulation.setLfoParam(idx, 'depth', Number(($event.target as HTMLInputElement).value))" />
                      <span class="adsr-value">{{ lfo.depth.value.toFixed(2) }}</span>
                    </div>
                  </div>
                </div>

              </div>

              <!-- ═══════ BOX 2b: DRIFT LFOs ═══════ -->
              <div class="synth-box">
                <h5 class="box-title">DRIFT</h5>
                <div v-for="(dlfo, idx) in driftLfo.lfos" :key="'drift'+idx" v-memo="[dlfo.target.value, dlfo.rate.value, dlfo.depth.value, dlfo.waveform.value]" class="adsr-section">
                  <div class="mod-header">
                    <h5>DRIFT {{ idx + 1 }}</h5>
                    <select class="mod-target-select" :value="dlfo.target.value" @change="driftLfo.setParam(idx, 'target', ($event.target as HTMLSelectElement).value as DriftTarget)">
                      <option v-for="t in DRIFT_TARGETS" :key="t" :value="t">{{ t === 'none' ? '—' : t.replace('sem_axis_', 'Axis ').replace('wt_scan', 'WT Scan').replace('alpha', 'Alpha') }}</option>
                    </select>
                    <select v-if="dlfo.target.value !== 'none'" class="lfo-select" :value="dlfo.waveform.value" @change="driftLfo.setParam(idx, 'waveform', ($event.target as HTMLSelectElement).value)">
                      <option value="sine">Sine</option>
                      <option value="triangle">Tri</option>
                      <option value="square">Sq</option>
                      <option value="sawtooth">Saw</option>
                    </select>
                  </div>
                  <div v-if="dlfo.target.value !== 'none'" class="adsr-grid">
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.controls.rate') }}</label>
                      <input type="range" :value="driftRateToSlider(dlfo.rate.value)" min="0" max="1" step="0.001" @input="driftLfo.setParam(idx, 'rate', sliderToDriftRate(Number(($event.target as HTMLInputElement).value)))" />
                      <span class="adsr-value">{{ formatDriftRate(dlfo.rate.value) }}</span>
                    </div>
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.controls.depth') }}</label>
                      <input type="range" :value="driftDepthToSlider(dlfo.depth.value)" min="0" max="1" step="0.001" @input="driftLfo.setParam(idx, 'depth', sliderToDriftDepth(Number(($event.target as HTMLInputElement).value)))" />
                      <span class="adsr-value">{{ formatDriftDepth(dlfo.depth.value) }}</span>
                    </div>
                  </div>
                </div>
                <div class="drift-autoregen">
                  <label class="inline-toggle">
                    <input type="checkbox" v-model="autoRegenEnabled" />
                    Auto-Regen
                  </label>
                  <span v-if="regenInFlight" class="regen-badge generating wait-ring" role="status">GEN</span>
                  <span v-else-if="pendingBase64" class="regen-badge ready">RDY</span>
                </div>
              </div>

              <!-- ═══════ BOX 3: FILTER ═══════ -->
              <div class="synth-box" v-memo="[filter.enabled.value, filter.type.value, filter.slope.value, filter.cutoff.value, filter.resonance.value, filter.mix.value, filter.kbdTrack.value]">
                <div class="section-toggle">
                  <label class="inline-toggle">
                    <input type="checkbox" :checked="filter.enabled.value" @change="filter.setEnabled(($event.target as HTMLInputElement).checked)" />
                    {{ t('latentLab.crossmodal.synth.filter.title') }}
                  </label>
                  <select v-if="filter.enabled.value" class="filter-type-select" :value="filter.type.value" @change="filter.setType(($event.target as HTMLSelectElement).value as FilterType)">
                    <option value="lowpass">LP</option>
                    <option value="highpass">HP</option>
                    <option value="bandpass">BP</option>
                  </select>
                  <select v-if="filter.enabled.value" class="filter-type-select" :value="filter.slope.value" @change="filter.setSlope(($event.target as HTMLSelectElement).value as any)">
                    <option value="12">12dB</option>
                    <option value="24">24dB</option>
                  </select>
                </div>

                <div v-if="filter.enabled.value" class="filter-params">
                  <div class="adsr-grid">
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.filter.cutoff') }}</label>
                      <input type="range" :value="filter.cutoff.value" min="0" max="1" step="0.005" @input="filter.setCutoff(Number(($event.target as HTMLInputElement).value))" />
                      <span class="adsr-value">{{ Math.round(normalizedToFreq(filter.cutoff.value)) }} Hz</span>
                    </div>
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.filter.resonance') }}</label>
                      <input type="range" :value="filter.resonance.value" min="0" max="1" step="0.01" @input="filter.setResonance(Number(($event.target as HTMLInputElement).value))" />
                      <span class="adsr-value">{{ filter.resonance.value.toFixed(2) }}</span>
                    </div>
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.filter.mix') }}</label>
                      <input type="range" :value="filter.mix.value" min="0" max="1" step="0.01" @input="filter.setMix(Number(($event.target as HTMLInputElement).value))" />
                      <span class="adsr-value">{{ Math.round(filter.mix.value * 100) }}%</span>
                    </div>
                    <div class="adsr-slider">
                      <label>{{ t('latentLab.crossmodal.synth.filter.kbdTrack') }}</label>
                      <input type="range" :value="filter.kbdTrack.value" min="0" max="1" step="0.01" @input="filter.setKbdTrack(Number(($event.target as HTMLInputElement).value))" />
                      <span class="adsr-value">{{ Math.round(filter.kbdTrack.value * 100) }}%</span>
                    </div>
                  </div>

                  <!-- Modulators route to filter cutoff via the modulation bank -->
                </div>
              </div>

              <!-- ═══════ BOX 4: EFFECTS (Delay + Reverb) ═══════ -->
              <div class="synth-box" v-memo="[effects.delayEnabled.value, effects.delayTimeMs.value, effects.delayFeedback.value, effects.delayDamp.value, effects.delayDampFreq.value, effects.delayMix.value, effects.reverbEnabled.value, effects.reverbMix.value, effects.reverbVariant.value, effects.reverbLoaded.value]">
                <!-- Delay -->
                <div class="section-toggle">
                  <label class="inline-toggle">
                    <input type="checkbox" :checked="effects.delayEnabled.value" @change="effects.setDelayEnabled(($event.target as HTMLInputElement).checked)" />
                    {{ t('latentLab.crossmodal.synth.controls.delay') }}
                  </label>
                </div>
                <div v-if="effects.delayEnabled.value" class="effects-params">
                  <div class="adsr-slider">
                    <label>Time</label>
                    <input type="range" :value="delayTimeToSlider(effects.delayTimeMs.value)" min="0" max="1" step="0.001" @input="effects.setDelayTime(sliderToDelayTime(Number(($event.target as HTMLInputElement).value)))" />
                    <span class="adsr-value">{{ effects.delayTimeMs.value }}ms</span>
                  </div>
                  <div class="adsr-slider">
                    <label>{{ t('latentLab.crossmodal.synth.controls.feedback') }}</label>
                    <input type="range" :value="effects.delayFeedback.value" min="0" max="0.85" step="0.01" @input="effects.setDelayFeedback(Number(($event.target as HTMLInputElement).value))" />
                    <span class="adsr-value">{{ effects.delayFeedback.value.toFixed(2) }}</span>
                  </div>
                  <div class="adsr-slider">
                    <label>{{ t('latentLab.crossmodal.synth.controls.damping') }}</label>
                    <input type="range" :value="effects.delayDamp.value" min="0" max="1" step="0.01" @input="effects.setDelayDamp(Number(($event.target as HTMLInputElement).value))" />
                    <span class="adsr-value">{{ effects.delayDampFreq.value }}Hz</span>
                  </div>
                  <div class="adsr-slider">
                    <label>{{ t('latentLab.crossmodal.synth.controls.mix') }}</label>
                    <input type="range" :value="effects.delayMix.value" min="0" max="1" step="0.01" @input="effects.setDelayMix(Number(($event.target as HTMLInputElement).value))" />
                    <span class="adsr-value">{{ effects.delayMix.value.toFixed(2) }}</span>
                  </div>
                </div>
                <!-- Reverb -->
                <div class="section-toggle">
                  <label class="inline-toggle">
                    <input type="checkbox" :checked="effects.reverbEnabled.value" @change="effects.setReverbEnabled(($event.target as HTMLInputElement).checked)" />
                    {{ t('latentLab.crossmodal.synth.controls.reverb') }}
                  </label>
                  <select
                    v-if="effects.reverbEnabled.value"
                    class="arp-select"
                    :value="effects.reverbVariant.value"
                    @change="effects.setReverbVariant(($event.target as HTMLSelectElement).value as any)"
                  >
                    <option value="bright">Bright</option>
                    <option value="medium">Medium</option>
                    <option value="dark">Dark</option>
                  </select>
                </div>
                <div v-if="effects.reverbEnabled.value" class="effects-params">
                  <div class="adsr-slider">
                    <label>{{ t('latentLab.crossmodal.synth.controls.mix') }}</label>
                    <input type="range" :value="effects.reverbMix.value" min="0" max="1" step="0.01" @input="effects.setReverbMix(Number(($event.target as HTMLInputElement).value))" />
                    <span class="adsr-value">{{ effects.reverbMix.value.toFixed(2) }}</span>
                  </div>
                </div>
              </div>

              <!-- ═══════ BOX 4: SEQUENCER / ARPEGGIATOR ═══════ -->
              <div class="synth-box">
                <!-- Keyboard -->
                <div class="keyboard-row">
                  <button
                    v-for="(note, idx) in keyboardNotes"
                    :key="idx"
                    class="key-btn"
                    :class="{ black: note.black, active: activeKeyNote === note.midi }"
                    :disabled="!hasLoadedAudio"
                    @pointerdown="onKeyDown_key(note.midi)"
                    @pointerup="onKeyUp_key"
                    @pointerleave="onKeyUp_key"
                  >{{ note.label }}</button>
                  <button
                    class="key-btn hold-btn"
                    :class="{ active: holdActive }"
                    :disabled="!hasLoadedAudio"
                    @click="toggleHold"
                  >{{ t('latentLab.crossmodal.synth.controls.hold') }}</button>
                </div>

                <!-- Sequencer -->
                <div class="section-toggle">
                  <label class="inline-toggle">
                    <input type="checkbox" :checked="sequencerEnabled" @change="setSequencerEnabled(($event.target as HTMLInputElement).checked)" />
                    {{ t('latentLab.crossmodal.synth.sequencerToggle') }}
                  </label>
                </div>
                <div v-if="sequencerEnabled" class="sequencer-controls">
                  <div class="sequencer-transport">
                    <button class="seq-play-btn" :disabled="!looper.hasAudio.value" @click="toggleSequencer">
                      {{ sequencer.isPlaying.value ? t('latentLab.crossmodal.synth.sequencer.stop') : t('latentLab.crossmodal.synth.sequencer.play') }}
                    </button>
                    <div class="seq-step-count">
                      <button v-for="opt in sequencer.stepCountOptions" :key="opt" class="step-count-btn" :class="{ active: sequencer.stepCount.value === opt }" @click="sequencer.setStepCount(opt)">{{ opt }}</button>
                    </div>
                    <div class="seq-division">
                      <button v-for="div in sequencer.noteDivisions" :key="div" class="division-btn" :class="{ active: sequencer.division.value === div }" @click="sequencer.setDivision(div)">{{ div }}</button>
                    </div>
                    <div class="seq-division">
                      <button v-for="oct in [-1, 0, 1]" :key="oct" class="division-btn" :class="{ active: seqOctave === oct }" @click="seqOctave = oct">{{ oct > 0 ? `+${oct}` : oct }}</button>
                    </div>
                    <span v-if="sequencer.midiClockActive.value" class="midi-sync-badge">
                      {{ t('latentLab.crossmodal.synth.sequencer.midiSync') }}
                      <template v-if="sequencer.midiClockBpm.value > 0"> {{ sequencer.midiClockBpm.value }}</template>
                    </span>
                  </div>
                  <div class="sequencer-settings-row" v-memo="[sequencer.presetIndex.value, sequencer.bpm.value, sequencer.midiClockActive.value, sequencer.midiClockBpm.value, sequencer.stepCount.value, sequencer.division.value, sequencer.steps[0]?.gate, sequencer.glideTime.value]">
                    <div class="sequencer-preset">
                      <label>{{ t('latentLab.crossmodal.synth.sequencer.preset') }}</label>
                      <select :value="sequencer.presetIndex.value" @change="onPresetChange">
                        <option :value="-1">—</option>
                        <option v-for="(p, idx) in sequencer.presets" :key="idx" :value="idx">
                          {{ t(`latentLab.crossmodal.synth.sequencer.patterns.${p.name}`) }}
                        </option>
                      </select>
                    </div>
                    <div class="sequencer-bpm">
                      <label>{{ t('latentLab.crossmodal.synth.sequencer.bpm') }}</label>
                      <input type="range" :value="sequencer.bpm.value" min="60" max="200" step="1" :disabled="sequencer.midiClockActive.value" @input="onBpmInput" />
                      <span class="seq-bpm-value">{{ sequencer.midiClockActive.value ? sequencer.midiClockBpm.value : sequencer.bpm.value }}</span>
                    </div>
                    <div class="sequencer-gate">
                      <label>{{ t('latentLab.crossmodal.synth.controls.gate') }}</label>
                      <input type="range" :value="sequencer.steps[0]?.gate ?? 0.8" min="0.1" max="1" step="0.05" @input="sequencer.setAllGates(Number(($event.target as HTMLInputElement).value))" />
                      <span class="seq-bpm-value">{{ Math.round((sequencer.steps[0]?.gate ?? 0.8) * 100) }}%</span>
                    </div>
                    <div class="sequencer-glide">
                      <label>{{ t('latentLab.crossmodal.synth.sequencer.glideTime') }}</label>
                      <input type="range" :value="sequencer.glideTime.value" min="10" max="500" step="5" @input="sequencer.setGlideTime(Number(($event.target as HTMLInputElement).value))" />
                      <span class="seq-bpm-value">{{ sequencer.glideTime.value }}ms</span>
                    </div>
                  </div>
                  <div class="seq-grid" :class="`seq-grid-${sequencer.stepCount.value}`">
                    <div v-for="(step, idx) in sequencer.steps" :key="idx" class="seq-step" :class="{ active: step.active, playing: sequencer.isPlaying.value && sequencer.currentStep.value === idx, muted: !step.active }">
                      <span class="seq-step-num">{{ idx + 1 }}</span>
                      <input type="range" class="seq-semitone-slider" :value="step.semitone" min="-24" max="24" step="1" orient="vertical" @input="onStepSemitoneInput(idx, $event)" />
                      <span class="seq-semitone-val">{{ step.semitone > 0 ? `+${step.semitone}` : step.semitone }}</span>
                      <button class="seq-step-toggle" :class="{ on: step.active, playing: sequencer.isPlaying.value && sequencer.currentStep.value === idx }" @click="sequencer.setStepActive(idx, !step.active)" />
                      <button class="seq-glide-btn" :class="{ on: step.glide }" @click="sequencer.setStepGlide(idx, !step.glide)" title="Glide">G</button>
                      <input type="range" class="seq-velocity-slider" :value="step.velocity" min="0" max="1" step="0.05" @input="onStepVelocityInput(idx, $event)" />
                    </div>
                  </div>
                </div>

                <!-- Arpeggiator -->
                <div class="section-toggle" v-memo="[arpeggiator.enabled.value, arpeggiator.pattern.value, arpeggiator.rate.value, arpeggiator.octaveRange.value]">
                  <label class="inline-toggle">
                    <input type="checkbox" :checked="arpeggiator.enabled.value" @change="arpeggiator.setEnabled(($event.target as HTMLInputElement).checked)" />
                    {{ t('latentLab.crossmodal.synth.arpeggiator') }}
                  </label>
                  <select v-if="arpeggiator.enabled.value" class="arp-select" :value="arpeggiator.pattern.value" @change="arpeggiator.setPattern(($event.target as HTMLSelectElement).value as 'up' | 'down' | 'updown' | 'random')">
                    <option value="up">{{ t('latentLab.crossmodal.synth.arpeggiatorPatterns.up') }}</option>
                    <option value="down">{{ t('latentLab.crossmodal.synth.arpeggiatorPatterns.down') }}</option>
                    <option value="updown">{{ t('latentLab.crossmodal.synth.arpeggiatorPatterns.updown') }}</option>
                    <option value="random">{{ t('latentLab.crossmodal.synth.arpeggiatorPatterns.random') }}</option>
                  </select>
                  <select v-if="arpeggiator.enabled.value" class="arp-select" :value="arpeggiator.rate.value" @change="arpeggiator.setRate(($event.target as HTMLSelectElement).value as any)">
                    <option value="1/4">1/4</option>
                    <option value="1/8">1/8</option>
                    <option value="1/16">1/16</option>
                    <option value="1/32">1/32</option>
                    <option value="1/4T">1/4T</option>
                    <option value="1/8T">1/8T</option>
                    <option value="1/16T">1/16T</option>
                  </select>
                  <select v-if="arpeggiator.enabled.value" class="arp-select" :value="arpeggiator.octaveRange.value" @change="arpeggiator.setOctaveRange(Number(($event.target as HTMLSelectElement).value))">
                    <option :value="1">1 Oct</option>
                    <option :value="2">2 Oct</option>
                    <option :value="3">3 Oct</option>
                    <option :value="4">4 Oct</option>
                  </select>
                </div>
              </div>
            </details>

            <!-- Preset Export/Import -->
            <div class="synth-box preset-box">
              <div class="save-row">
                <button class="save-btn record-btn" :class="{ recording: isRecording }" @click="toggleRecording">
                  <span class="record-dot" />
                  {{ isRecording ? t('latentLab.crossmodal.synth.stopRecording') : t('latentLab.crossmodal.synth.record') }}
                </button>
                <button class="save-btn" :disabled="!looper.hasAudio.value" @click="saveRaw">
                  {{ t('latentLab.crossmodal.synth.saveRaw') }}
                </button>
                <button v-if="engineMode === 'looper' && !sequencerOn" class="save-btn" :disabled="!looper.hasAudio.value" @click="saveLoop">
                  {{ t('latentLab.crossmodal.synth.saveLoop') }}
                </button>
                <span class="save-separator" />
                <button class="save-btn" @click="exportPreset">
                  {{ t('latentLab.crossmodal.synth.preset.export') }}
                </button>
                <button class="save-btn" @click="() => presetFileInput?.click()">
                  {{ t('latentLab.crossmodal.synth.preset.import') }}
                </button>
                <input ref="presetFileInput" type="file" accept=".json" style="display:none" @change="importPreset" />
              </div>
            </div>

            <!-- MIDI Section (collapsed by default) -->
            <details class="midi-section lab-section" :open="midiOpen" @toggle="onMidiToggle">
              <summary>{{ t('latentLab.crossmodal.synth.midiSection') }}</summary>
              <div class="midi-content">
                <div v-if="!midi.isSupported.value" class="midi-unsupported">
                  {{ t('latentLab.crossmodal.synth.midiUnsupported') }}
                </div>
                <template v-else>
                  <div class="midi-input-select">
                    <label>{{ t('latentLab.crossmodal.synth.midiInput') }}</label>
                    <select
                      :value="midi.selectedInputId.value"
                      @change="onMidiInputChange"
                    >
                      <option :value="null">{{ t('latentLab.crossmodal.synth.midiNone') }}</option>
                      <option v-for="inp in midi.inputs.value" :key="inp.id" :value="inp.id">
                        {{ inp.name }}
                      </option>
                    </select>
                  </div>
                  <div class="midi-mapping-table">
                    <h5>{{ t('latentLab.crossmodal.synth.midiMappings') }}</h5>
                    <table>
                      <tbody>
                        <tr><td>CC1</td><td>{{ t('latentLab.crossmodal.synth.alpha') }}</td></tr>
                        <tr><td>CC2</td><td>{{ t('latentLab.crossmodal.synth.magnitude') }}</td></tr>
                        <tr><td>CC3</td><td>{{ t('latentLab.crossmodal.synth.noise') }}</td></tr>
                        <tr><td>CC5</td><td>{{ t('latentLab.crossmodal.synth.midiScan') }}</td></tr>
                        <tr><td>CC64</td><td>{{ t('latentLab.crossmodal.synth.loop') }}</td></tr>
                        <tr><td>{{ t('latentLab.crossmodal.synth.midiNoteC3') }}</td><td>{{ t('latentLab.crossmodal.synth.midiGenerate') }}</td></tr>
                        <tr><td>{{ t('latentLab.crossmodal.synth.midiPitch') }}</td><td>{{ t('latentLab.crossmodal.synth.transpose') }}</td></tr>
                      </tbody>
                    </table>
                  </div>
                </template>
              </div>
            </details>
          </section>
        </div>
      </div>
    </div>

    <InterceptionPresetOverlay
      :visible="showPresetOverlay"
      single
      @close="showPresetOverlay = false"
      @preset-selected="handlePresetSelected"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted, onBeforeUnmount, onActivated, onDeactivated, nextTick, toRef } from 'vue'
import { usePictureTemplate } from '@/composables/usePictureTemplate'
import { usePageContextStore } from '@/stores/pageContext'
import type { PageContext } from '@/composables/usePageContext'
import { useI18n } from 'vue-i18n'
import { formatEnGloss } from '@/lib/promptPresets'
import {
  apiPost,
  bringFailureIntoView,
  generationErrorFor as labErrorText,
  interceptPrompt,
  perspectiveFailureText,
  refusalKeyOf,
  reportRefusal,
} from '@/composables/useLabRun'
import { apiBase } from '@/services/labApi'
import { isAbortError } from '@/services/directRun'
import { useRunCancel } from '@/composables/useRunCancel'
import { useAudioLooper } from '@/composables/useAudioLooper'
import { useWavetableOsc } from '@/composables/useWavetableOsc'
import { useModulation, type ModTarget, type LfoWaveform, MOD_TARGETS } from '@/composables/useModulation'
import { useDriftLfo, type DriftTarget, type DriftWaveform, DRIFT_TARGETS, TARGET_RANGES, sliderToDriftRate, driftRateToSlider, formatDriftRate, sliderToDriftDepth, driftDepthToSlider, formatDriftDepth } from '@/composables/useDriftLfo'
import { useWebMidi } from '@/composables/useWebMidi'
import { useStepSequencer } from '@/composables/useStepSequencer'
import { useArpeggiator } from '@/composables/useArpeggiator'
import { useEffects, type PlateVariant } from '@/composables/useEffects'
import { useFilter, type FilterType, normalizedToFreq } from '@/composables/useFilter'
import MediaInputBox from '@/components/MediaInputBox.vue'
import ColumnFold from '@/components/ColumnFold.vue'
import InstrumentNote from '@/components/InstrumentNote.vue'
import LabReferences, { type LabReference } from '@/components/LabReferences.vue'
import ShellRun from '@/components/ShellRun.vue'
import SeedControl from '@/components/SeedControl.vue'
import PromptExamples from '@/components/PromptExamples.vue'
import InterceptionPresetOverlay from '@/components/InterceptionPresetOverlay.vue'
import { useDeviceId } from '@/composables/useDeviceId'
import { useAppClipboard } from '@/composables/useAppClipboard'
import { useLatentLabRecorder, type InstrumentRun } from '@/composables/useLatentLabRecorder'
import { useSeedAutomatic, STANDARD_SEED } from '@/composables/useSeedAutomatic'
import { useInstrumentRuns } from '@/composables/useInstrumentRuns'
import type { DrawerItem } from '@/components/canvas/OutputDrawer.vue'
import { useDetailsState } from '@/composables/useDetailsState'
import { downloadMarkedBlob } from '@/composables/useMediaMarking'
import { downloadBlob as saveFileAsIs } from '@/lib/downloadMedia'

const { t, locale } = useI18n()

/**
 * The titles the explanation box cites: the audio model, its predecessor with
 * a paper, its text encoder, and the direction built from word pairs that the
 * semantic axes share their idea with.
 */
const REFERENCES: LabReference[] = [
  {
    authors: 'Stability AI (2026)',
    title: '"Stable Audio 3.0"',
    venue: '2026, model release',
    doi: 'https://stability.ai/stable-audio',
  },
  {
    authors: 'Evans et al. (2024)',
    title: '"Stable Audio Open"',
    venue: 'ICASSP 2025',
    doi: 'https://arxiv.org/abs/2407.14358',
  },
  {
    authors: 'Zhang et al. (2025)',
    title: '"Encoder-Decoder Gemma: Improving the Quality-Efficiency Trade-Off via Adaptation"',
    venue: 'arXiv:2504.06225',
    doi: 'https://arxiv.org/abs/2504.06225',
  },
  {
    authors: 'Bolukbasi et al. (2016)',
    title: '"Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings"',
    venue: 'NeurIPS 2016, 4349–4357',
    doi: 'https://arxiv.org/abs/1607.06520',
  },
]

/**
 * The tool key stays `crossmodal_lab` after the split, and that is not a
 * leftover: the sitting ids live in sessionStorage under
 * `ai4artsed:lab-sittings:crossmodal_lab` and the dismissals beside them, so a
 * key of this instrument's own would orphan every run a workshop has already
 * made. Which of the runs belong HERE is said by the run's own `tab`, the way
 * it always was.
 */
const TOOL = 'crossmodal_lab'
const TAB = 'synth'
const SOURCE_VIEW = 'latent-lab/audio-synth'

/**
 * The reasons a run did not come back, in the reader's language. A refusal of
 * the platform's checks is said as one, and goes to the safety window.
 */
function generationErrorFor(failure: unknown): string {
  return reportRefusal(failure) ? t(refusalKeyOf(failure)) : labErrorText(t, failure)
}
const { copy: copyToClipboard, paste: pasteFromClipboard } = useAppClipboard()
const { record: labRecord } = useLatentLabRecorder(TOOL)

/**
 * The runs of this instrument, in the frame's strip - takes that can be played
 * one after another instead of each one replacing the last.
 *
 * Three instruments record into one tool, so the strip shows the takes that
 * came out of THIS one. The instrument is kept alive when it is left
 * (views/latent_lab/crossmodal_lab.vue), so coming back shows the cards again
 * without asking the server a second time.
 */
const { addRun } = useInstrumentRuns(TOOL, cardFor, {
  shell: { sourceView: SOURCE_VIEW },
  shownWhen: card => card.configId === TAB,
})

function cardFor(run: InstrumentRun): DrawerItem | null {
  const params = (run.parameters || {}) as Record<string, unknown>
  const results = (run.results || {}) as Record<string, unknown>
  // A run of one of the other two instruments is not the synth's to show.
  if (params.tab !== TAB) return null
  const sound = (run.outputs || []).find(o => o.type === 'audio')
  if (!sound?.url) return null
  const head = (text: unknown) => String(text ?? '').trim().split(/\s+/).slice(0, 4).join(' ')
  return {
    id: run.run_id,
    label: `\u03b1 ${Number(params.alpha ?? 0).toFixed(2)} · ${head(params.prompt_a)}`,
    sub: `${String(params.tab ?? '')} · ${params.duration ?? ''}s`,
    meta: [
      `seed: ${results.seed ?? params.seed ?? ''}`,
      `cfg: ${params.cfg ?? ''}`,
      `steps: ${params.steps ?? ''}`,
    ],
    prompt: [params.prompt_a, params.prompt_b].filter(Boolean).join(' / '),
    configId: String(params.tab ?? ''),
    sourceView: SOURCE_VIEW,
    createdAt: Date.parse(run.timestamp || '') || Date.now(),
    modelMeta: null,
    runId: run.run_id,
    output: { url: sound.url, media_type: 'audio' },
    error: null,
  }
}

/** A take just made, laid as a card through the same reader that reads one back. */
async function keepTake(parameters: Record<string, unknown>, results: Record<string, unknown>, wavBase64: string) {
  const runId = await labRecord({
    parameters,
    results,
    outputs: [{ type: 'audio', format: 'wav', dataBase64: wavBase64 }],
  })
  if (!runId) return
  addRun(cardFor({
    run_id: runId,
    tool: TOOL,
    timestamp: new Date().toISOString(),
    parameters,
    results,
    outputs: [{ type: 'audio', format: 'wav', url: `/api/media/audio/${runId}`, meta: {} }],
  }))
}
const { isOpen: dimExplorerOpen, onToggle: onDimExplorerToggle, setOpen: setDimExplorerOpen } = useDetailsState('ll_crossmodal_dims', true)
const { isOpen: looperOpen, onToggle: onLooperToggle } = useDetailsState('ll_crossmodal_looper', true)
/**
 * A closed section gives its canvases no size, so they are not drawn while it
 * is closed, and its side may have changed width meanwhile. Opened, they are
 * drawn at the width they have now. The Dimension Explorer and the axes share
 * the preparing column and open one at a time: opening the explorer closes the
 * axes (`onSemanticAxesToggled` for the other way round).
 */
function onDimExplorerToggled(event: Event) {
  onDimExplorerToggle(event)
  if (!dimExplorerOpen.value) return
  // The axes stand above the explorer. Closing them pulls the explorer up by
  // their height, away from the pointer that opened it, so whichever box
  // scrolls (the column, or the page where the two sides stack) scrolls back
  // by as much as the explorer moved.
  const opened = event.target as HTMLElement
  const before = opened.getBoundingClientRect().top
  const axesWereOpen = semanticAxesOpen.value
  setSemanticAxesOpen(false)
  void nextTick(() => {
    const moved = opened.getBoundingClientRect().top - before
    if (axesWereOpen && moved !== 0) {
      for (const box of [prepEl.value, opened.closest('.lab-main')]) {
        if (!box) continue
        const was = box.scrollTop
        box.scrollTop += moved
        if (box.scrollTop !== was) break
      }
    }
    drawSpectralStrip()
  })
}
function onLooperToggled(event: Event) {
  onLooperToggle(event)
  if (looperOpen.value) void nextTick(onResize)
}
const { isOpen: midiOpen, onToggle: onMidiToggle } = useDetailsState('ll_crossmodal_midi')
const { isOpen: settingsOpen, onToggle: onSettingsToggle } = useDetailsState('ll_synth_settings')
/** Whether the preparing column is folded away. The handle moves this, and a
 *  failed run somebody pressed for unfolds it (the watch on `error`). */
const folded = ref(false)

const error = ref('')
// The line itself, handed to `bringFailureIntoView` as a ref rather than looked
// up in the document: the three instruments of this lab are kept alive behind
// one `<KeepAlive>`, and a document-wide query scrolled whichever of them was on
// the screen (composables/useLabRun.ts).
const errLine = ref<HTMLElement | null>(null)
// A failure the DRIFT ran into is not a press: it lands on a bar boundary while
// someone is playing, and jogging the column under their hand is worse than the
// sentence waiting where it stands. Every other write leaves this false, and any
// change of `error` puts it back — the clear at the head of a press included.
let fromDrift = false
// Wherever a failure is written — a run, a perspective, a wavetable — the
// sentence has to be readable without going looking for it. Folded, the column
// hides this line with everything else in it (components/ColumnFold.vue), so a
// failure somebody pressed for brings the column back; the drift's does not,
// for the same reason it does not jog, and waits in the folded column.
watch(error, (said) => {
  const jog = !!said && !fromDrift
  fromDrift = false
  if (!jog) return
  folded.value = false
  void bringFailureIntoView(errLine)
})
const resultSeed = ref<number | null>(null)

interface EmbeddingStats {
  mean: number
  std: number
  top_dimensions: Array<{ dim: number; value: number }>
  all_activations?: Array<{ dim: number; value: number }>
  sort_mode?: string
  emb_a_values?: Record<number, number>
  emb_b_values?: Record<number, number>
}
const embeddingStats = ref<EmbeddingStats | null>(null)

// ===== Audio Looper =====
const looper = useAudioLooper()
const waveformCanvasRef = ref<HTMLCanvasElement | null>(null)

function drawWaveform() {
  const canvas = waveformCanvasRef.value
  if (!canvas || !looper.hasAudio.value) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const dpr = window.devicePixelRatio || 1
  const w = canvas.clientWidth
  const h = canvas.clientHeight
  if (w === 0 || h === 0) return
  canvas.width = w * dpr
  canvas.height = h * dpr
  ctx.scale(dpr, dpr)
  ctx.clearRect(0, 0, w, h)

  const peaks = looper.getWaveformPeaks(w)
  if (!peaks) return

  const startX = looper.loopStartFrac.value * w
  const endX = looper.loopEndFrac.value * w

  // Dim regions outside loop selection
  ctx.fillStyle = 'rgba(0, 0, 0, 0.6)'
  ctx.fillRect(0, 0, startX, h)
  ctx.fillRect(endX, 0, w - endX, h)

  // Draw waveform bars
  const mid = h / 2
  for (let i = 0; i < peaks.length; i++) {
    const inLoop = i >= startX && i <= endX
    ctx.fillStyle = inLoop ? 'rgba(76, 175, 80, 0.6)' : 'rgba(76, 175, 80, 0.2)'
    const barH = peaks[i]! * mid
    ctx.fillRect(i, mid - barH, 1, barH * 2)
  }
}

// ===== Wavetable Oscillator =====
const wavetableOsc = useWavetableOsc()
const wavetableScan = ref(0)
const wtFrameCanvasRef = ref<HTMLCanvasElement | null>(null)

/** Re-extract wavetable frames from the user-selected waveform region. */
async function reextractFromRegion() {
  const buf = looper.getOriginalBuffer()
  if (!buf) return
  const startSample = Math.floor(looper.loopStartFrac.value * buf.length)
  const endSample = Math.ceil(looper.loopEndFrac.value * buf.length)
  await wavetableOsc.loadFrames(buf, startSample, endSample)
  wtRangeStart.value = 0
  wtRangeEnd.value = wavetableOsc.frameCount.value
  drawWtFrame()
}

/** Draw the current scan-position frame waveform on the visualizer canvas. */
function drawWtFrame() {
  const canvas = wtFrameCanvasRef.value
  if (!canvas || !wavetableOsc.hasFrames.value) return
  const c = canvas.getContext('2d')
  if (!c) return
  const dpr = window.devicePixelRatio || 1
  const w = canvas.clientWidth
  const h = canvas.clientHeight
  if (w === 0 || h === 0) return
  canvas.width = w * dpr
  canvas.height = h * dpr
  c.scale(dpr, dpr)
  c.clearRect(0, 0, w, h)

  // Determine which frame to draw based on scan position
  const total = wavetableOsc.frameCount.value
  const frameIdx = Math.min(Math.floor(wavetableScan.value * total), total - 1)
  const data = wavetableOsc.getFrameData(frameIdx)
  if (!data) return

  const mid = h / 2
  const step = data.length / w
  c.strokeStyle = 'rgba(76, 175, 80, 0.8)'
  c.lineWidth = 1
  c.beginPath()
  for (let x = 0; x < w; x++) {
    const idx = Math.floor(x * step)
    const y = mid - data[idx]! * mid * 0.9
    if (x === 0) c.moveTo(x, y)
    else c.lineTo(x, y)
  }
  c.stroke()

  // Zero line
  c.strokeStyle = 'rgba(255, 255, 255, 0.1)'
  c.beginPath()
  c.moveTo(0, mid)
  c.lineTo(w, mid)
  c.stroke()
}
type WtMode = 'extract' | 'semantic'
const wtMode = ref<WtMode>('extract')
const wtBuildAxis = ref('')
const wtBuildFrameCount = ref(16)
const wtBuilding = ref(false)
const wtBuildProgress = ref(0)
const wtBuildProgressCurrent = ref(0)
/** The stop of the semantic wavetable's sweep, at its own button (UCD-771). */
const { stopping: wtStopping, begin: wtBegin, cancel: wtCancel, settle: wtSettle } = useRunCancel()
const wtInterpolate = ref(true)
const wtRangeStart = ref(0)   // 0-based frame index
const wtRangeEnd = ref(16)    // exclusive end, updated when frames loaded
const scanTrackEl = ref<HTMLElement | null>(null)

/** Display: current frame number within the clamped range */
const scanDisplayFrame = computed(() => {
  const total = wavetableOsc.frameCount.value
  if (total === 0) return '—'
  const rangeSize = wtRangeEnd.value - wtRangeStart.value
  const frame = wtRangeStart.value + Math.round(wavetableScan.value * Math.max(rangeSize - 1, 0))
  return `${frame + 1}`
})

/** Bracket positions as percentage of the track width */
const rangeStartPct = computed(() => {
  const total = wavetableOsc.frameCount.value
  return total > 0 ? (wtRangeStart.value / total) * 100 : 0
})
const rangeEndPct = computed(() => {
  const total = wavetableOsc.frameCount.value
  return total > 0 ? (wtRangeEnd.value / total) * 100 : 100
})
/** Dynamic scan position marker — maps current scan position to absolute track % */
const scanMarkerPct = computed(() => {
  const total = wavetableOsc.frameCount.value
  if (total === 0) return 0
  const rangeSize = wtRangeEnd.value - wtRangeStart.value
  const absFrame = wtRangeStart.value + wavetableScan.value * Math.max(rangeSize - 1, 0)
  return (absFrame / total) * 100
})

const rangeBandStyle = computed(() => ({
  left: `${rangeStartPct.value}%`,
  width: `${rangeEndPct.value - rangeStartPct.value}%`,
}))

/** Drag a bracket handle to adjust range start/end */
function startBracketDrag(which: 'start' | 'end', event: PointerEvent) {
  const track = scanTrackEl.value
  if (!track) return
  const handle = event.target as HTMLElement
  handle.setPointerCapture(event.pointerId)

  const onMove = (e: PointerEvent) => {
    const rect = track.getBoundingClientRect()
    const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
    const total = wavetableOsc.frameCount.value
    const frame = Math.round(frac * total)
    if (which === 'start') {
      wtRangeStart.value = Math.max(0, Math.min(frame, wtRangeEnd.value - 1))
    } else {
      wtRangeEnd.value = Math.max(wtRangeStart.value + 1, Math.min(frame, total))
    }
  }
  const onUp = () => {
    handle.releasePointerCapture(event.pointerId)
    handle.removeEventListener('pointermove', onMove)
    handle.removeEventListener('pointerup', onUp)
  }
  handle.addEventListener('pointermove', onMove)
  handle.addEventListener('pointerup', onUp)
}

// ===== Step Sequencer =====
const sequencer = useStepSequencer()

// ===== Arpeggiator =====
// Use effective BPM: MIDI clock when active, otherwise manual BPM
const effectiveBpm = computed(() =>
  sequencer.midiClockActive.value ? sequencer.midiClockBpm.value : sequencer.bpm.value
)
const arpeggiator = useArpeggiator(effectiveBpm)

// ===== Transport State Machine =====
// Single source of truth for UI — decoupled from low-level engine playback events.
type TransportState = 'idle' | 'playing' | 'paused' | 'generating'
type EngineMode = 'looper' | 'wavetable'
type LoopMode = 'oneshot' | 'loop' | 'pingpong'

const transport = ref<TransportState>('idle')
const engineMode = ref<EngineMode>('looper')
const loopMode = ref<LoopMode>('oneshot')
const sequencerEnabled = ref(false)
const seqOctave = ref(0) // -1, 0, +1
let preGenTransport: 'idle' | 'playing' | 'paused' = 'idle'

// Beat-sync'd auto-regeneration (Octatrack-style drift)
const autoRegenEnabled = ref(false)
const pendingBase64 = ref<string | null>(null)
const regenInFlight = ref(false)

// Audio recording
const isRecording = ref(false)
let mediaRecorder: MediaRecorder | null = null
let mediaStreamDest: MediaStreamAudioDestinationNode | null = null
let recordedChunks: Blob[] = []

// Derived state for template — NEVER flickers during MIDI/retrigger
const generating = computed(() => transport.value === 'generating')
const hasLoadedAudio = computed(() =>
  engineMode.value === 'looper' ? looper.hasAudio.value : wavetableOsc.hasFrames.value
)
const hasActiveDrift = computed(() =>
  driftLfo.lfos.some(l => l.target.value !== 'none' && l.depth.value > 0)
)

/** Drift marker position (%) for a target's slider. Returns -1 if no active drift. */
function driftMarkerPct(target: DriftTarget, baseValue: number, min: number, max: number): number {
  const offset = driftLfo.getOffsetForTarget(target)
  if (offset === 0) return -1
  const modulated = Math.max(min, Math.min(max, baseValue + offset))
  return ((modulated - min) / (max - min)) * 100
}

/** Drift marker for axis sliders (uses quadratic mapping). */
function axisDriftMarkerPct(idx: number): number {
  const target = `sem_axis_${idx + 1}` as DriftTarget
  const offset = driftLfo.getOffsetForTarget(target)
  if (offset === 0) return -1
  const modulated = Math.max(-2, Math.min(2, axisSlots[idx]!.value + offset))
  return axisValueToSlider(modulated) * 100
}
// Compat aliases for code that still references old names
const wavetableOn = computed(() => engineMode.value === 'wavetable')
const sequencerOn = computed(() => sequencerEnabled.value)

// ===== ADSR Envelope + Effects =====
const modulation = useModulation()
const driftLfo = useDriftLfo()
const filter = useFilter()
const effects = useEffects()

/** Exponential delay time mapping: slider 0–1 → 1–2000ms (more resolution at short times) */
function sliderToDelayTime(v: number): number {
  return Math.round(1 * Math.pow(2000, v))
}
function delayTimeToSlider(ms: number): number {
  return Math.log(Math.max(1, ms)) / Math.log(2000)
}

/** Exponential LFO rate mapping: slider 0–1 → 0.005–20Hz (super slow to fast) */
function sliderToLfoRate(v: number): number {
  return 0.005 * Math.pow(20 / 0.005, v)
}
function lfoRateToSlider(hz: number): number {
  return Math.log(Math.max(0.005, hz) / 0.005) / Math.log(20 / 0.005)
}
let envelopeWired = false

/**
 * Lazily wire: engines → DCA gain → filter → effects → destination.
 * All native Web Audio nodes, no AudioWorklet (iPad-safe).
 */
function wireEnvelope() {
  if (envelopeWired) return
  const ac = looper.getContext()

  // Initialize modulation bank
  modulation.init(ac)

  // Effects chain: returns an input GainNode that routes to destination
  const effectsInput = effects.createChain(ac, ac.destination)

  // Filter → effects input
  const { input: filterInput, output: filterOutput } = filter.createNode(ac)
  filterOutput.connect(effectsInput)

  // DCA GainNode (from modulation bank) → filter input
  const dcaGain = modulation.getDcaGainNode()!
  dcaGain.connect(filterInput)

  // Register modulation targets
  const freqParam = filter.getFrequencyParam()
  // Register all modulation targets
  const effectTargets = effects.getModTargets()
  modulation.setTargets({
    dca: { param: dcaGain.gain, baseValue: () => 1 },
    ...(freqParam ? { dcf_cutoff: { param: freqParam, baseValue: () => normalizedToFreq(filter.cutoff.value) } } : {}),
    ...effectTargets,
  })

  // Register callback targets (non-AudioParam)
  // wt_scan: additive model — envelope sweeps scan position FROM base (slider pos).
  // Callback must NOT write back to wavetableScan (feedback loop: base reads it, collapse to 0).
  modulation.setCallbackTargets({
    wt_scan: {
      callback: (v: number) => {
        const clamped = Math.max(0, Math.min(1, v))
        wavetableOsc.setScanPosition(mappedScanPosition(clamped))
      },
      baseValue: () => wavetableScan.value,
    },
  })

  // Drift LFO callbacks — offset-based: base read every tick, no write-back.
  // alpha/sem_axes: no-op callback (only used at generation time via getOffsetForTarget).
  // wt_scan: drives scan position in real-time but does NOT write to wavetableScan ref.
  driftLfo.setCallbacks({
    alpha: {
      callback: () => {},
      baseValue: () => synth.alpha,
    },
    sem_axis_1: {
      callback: () => {},
      baseValue: () => axisSlots[0]!.value,
    },
    sem_axis_2: {
      callback: () => {},
      baseValue: () => axisSlots[1]!.value,
    },
    sem_axis_3: {
      callback: () => {},
      baseValue: () => axisSlots[2]!.value,
    },
    wt_scan: {
      callback: (v: number) => {
        // Drive scan position in real-time; slider ref stays at user's base.
        wavetableOsc.setScanPosition(mappedScanPosition(v))
      },
      baseValue: () => wavetableScan.value,
    },
  })
  driftLfo.start()

  // Engines → DCA gain
  looper.setDestination(dcaGain)
  wavetableOsc.setContext(ac)
  wavetableOsc.setDestination(dcaGain)
  envelopeWired = true
}

// ===== Web MIDI =====
const midi = useWebMidi()

// MIDI reference note for transpose (C3 = 60)
const MIDI_REF_NOTE = 60

// ===== On-screen Keyboard =====
const keyboardNotes = [
  { label: 'C',  midi: 60, black: false },
  { label: 'C#', midi: 61, black: true },
  { label: 'D',  midi: 62, black: false },
  { label: 'D#', midi: 63, black: true },
  { label: 'E',  midi: 64, black: false },
  { label: 'F',  midi: 65, black: false },
  { label: 'F#', midi: 66, black: true },
  { label: 'G',  midi: 67, black: false },
  { label: 'G#', midi: 68, black: true },
  { label: 'A',  midi: 69, black: false },
  { label: 'A#', midi: 70, black: true },
  { label: 'B',  midi: 71, black: false },
]
const activeKeyNote = ref<number | null>(null)
const holdActive = ref(false)
const heldKeyNote = ref<number | null>(null)

/** Sequencer base transpose: semitone offset from C3 when a key is held */
const seqKeyTranspose = computed(() =>
  heldKeyNote.value !== null ? heldKeyNote.value - MIDI_REF_NOTE : 0
)

function onKeyDown_key(midi: number) {
  activeKeyNote.value = midi
  if (holdActive.value) {
    heldKeyNote.value = midi
  }
  triggerEngine(midi, 0.9)
}

function onKeyUp_key() {
  if (holdActive.value) return // Hold mode: note sustains
  releaseCurrentNote()
}

function toggleHold() {
  holdActive.value = !holdActive.value
  if (!holdActive.value) {
    // Turning hold off: release the sustained note
    heldKeyNote.value = null
    releaseCurrentNote()
  }
}

function releaseCurrentNote() {
  activeKeyNote.value = null
  modulation.triggerRelease()
  // Stop the oscillator after release completes — no CPU waste
  const stopDelay = modulation.envs[0]!.releaseMs.value + 50
  setTimeout(() => {
    if (activeKeyNote.value !== null) return
    if (engineMode.value === 'looper') looper.stop()
    else wavetableOsc.stop()
  }, stopDelay)
}

// Monophonic note stack for last-note priority
const heldNotes: number[] = []

// Initialize MIDI
midi.init()

// MIDI CC mappings
// CC1 → Alpha (-2 to +2, center = 0, beyond ±1 = extrapolation)
midi.mapCC(1, (v) => { synth.alpha = v * 4 - 2 })
// CC2 → Magnitude (0.1 to 5)
midi.mapCC(2, (v) => { synth.magnitude = 0.1 + v * 4.9 })
// CC3 → Noise (0 to 1)
midi.mapCC(3, (v) => { synth.noise = v })
// CC64 → Loop toggle (sustain pedal: >0.5 = on)
midi.mapCC(64, (v) => { setLoopMode(v > 0.5 ? 'loop' : 'oneshot') })
// CC5 → Wavetable scan position
midi.mapCC(5, (v) => { wavetableScan.value = v; wavetableOsc.setScanPosition(v) })

// MIDI Clock → Step Sequencer
midi.onClock(sequencer.handleMidiClock)

// MIDI Note → Monophonic synth with ADSR envelope (NEVER triggers generation)
// In sequencer mode, MIDI notes are ignored (sequencer drives the engine)
midi.onNote((note, velocity, on) => {
  if (sequencerEnabled.value) return
  if (on) {
    wireEnvelope()
    const wasEmpty = heldNotes.length === 0
    // Remove duplicate if re-pressed, then push to top
    const idx = heldNotes.indexOf(note)
    if (idx !== -1) heldNotes.splice(idx, 1)
    heldNotes.push(note)

    if (wasEmpty) {
      // Non-legato: retrigger active engine + attack
      arpeggiator.processNote(note, velocity, (n, v) => {
        triggerEngine(n, v)
      }, () => {
        modulation.triggerRelease()
      })
    } else {
      // Legato: just transpose, envelope continues at sustain
      if (engineMode.value === 'looper') {
        looper.setTranspose(note - MIDI_REF_NOTE)
      } else {
        wavetableOsc.setFrequency(wtFreqForNote(note))
      }
    }
  } else {
    // Note-off: remove from stack
    const idx = heldNotes.indexOf(note)
    if (idx !== -1) heldNotes.splice(idx, 1)

    if (heldNotes.length === 0) {
      // Last note released: stop arpeggiator, start release phase
      arpeggiator.stop()
      if (engineMode.value === 'wavetable') {
      }
      modulation.triggerRelease()
      setTimeout(() => {
        if (heldNotes.length === 0) {
          if (engineMode.value === 'looper') looper.stop()
          else wavetableOsc.stop()
        }
      }, modulation.envs[0]!.releaseMs.value + 50)
    } else {
      // Notes remaining: switch pitch to last held note
      const lastNote = heldNotes[heldNotes.length - 1]!
      if (engineMode.value === 'looper') {
        looper.setTranspose(lastNote - MIDI_REF_NOTE)
      } else {
        wavetableOsc.setFrequency(wtFreqForNote(lastNote))
      }
    }
  }
})

// Synth params — canonical start default (28_latent_audio_synth.yaml:72, 92):
// sustained C3 saw wave for wavetable pitch detection (130.8 Hz) & MIDI C3.
const DEFAULT_SYNTH_PROMPT_A = 'a steady clean saw wave, c3'
const DEFAULT_SYNTH_PROMPT_B = 'glass breaking'
const synth = reactive({
  promptA: DEFAULT_SYNTH_PROMPT_A,
  promptB: DEFAULT_SYNTH_PROMPT_B,
  alpha: -0.17,
  magnitude: 1.0,
  noise: 0.0,
  // SA3 produces malformed audio below ~11 s; 12 s is the canonical length
  // the semantic-axes measurements were taken at.
  // Opening at 3 s meant the synth opened inside the broken regime, and several
  // axes read as weak there when they were only being measured through it.
  duration: 12.0,
  steps: 8,
  cfg: 1.0,
  seed: STANDARD_SEED,
  loop: true,
})

// ===== Semantic Axes =====
const { isOpen: semanticAxesOpen, onToggle: onSemanticAxesToggle, setOpen: setSemanticAxesOpen } = useDetailsState('ll_crossmodal_semantic_axes')
/** Opening the axes closes the Dimension Explorer (see `onDimExplorerToggled`). */
function onSemanticAxesToggled(event: Event) {
  onSemanticAxesToggle(event)
  if (semanticAxesOpen.value) setDimExplorerOpen(false)
}
// Both stored open, from before they shared the column: the explorer stays.
// Stored through `setOpen`, because the axes render only once their list has
// arrived and fire no `toggle` before that.
if (semanticAxesOpen.value && dimExplorerOpen.value) setSemanticAxesOpen(false)

interface AxisDef {
  name: string
  pole_a: string
  pole_b: string
  level: string
  d: number | null
  type?: 'semantic' | 'pca'
}
const availableAxes = ref<AxisDef[]>([])
const semanticAxisList = computed(() => availableAxes.value.filter(a => a.type !== 'pca'))
const pcaAxisList = computed(() => availableAxes.value.filter(a => a.type === 'pca'))

interface AxisSlot {
  axis: string
  value: number
}
const axisSlots = reactive<AxisSlot[]>([
  { axis: 'acoustic_electronic', value: 0 },
  { axis: 'music_noise', value: 0 },
  { axis: 'vocal_instrumental', value: 0 },
])

const axisColors = ['#e91e63', '#2196f3', '#4caf50']

// Non-linear duration mapping: quadratic scale (finer control at short durations)
const DURATION_MIN = 0.1
const DURATION_MAX = 30
function sliderToDuration(t: number): number {
  return DURATION_MIN + t * t * (DURATION_MAX - DURATION_MIN)
}
function durationToSlider(d: number): number {
  return Math.sqrt(Math.max(0, (d - DURATION_MIN) / (DURATION_MAX - DURATION_MIN)))
}

// Non-linear axis mapping: cubic scale, symmetric around center.
// Slider 0–1 (center=0.5) → value -2 to +2, finer control near 0.
const AXIS_MAX = 2
function sliderToAxisValue(t: number): number {
  const centered = (t - 0.5) * 2 // -1 to +1
  return Math.sign(centered) * Math.pow(Math.abs(centered), 2) * AXIS_MAX
}
function axisValueToSlider(v: number): number {
  const norm = Math.sign(v) * Math.sqrt(Math.abs(v) / AXIS_MAX) // -1 to +1
  return norm / 2 + 0.5
}

interface AxisContribution {
  dim: number
  top_axis: string
  contribution: number
  all: Record<string, number>
}
const axisContributions = ref<AxisContribution[]>([])

function getAxisMeta(axisName: string): AxisDef | undefined {
  return availableAxes.value.find(a => a.name === axisName)
}

function onAxisSelectChange(idx: number, value: string) {
  axisSlots[idx]!.axis = value
  axisSlots[idx]!.value = 0
}

function resetAxesToCenter() {
  for (const slot of axisSlots) {
    slot.value = 0
  }
}

async function fetchSemanticAxes() {
  try {
    const resp = await fetch(`${apiBase()}/api/cross_aesthetic/semantic_axes`)
    if (!resp.ok) return
    const data = await resp.json()
    if (data.success && data.axes) {
      availableAxes.value = data.axes
    }
  } catch {
    // Silent fail — axes just won't be available
  }
}

// ===== Dimension Explorer =====
type SpectralMode = 'relative' | 'absolute'
const spectralMode = ref<SpectralMode>('relative')
const dimensionOffsets = reactive<Record<number, number>>({})
// In relative mode, dimensionOffsets stores mix factors per dimension: -1 = pure B, 0 = current blend, +1 = pure A
// In absolute mode, dimensionOffsets stores direct activation offsets (existing behavior)
const spectralCanvasRef = ref<HTMLCanvasElement | null>(null)
const presetFileInput = ref<HTMLInputElement | null>(null)
const hoveredDim = ref<{ dim: number; activation: number; offset: number } | null>(null)
let isDragging = false
let lockedDim: number | null = null // pointer-captured dimension (prevents cross-dim painting)
let rafPending = false // coalesce draw calls via requestAnimationFrame

// Undo/Redo history (snapshot per paint stroke)
const MAX_HISTORY = 50
const undoStack: Record<number, number>[] = []
const redoStack: Record<number, number>[] = []
const canUndo = ref(false)
const canRedo = ref(false)

function snapshotOffsets(): Record<number, number> {
  return { ...dimensionOffsets }
}

function restoreOffsets(snapshot: Record<number, number>) {
  Object.keys(dimensionOffsets).forEach(k => delete dimensionOffsets[Number(k)])
  Object.assign(dimensionOffsets, snapshot)
  drawSpectralStrip()
}

function pushUndo() {
  undoStack.push(snapshotOffsets())
  if (undoStack.length > MAX_HISTORY) undoStack.shift()
  redoStack.length = 0
  canUndo.value = undoStack.length > 0
  canRedo.value = false
}

function undo() {
  if (!undoStack.length) return
  redoStack.push(snapshotOffsets())
  restoreOffsets(undoStack.pop()!)
  canUndo.value = undoStack.length > 0
  canRedo.value = redoStack.length > 0
}

function redo() {
  if (!redoStack.length) return
  undoStack.push(snapshotOffsets())
  restoreOffsets(redoStack.pop()!)
  canUndo.value = undoStack.length > 0
  canRedo.value = redoStack.length > 0
}

const activeOffsetCount = computed(() =>
  Object.values(dimensionOffsets).filter(v => v !== 0).length
)

/** Relative mode requires both A and B reference embeddings */
const hasABReference = computed(() =>
  !!(embeddingStats.value?.emb_a_values && embeddingStats.value?.emb_b_values)
)

const maxActivation = computed(() => {
  const acts = embeddingStats.value?.all_activations
  if (!acts?.length) return 1
  return Math.max(...acts.map(a => Math.abs(a.value)), 0.001)
})

function drawSpectralStrip() {
  const canvas = spectralCanvasRef.value
  const acts = embeddingStats.value?.all_activations
  if (!canvas || !acts?.length) return

  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const dpr = window.devicePixelRatio || 1
  const rect = canvas.getBoundingClientRect()
  // Closed, the section gives the strip no size, and a bitmap of 0 x 0 would
  // stay empty when it opens.
  if (rect.width === 0 || rect.height === 0) return
  canvas.width = rect.width * dpr
  canvas.height = rect.height * dpr
  ctx.scale(dpr, dpr)

  const w = rect.width
  const h = rect.height
  const centerY = h / 2
  const barW = w / acts.length
  const maxAct = maxActivation.value
  const halfH = centerY - 2

  // Clear
  ctx.clearRect(0, 0, w, h)

  // Zero-line
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.15)'
  ctx.lineWidth = 1
  ctx.beginPath()
  ctx.moveTo(0, centerY)
  ctx.lineTo(w, centerY)
  ctx.stroke()

  // Build axis color lookup for semantic mode
  const axisColorMap: Record<string, string> = {}
  if (axisContributions.value.length > 0) {
    for (let si = 0; si < axisSlots.length; si++) {
      const slot = axisSlots[si]!
      if (slot.axis) {
        axisColorMap[slot.axis] = axisColors[si]!
      }
    }
  }

  const isRelative = spectralMode.value === 'relative' && hasABReference.value
  const embAVals = embeddingStats.value?.emb_a_values
  const embBVals = embeddingStats.value?.emb_b_values

  // In ABSOLUTE mode with A/B reference: draw idealized A/B corridor lines
  if (spectralMode.value === 'absolute' && embAVals && embBVals) {
    // Collect A and B y-positions for the corridor envelope
    const aPoints: Array<{ x: number; y: number }> = []
    const bPoints: Array<{ x: number; y: number }> = []
    for (let i = 0; i < acts.length; i++) {
      const dim = acts[i]!.dim
      const aVal = embAVals[dim] ?? 0
      const bVal = embBVals[dim] ?? 0
      const x = i * barW + barW / 2
      aPoints.push({ x, y: centerY - (aVal / maxAct) * halfH })
      bPoints.push({ x, y: centerY - (bVal / maxAct) * halfH })
    }

    // Draw A corridor line (warm orange, dashed)
    ctx.strokeStyle = 'rgba(255, 179, 0, 0.5)'
    ctx.lineWidth = 1
    ctx.setLineDash([3, 3])
    ctx.beginPath()
    for (let i = 0; i < aPoints.length; i++) {
      const p = aPoints[i]!
      if (i === 0) ctx.moveTo(p.x, p.y)
      else ctx.lineTo(p.x, p.y)
    }
    ctx.stroke()

    // Draw B corridor line (cool blue, dashed)
    ctx.strokeStyle = 'rgba(66, 165, 245, 0.5)'
    ctx.beginPath()
    for (let i = 0; i < bPoints.length; i++) {
      const p = bPoints[i]!
      if (i === 0) ctx.moveTo(p.x, p.y)
      else ctx.lineTo(p.x, p.y)
    }
    ctx.stroke()
    ctx.setLineDash([])
  }

  // Draw bars
  for (let i = 0; i < acts.length; i++) {
    const entry = acts[i]!
    const dim = entry.dim
    const x = i * barW

    if (isRelative) {
      // RELATIVE MODE: bar shows current mix position between A and B
      // Full canvas height represents A (top) to B (bottom)
      // Center = current blend (alpha), offset pulls toward A (+1) or B (-1)
      const aVal = embAVals![dim] ?? 0
      const bVal = embBVals![dim] ?? 0
      const mixFactor = dimensionOffsets[dim] ?? 0 // -1..+1, 0 = no change

      // Draw A/B reference markers (thin horizontal ticks)
      const aY = centerY - (aVal / maxAct) * halfH
      const bY = centerY - (bVal / maxAct) * halfH
      ctx.fillStyle = 'rgba(255, 179, 0, 0.3)'
      ctx.fillRect(x, aY - 0.5, Math.max(barW - 0.5, 0.5), 1)
      ctx.fillStyle = 'rgba(66, 165, 245, 0.3)'
      ctx.fillRect(x, bY - 0.5, Math.max(barW - 0.5, 0.5), 1)

      // Current activation bar (muted)
      const val = entry.value
      const barH = (Math.abs(val) / maxAct) * halfH
      ctx.fillStyle = 'rgba(76, 175, 80, 0.2)'
      if (val >= 0) {
        ctx.fillRect(x, centerY - barH, Math.max(barW - 0.5, 0.5), barH)
      } else {
        ctx.fillRect(x, centerY, Math.max(barW - 0.5, 0.5), barH)
      }

      // Mix overlay: interpolate between current activation and target (A or B)
      if (mixFactor !== 0) {
        // mixFactor > 0 = toward A, < 0 = toward B
        const targetVal = mixFactor > 0
          ? val + Math.abs(mixFactor) * (aVal - val)
          : val + Math.abs(mixFactor) * (bVal - val)
        const targetY = centerY - (targetVal / maxAct) * halfH
        const currentY = centerY - (val / maxAct) * halfH

        // Draw line from current to target
        const segTop = Math.min(currentY, targetY)
        const segH = Math.abs(targetY - currentY)
        ctx.fillStyle = mixFactor > 0
          ? 'rgba(255, 179, 0, 0.7)' // toward A: warm
          : 'rgba(66, 165, 245, 0.7)' // toward B: cool
        ctx.fillRect(x, segTop, Math.max(barW - 0.5, 0.5), Math.max(segH, 1))
      }
    } else {
      // ABSOLUTE MODE: existing behavior
      const val = entry.value
      const barH = (Math.abs(val) / maxAct) * halfH

      // Determine bar color
      let barColor = 'rgba(76, 175, 80, 0.35)'
      if (axisContributions.value.length > 0) {
        const contrib = axisContributions.value.find(c => c.dim === dim)
        if (contrib && contrib.top_axis && axisColorMap[contrib.top_axis]) {
          barColor = hexToRgba(axisColorMap[contrib.top_axis]!, 0.45)
        }
      }

      ctx.fillStyle = barColor
      if (val >= 0) {
        ctx.fillRect(x, centerY - barH, Math.max(barW - 0.5, 0.5), barH)
      } else {
        ctx.fillRect(x, centerY, Math.max(barW - 0.5, 0.5), barH)
      }

      // Offset overlay (bright green)
      const offset = dimensionOffsets[dim]
      if (offset !== undefined && offset !== 0) {
        const offsetH = (Math.abs(offset) / maxAct) * halfH
        ctx.fillStyle = 'rgba(102, 187, 106, 0.8)'
        if (offset > 0) {
          const startY = val >= 0 ? centerY - barH : centerY
          ctx.fillRect(x, startY - offsetH, Math.max(barW - 0.5, 0.5), offsetH)
        } else {
          const startY = val >= 0 ? centerY : centerY + barH
          ctx.fillRect(x, startY, Math.max(barW - 0.5, 0.5), offsetH)
        }
      }
    }
  }
}

function dimAtX(canvas: HTMLCanvasElement, clientX: number): number | null {
  const acts = embeddingStats.value?.all_activations
  if (!acts?.length) return null
  const rect = canvas.getBoundingClientRect()
  const x = clientX - rect.left
  const idx = Math.floor(x / (rect.width / acts.length))
  if (idx < 0 || idx >= acts.length) return null
  return acts[idx]!.dim
}

function offsetAtY(canvas: HTMLCanvasElement, clientY: number): number {
  const rect = canvas.getBoundingClientRect()
  const centerY = rect.height / 2
  const y = clientY - rect.top

  if (spectralMode.value === 'relative' && hasABReference.value) {
    // Relative mode: map y to mix factor [-1, +1]
    // Top = +1 (toward A), Center = 0 (no change), Bottom = -1 (toward B)
    const normalized = (centerY - y) / centerY
    return Math.max(-1, Math.min(1, normalized))
  }

  // Absolute mode: map y to offset on activation scale
  const normalized = (centerY - y) / centerY
  const range = maxActivation.value
  return Math.max(-range, Math.min(range, normalized * range))
}

/** Coalesce canvas redraws to once per animation frame (prevents main-thread blocking → audio clicks) */
function scheduleRedraw() {
  if (rafPending) return
  rafPending = true
  requestAnimationFrame(() => {
    rafPending = false
    drawSpectralStrip()
  })
}

function onSpectralMouseDown(e: MouseEvent) {
  if (e.button === 2) return // right-click handled by contextmenu
  const canvas = spectralCanvasRef.value
  if (!canvas) return
  pushUndo()
  isDragging = true
  const dim = dimAtX(canvas, e.clientX)
  if (dim !== null) {
    lockedDim = dim // lock to this dimension — no cross-painting
    const off = offsetAtY(canvas, e.clientY)
    dimensionOffsets[dim] = off
    scheduleRedraw()
  }
}

function onSpectralMouseMove(e: MouseEvent) {
  const canvas = spectralCanvasRef.value
  if (!canvas) return

  const acts = embeddingStats.value?.all_activations
  if (!acts?.length) return

  const rect = canvas.getBoundingClientRect()
  const x = e.clientX - rect.left
  const idx = Math.floor(x / (rect.width / acts.length))

  // Update hover info
  if (idx >= 0 && idx < acts.length) {
    const entry = acts[idx]!
    hoveredDim.value = {
      dim: entry.dim,
      activation: entry.value,
      offset: dimensionOffsets[entry.dim] ?? 0,
    }
  } else {
    hoveredDim.value = null
  }

  // Adjust locked dimension only (no cross-painting)
  if (isDragging && lockedDim !== null) {
    const off = offsetAtY(canvas, e.clientY)
    dimensionOffsets[lockedDim] = off
    scheduleRedraw()
  }
}

function onSpectralMouseUp() {
  isDragging = false
  lockedDim = null
  hoveredDim.value = null
}

function onSpectralContextMenu(e: MouseEvent) {
  e.preventDefault()
  const canvas = spectralCanvasRef.value
  if (!canvas) return
  const dim = dimAtX(canvas, e.clientX)
  if (dim !== null && dim in dimensionOffsets) {
    pushUndo()
    delete dimensionOffsets[dim]
    drawSpectralStrip()
  }
}

function onSpectralTouchStart(e: TouchEvent) {
  const touch = e.touches[0]
  if (!touch || e.touches.length !== 1) return
  pushUndo()
  isDragging = true
  const canvas = spectralCanvasRef.value
  if (!canvas) return
  const dim = dimAtX(canvas, touch.clientX)
  if (dim !== null) {
    lockedDim = dim
    dimensionOffsets[dim] = offsetAtY(canvas, touch.clientY)
    scheduleRedraw()
  }
}

function onSpectralTouchMove(e: TouchEvent) {
  const touch = e.touches[0]
  if (!touch || !isDragging || e.touches.length !== 1) return
  e.preventDefault()
  const canvas = spectralCanvasRef.value
  if (!canvas) return
  if (lockedDim !== null) {
    dimensionOffsets[lockedDim] = offsetAtY(canvas, touch.clientY)
    scheduleRedraw()
  }
}

function onSpectralTouchEnd() {
  isDragging = false
  lockedDim = null
}

function onSpectralModeChange(mode: SpectralMode) {
  if (mode === spectralMode.value) return
  // Clear offsets when switching modes — values have different semantics
  pushUndo()
  Object.keys(dimensionOffsets).forEach(k => delete dimensionOffsets[Number(k)])
  spectralMode.value = mode
  drawSpectralStrip()
}

function resetAllOffsets() {
  pushUndo()
  Object.keys(dimensionOffsets).forEach(k => delete dimensionOffsets[Number(k)])
  drawSpectralStrip()
  runSynth()
}

// Redraw canvas when stats change
watch(embeddingStats, () => {
  nextTick(drawSpectralStrip)
})

watch(spectralMode, () => {
  nextTick(drawSpectralStrip)
})

/** Deterministic fingerprint of all generation-affecting synth params */
// ===== Clipboard handlers =====

// Synth Prompt A
function copySynthPromptA() { copyToClipboard(synth.promptA) }
function pasteSynthPromptA() { synth.promptA = pasteFromClipboard() }
function clearSynthPromptA() { synth.promptA = '' }

// Synth Prompt B
function copySynthPromptB() { copyToClipboard(synth.promptB) }
function pasteSynthPromptB() { synth.promptB = pasteFromClipboard() }
function clearSynthPromptB() { synth.promptB = '' }

/**
 * What this instrument can be asked, ready to pick. The synthesis takes a PAIR
 * - it interpolates between two prompts, so offering them separately would
 * leave it to the reader to guess which two belong together. One entry so far:
 * the one this page has always shown behind its own fields.
 */

/**
 * A picture dropped onto the prompt field is read as a description, and the
 * reading then stands in the field (`composables/usePictureTemplate.ts`). This
 * way in belongs on every FREE prompt field of the lab, and the hint over the
 * field names it. The picture field ABOVE this one is a different
 * thing and keeps its own meaning: there a picture stays a picture.
 */
const {
  reading: readingPicture,
  readingFailedKey,
  handlePicture,
  dropPicture,
} = usePictureTemplate(toRef(synth, 'promptA'))

const SYNTH_EN_PAIRS = [
  {
    id: 'traffic_piano',
    a: 'street traffic',
    b: 'piano melody',
    glossKey: 'latentLab.crossmodal.synth.promptExamples.trafficPianoLabel',
  },
  {
    id: 'wood_metal',
    a: 'steady drumming on a wooden drum',
    b: 'steady drumming on a metal drum',
    glossKey: 'latentLab.crossmodal.synth.promptExamples.woodMetalLabel',
  },
  {
    id: 'rain_justice',
    a: 'steady rain on glass',
    b: 'justice',
    glossKey: 'latentLab.crossmodal.synth.promptExamples.rainJusticeLabel',
  },
] as const

const synthExamples = computed(() =>
  SYNTH_EN_PAIRS.map((p) => {
    const enLabel = `${p.a} / ${p.b}`
    return {
      id: p.id,
      label: formatEnGloss(enLabel, t(p.glossKey), locale.value),
      fill: [p.a, p.b],
    }
  }),
)

// Keep locale changes cleanly synced: if the fields were left blank when
// switching languages, restore the canonical English start default; reactive dropdown
// glosses update automatically via `synthExamples`.
watch(locale, () => {
  if (!synth.promptA.trim() && !synth.promptB.trim()) {
    synth.promptA = DEFAULT_SYNTH_PROMPT_A
    synth.promptB = DEFAULT_SYNTH_PROMPT_B
  }
})
function applySynthExample(item: { fill: string[] }) {
  synth.promptA = item.fill[0] ?? ''
  synth.promptB = item.fill[1] ?? ''
}

/** Prompt A is what the sound is made of; without it there is nothing to send. */
const canRun = computed(() => !!synth.promptA && !generating.value)
/** The stop at the trigger (UCD-771, composables/useRunCancel.ts). */
const { stopping, begin, cancel, settle, signal: currentRun } = useRunCancel()

/**
 * Everything a press of the trigger goes out with except its seed, as one key:
 * what the seed automatic compares the next press with. Only what goes out
 * counts: prompt B when it holds more than blanks, an offset that is not zero
 * (as set on the control), the spectral mode while one is set, an axis moved
 * off its centre. With a seed set by hand every press takes the number in the
 * field and this key decides nothing. The regeneration in time with the beat
 * (`runSynthBackground`) takes the number in the field and is not compared: it
 * makes the same sound again under drift.
 */
function inputsKey(): string {
  const offsets = Object.entries(dimensionOffsets).filter(([, v]) => v !== 0)
  const axes = axisSlots
    .filter(slot => slot.axis && Math.abs(slot.value) > 0.001)
    .map(slot => [slot.axis, slot.value])
  return JSON.stringify([synth.promptA, synth.promptB.trim() ? synth.promptB : '', synth.alpha,
    synth.magnitude, synth.noise, synth.duration, synth.steps, synth.cfg,
    offsets, offsets.length ? spectralMode.value : '', axes])
}
const seedIsManual = ref(false)
// null: this instrument keeps none of its fields, so the yardstick starts afresh with them.
const seedAutomatic = useSeedAutomatic(toRef(synth, 'seed'), seedIsManual, null)

// ============================================================================
// PERSPECTIVE (the ring in the corner of the two written fields)
// ============================================================================
/**
 * A ready list over a written field and the perspective IN it are the
 * platform's mandatory combination for an instrument surface
 * (docs/ELEMENT_STRUCTURE_REGISTRY.md, Rule #13;
 * devserver/tests/test_element_structure_policy.py, R3). ONE overlay serves
 * both prompts; which one opened it decides where the answer is written back.
 *
 * Struck as unreachable on 2026-10-10 and put back the same day WITH its ring
 * in the template (finding S-041 of the code review of 2026-10-10): the script had carried the perspective since
 * 2026-09-05 while the template never offered it.
 */
type PromptField = 'a' | 'b'

const deviceId = useDeviceId()
const showPresetOverlay = ref(false)
// The perspective's failure stands under the field (`.lab-prep-err`), as on
// mean_images; the run's own error keeps the foot of the output.
const perspectiveError = ref('')
const enriching = ref<PromptField | ''>('')
let presetTarget: PromptField = 'a'

function openPreset(which: PromptField): void {
  presetTarget = which
  showPresetOverlay.value = true
}

/**
 * Every way this can end says so: the written line, a refusal in the reader's
 * language, a failure with its status, an empty answer, or no connection
 * (composables/useLabRun.ts). An empty field is left alone, as on every ring.
 */
async function handlePresetSelected(
  payload: { configId: string; context: string; configName: string },
): Promise<void> {
  showPresetOverlay.value = false
  const which = presetTarget
  const before = which === 'a' ? synth.promptA : synth.promptB
  if (!before.trim()) return
  perspectiveError.value = ''
  enriching.value = which
  try {
    const outcome = await interceptPrompt(payload.configId, before, deviceId)
    if ('written' in outcome) {
      // Only while nothing is being made: a perspective can take minutes, and a
      // run that started meanwhile was sent the wording that stood then.
      if (!generating.value) {
        if (which === 'a') synth.promptA = outcome.written
        else synth.promptB = outcome.written
      }
    } else {
      perspectiveError.value = perspectiveFailureText(t, outcome)
    }
  } catch (e) {
    perspectiveError.value = labErrorText(t, e)
  } finally {
    enriching.value = ''
  }
}

function hexToRgba(hex: string, alpha: number): string {
  const r = parseInt(hex.slice(1, 3), 16)
  const g = parseInt(hex.slice(3, 5), 16)
  const b = parseInt(hex.slice(5, 7), 16)
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}


function onLoopStartInput(event: Event) {
  const val = parseFloat((event.target as HTMLInputElement).value)
  looper.setLoopStart(val)
  drawWaveform()
}

function onLoopEndInput(event: Event) {
  const val = parseFloat((event.target as HTMLInputElement).value)
  looper.setLoopEnd(val)
  drawWaveform()
}

function onCrossfadeInput(event: Event) {
  const val = parseInt((event.target as HTMLInputElement).value)
  looper.setCrossfade(val)
}

function onNormalizeChange(event: Event) {
  looper.setNormalize((event.target as HTMLInputElement).checked)
}

function onOptimizeChange(event: Event) {
  looper.setLoopOptimize((event.target as HTMLInputElement).checked)
}
// ===== Transport State Machine Actions =====

/** Start audio output with the active engine. */
function transportPlay() {
  if (!hasLoadedAudio.value) return
  if (engineMode.value === 'looper') {
    looper.setLoop(loopMode.value !== 'oneshot')
    looper.setLoopPingPong(loopMode.value === 'pingpong')
    looper.replay()
  } else {
    // Stop looper — both engines share the DCA, looper would leak through
    looper.stop()
    if (wavetableOsc.hasFrames.value) {
      wireEnvelope()
    }
  }
  if (sequencerEnabled.value && !sequencer.isPlaying.value) {
    wireEnvelope()
    wireSequencerCallbacks()
    const ac = looper.getContext()
    sequencer.start(ac)
  }
  transport.value = 'playing'
}

/** Pause audio output (keeps audio loaded). */
function transportStop() {
  sequencer.stop()
  arpeggiator.stop()
  modulation.triggerRelease()
  // Stop BOTH engines — they share the DCA
  looper.stop()
  wavetableOsc.stop()
  // DCA to 0 immediately — no lingering sustain
  const dcaGain = modulation.getDcaGainNode()
  if (dcaGain) {
    const ac = looper.getContext()
    dcaGain.gain.cancelScheduledValues(ac.currentTime)
    dcaGain.gain.setValueAtTime(0, ac.currentTime)
  }
  // Discard pending auto-regen buffer (stale after stop)
  pendingBase64.value = null
  transport.value = 'paused'
}

/** Switch engine mode with mutual exclusion. */
function setEngineMode(mode: EngineMode) {
  if (mode === engineMode.value) return
  const wasPlaying = transport.value === 'playing'

  // Stop audio engines (but NOT sequencer/arpeggiator — user started those intentionally)
  looper.stop()
  wavetableOsc.stop()

  engineMode.value = mode

  if (mode === 'wavetable') {
    const ac = looper.getContext()
    wavetableOsc.setContext(ac)
    if (!envelopeWired) wireEnvelope()
    // DCA to 0 — in WT mode, sound only comes through via envelope gate
    const dcaGain = modulation.getDcaGainNode()
    if (dcaGain) {
      dcaGain.gain.cancelScheduledValues(ac.currentTime)
      dcaGain.gain.setValueAtTime(0, ac.currentTime)
    }
  }

  // Keep transport state if sequencer/arp is driving playback
  if (wasPlaying && (sequencerEnabled.value || arpeggiator.enabled.value)) {
    transport.value = 'playing'
  } else {
    transport.value = hasLoadedAudio.value ? 'paused' : 'idle'
  }
}

/** Set loop mode (oneshot/loop/pingpong). */
function setLoopMode(mode: LoopMode) {
  loopMode.value = mode
  looper.setLoop(mode !== 'oneshot')
  looper.setLoopPingPong(mode === 'pingpong')
}

/** Toggle sequencer section visibility. */
function setSequencerEnabled(on: boolean) {
  sequencerEnabled.value = on
  if (!on && sequencer.isPlaying.value) {
    sequencer.stop()
    arpeggiator.stop()
  }
  // Don't auto-start — user clicks Play explicitly
}

/** Trigger the active synthesis engine for a given note + velocity (MIDI/sequencer). */
/**
 * Wavetable frequency from MIDI note: transpose relative to detected pitch.
 * MIDI_REF_NOTE (C3=60) plays at the sample's detected pitch; other notes
 * transpose from there — just like the looper transposes by semitones.
 */
function wtFreqForNote(note: number): number {
  const basePitch = wavetableOsc.detectedPitch.value || 440
  const semitones = note - MIDI_REF_NOTE
  return basePitch * Math.pow(2, semitones / 12)
}

function triggerEngine(note: number, velocity: number) {
  wireEnvelope()
  filter.setNote(note)
  const semitones = note - MIDI_REF_NOTE
  if (engineMode.value === 'looper') {
    looper.setTranspose(semitones)
    if (looper.hasAudio.value) looper.retrigger()
  } else {
    // Kill the looper — it shares the DCA and will bleed through
    looper.stop()
    wavetableOsc.setFrequency(wtFreqForNote(note))
    if (!wavetableOsc.isPlaying.value && wavetableOsc.hasFrames.value) {
      wavetableOsc.start()
    }
  }
  modulation.triggerAttack(velocity)
}

/** Glide: ramp pitch to target note without retriggering envelope/ADSR. */
function glideEngine(note: number, timeMs: number) {
  const semitones = note - MIDI_REF_NOTE
  if (engineMode.value === 'looper') {
    looper.glideToSemitones(semitones, timeMs)
  } else {
    wavetableOsc.glideToFrequency(wtFreqForNote(note), timeMs)
  }
}

/**
 * Build a semantic wavetable by generating N ultra-short samples along a
 * semantic axis. Each sample produces one single-cycle frame. The axis
 * position becomes the wavetable scan position.
 */
async function buildSemanticWavetable() {
  if (!wtBuildAxis.value || wtBuilding.value) return

  const axisName = wtBuildAxis.value
  const n = wtBuildFrameCount.value
  // A new attempt clears the last sentence, as a press of the trigger does, so
  // the same failure twice is said twice: the watch on `error` runs on a change.
  error.value = ''
  wtBuilding.value = true
  wtBuildProgress.value = 0
  wtBuildProgressCurrent.value = 0
  const signal = wtBegin()

  const rawFrames: Float32Array[] = []
  const axisMeta = getAxisMeta(axisName)

  try {
    for (let i = 0; i < n; i++) {
      // Sweep axis from -1 to +1
      const t = n === 1 ? 0 : (i / (n - 1)) * 2 - 1

      const body: Record<string, unknown> = {
        prompt_a: 'sound',
        alpha: 0.5,
        magnitude: 1.0,
        noise_sigma: 0.0,
        duration_seconds: 0.1,
        steps: 8,
        cfg_scale: synth.cfg,
        seed: 42 + i, // Deterministic but varied per frame
        axes: { [axisName]: t },
      }

      const result = await apiPost('/api/cross_aesthetic/synth', body, { signal })

      if (result.success && result.audio_base64) {
        // Decode WAV → AudioBuffer → extract one cycle
        const wavBytes = Uint8Array.from(atob(result.audio_base64), c => c.charCodeAt(0))
        const ac = looper.getContext()
        const audioBuffer = await ac.decodeAudioData(wavBytes.buffer.slice(0))
        const mono = audioBuffer.getChannelData(0)

        // Take a single cycle from the middle of the sample (avoids edge artifacts)
        const mid = Math.floor(mono.length / 2)
        const cycleLen = Math.min(2048, Math.floor(mono.length / 2))
        const start = Math.max(0, mid - Math.floor(cycleLen / 2))
        const frame = mono.slice(start, start + cycleLen)
        rawFrames.push(frame)
      }

      wtBuildProgressCurrent.value = i + 1
      wtBuildProgress.value = Math.round(((i + 1) / n) * 100)
    }

    if (rawFrames.length > 0) {
      wavetableOsc.loadRawFrames(rawFrames)
      wtRangeStart.value = 0
      wtRangeEnd.value = wavetableOsc.frameCount.value
      nextTick(drawWtFrame)

      // Auto-switch to wavetable engine and start playing
      if (engineMode.value !== 'wavetable') setEngineMode('wavetable')
      if (transport.value !== 'playing') transportPlay()
    }
  } catch (e) {
    // Stopped (UCD-771): the frame that was out was ended at ComfyUI, and the
    // frames made before it are not loaded, because a table of part of the
    // sweep would not span the axis. No error line for a stop.
    if (!(signal.aborted || isAbortError(e))) error.value = generationErrorFor(e)
  } finally {
    wtSettle(signal)
    wtBuilding.value = false
  }
}

// toggleSequencerSection replaced by setSequencerEnabled above

/** Map user scan (0–1) to actual scanPosition within clamped range. */
function mappedScanPosition(userScan: number): number {
  const total = wavetableOsc.frameCount.value
  if (total <= 1) return 0
  const startFrac = wtRangeStart.value / total
  const endFrac = (wtRangeEnd.value - 1) / total
  return startFrac + userScan * (endFrac - startFrac)
}

function onScanInput(event: Event) {
  const val = parseFloat((event.target as HTMLInputElement).value)
  wavetableScan.value = val
  wavetableOsc.setScanPosition(mappedScanPosition(val))
  drawWtFrame()
}

let lastDrawnFrameIdx = -1
watch(wavetableScan, (v) => {
  wavetableOsc.setScanPosition(mappedScanPosition(v))
  // Only redraw canvas when the discrete frame index changes (not every 0.001 tick)
  const total = wavetableOsc.frameCount.value
  if (total > 0) {
    const frameIdx = Math.min(Math.floor(v * total), total - 1)
    if (frameIdx !== lastDrawnFrameIdx) {
      lastDrawnFrameIdx = frameIdx
      drawWtFrame()
    }
  }
})

function onWtInterpolateChange(event: Event) {
  wtInterpolate.value = (event.target as HTMLInputElement).checked
  wavetableOsc.setInterpolate(wtInterpolate.value)
}

// ===== Sequencer transport =====
function wireSequencerCallbacks() {
  sequencer.setCallbacks(
    // noteOn: retrigger active engine at new pitch, through arpeggiator
    (note, velocity, glide) => {
      const octNote = note + seqOctave.value * 12 + seqKeyTranspose.value
      const engineRunning = engineMode.value === 'looper'
        ? looper.isPlaying.value
        : wavetableOsc.isPlaying.value
      if (glide && engineRunning) {
        // Glide: ramp pitch without retriggering envelope (only if engine already playing)
        glideEngine(octNote, sequencer.glideTime.value)
        filter.setNote(octNote)
      } else {
        arpeggiator.processNote(octNote, velocity, (n, v) => {
          triggerEngine(n, v)
        }, () => {
          modulation.triggerRelease()
        })
      }
    },
    // noteOff: stop arpeggiator, fire ADSR release
    () => {
      arpeggiator.stop()
      modulation.triggerRelease()
    },
  )
  sequencer.setBarStartCallback(onBarStart)
}

// ===== Audio Recording =====
function startRecording() {
  if (isRecording.value) return
  wireEnvelope()
  const ac = looper.getContext()
  const outputNode = effects.getOutputNode()
  if (!outputNode) return

  mediaStreamDest = ac.createMediaStreamDestination()
  outputNode.connect(mediaStreamDest)
  recordedChunks = []

  const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
    ? 'audio/webm;codecs=opus' : 'audio/webm'
  mediaRecorder = new MediaRecorder(mediaStreamDest.stream, { mimeType })
  mediaRecorder.ondataavailable = (e) => {
    if (e.data.size > 0) recordedChunks.push(e.data)
  }
  mediaRecorder.onstop = async () => {
    const webmBlob = new Blob(recordedChunks, { type: mimeType })
    try {
      // Convert to WAV for universal playback
      const arrayBuf = await webmBlob.arrayBuffer()
      const audioBuf = await ac.decodeAudioData(arrayBuf)
      const wavBlob = encodeWavFromBuffer(audioBuf)
      downloadBlob(wavBlob, `synth_recording_${Date.now()}.wav`)
    } catch {
      // Fallback: download as webm if WAV conversion fails
      downloadBlob(webmBlob, `synth_recording_${Date.now()}.webm`)
    }
    if (mediaStreamDest && outputNode) {
      try { outputNode.disconnect(mediaStreamDest) } catch { /* already disconnected */ }
    }
    mediaStreamDest = null
  }
  mediaRecorder.start(100) // collect chunks every 100ms
  isRecording.value = true
}

function stopRecording() {
  if (!isRecording.value || !mediaRecorder) return
  mediaRecorder.stop()
  mediaRecorder = null
  isRecording.value = false
}

function toggleRecording() {
  if (isRecording.value) stopRecording()
  else startRecording()
}

/** Encode AudioBuffer to 16-bit PCM WAV Blob. */
function encodeWavFromBuffer(buffer: AudioBuffer): Blob {
  const nc = buffer.numberOfChannels, sr = buffer.sampleRate
  const len = buffer.length, ds = len * nc * 2
  const ab = new ArrayBuffer(44 + ds), v = new DataView(ab)
  const ws = (o: number, s: string) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)) }
  ws(0, 'RIFF'); v.setUint32(4, 36 + ds, true); ws(8, 'WAVE'); ws(12, 'fmt ')
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, nc, true)
  v.setUint32(24, sr, true); v.setUint32(28, sr * nc * 2, true)
  v.setUint16(32, nc * 2, true); v.setUint16(34, 16, true); ws(36, 'data'); v.setUint32(40, ds, true)
  const chs: Float32Array[] = []
  for (let c = 0; c < nc; c++) chs.push(buffer.getChannelData(c))
  let off = 44
  for (let i = 0; i < len; i++) {
    for (let c = 0; c < nc; c++) {
      const s = Math.max(-1, Math.min(1, chs[c]![i]!))
      v.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7fff, true); off += 2
    }
  }
  return new Blob([ab], { type: 'audio/wav' })
}

function toggleSequencer() {
  if (sequencer.isPlaying.value) {
    sequencer.stop()
    modulation.triggerRelease()
    return
  }
  // Stop the other engine — both share the DCA
  if (engineMode.value === 'wavetable') looper.stop()
  wireEnvelope()
  wireSequencerCallbacks()
  const ac = looper.getContext()
  sequencer.start(ac)
}

function onBpmInput(event: Event) {
  const val = parseInt((event.target as HTMLInputElement).value)
  sequencer.setBpm(val)
}

function onPresetChange(event: Event) {
  const idx = parseInt((event.target as HTMLSelectElement).value)
  if (idx >= 0) {
    sequencer.loadPreset(idx)
  } else {
    sequencer.resetGrid()
  }
}

function onStepSemitoneInput(idx: number, event: Event) {
  const val = parseInt((event.target as HTMLInputElement).value)
  sequencer.setStepSemitone(idx, val)
}

function onStepVelocityInput(idx: number, event: Event) {
  const val = parseFloat((event.target as HTMLInputElement).value)
  sequencer.setStepVelocity(idx, val)
}

// ADSR values take effect on next note-on (no mid-note re-trigger — causes clicks)

function onMidiInputChange(event: Event) {
  const val = (event.target as HTMLSelectElement).value
  midi.selectInput(val || null)
}

/** Save a file this page assembled — marked (see useMediaMarking). */
function downloadBlob(blob: Blob, filename: string) {
  void downloadMarkedBlob(blob, filename)
}

function saveRaw() {
  const blob = looper.exportRaw()
  if (!blob) return
  downloadBlob(blob, `synth_raw_${resultSeed.value ?? 0}.wav`)
}

function saveLoop() {
  const blob = looper.exportLoop()
  if (!blob) return
  downloadBlob(blob, `synth_loop_${resultSeed.value ?? 0}.wav`)
}

// ===== Preset Export/Import =====

const PRESET_VERSION = 1

interface SynthPreset {
  version: number
  name: string
  timestamp: string
  synth: {
    promptA: string
    promptB: string
    alpha: number
    magnitude: number
    noise: number
    duration: number
    steps: number
    cfg: number
    seed: number
  }
  dimExplorer: {
    spectralMode: SpectralMode
    offsets: Record<string, number>
  }
  axes: Array<{ axis: string; value: number }>
  engine: {
    mode: EngineMode
    loopMode: LoopMode
    loopStartFrac: number
    loopEndFrac: number
    loopOptimize: boolean
    crossfadeMs: number
  }
  envelope: {
    attackMs: number
    decayMs: number
    sustain: number
    releaseMs: number
  }
  modulation?: {
    envs: Array<{ attackMs: number; decayMs: number; sustain: number; releaseMs: number; amount: number; target: string; loop: boolean }>
    lfos: Array<{ rate: number; depth: number; waveform: string; target: string; mode: string }>
  }
  driftLfos?: Array<{ rate: number; depth: number; waveform: string; target: string }>
  autoRegen?: boolean
  wavetable?: {
    scan: number; interpolate: boolean
    rangeStart: number; rangeEnd: number
  }
  effects: {
    delayEnabled: boolean
    delayTimeMs: number
    delayFeedback: number
    delayMix: number
    reverbEnabled: boolean
    reverbMix: number
    reverbVariant: string
  }
  sequencer: {
    enabled: boolean
    bpm: number
    stepCount: number
    division: string
    glideTime?: number
    steps: Array<{ active: boolean; semitone: number; velocity: number; gate: number; glide?: boolean }>
  }
  arpeggiator: {
    enabled: boolean
    pattern: string
    rate: string
    octaveRange: number
  }
  filter?: {
    enabled: boolean
    type: string
    cutoff: number
    resonance: number
    envAttackMs: number
    envDecayMs: number
    envSustain: number
    envReleaseMs: number
    envAmount: number
    lfo1: { enabled: boolean; rate: number; depth: number; waveform: string; target: string }
    lfo2: { enabled: boolean; rate: number; depth: number; waveform: string; target: string }
  }
}

function exportPreset() {
  const preset: SynthPreset = {
    version: PRESET_VERSION,
    name: `${synth.promptA.slice(0, 30)}`,
    timestamp: new Date().toISOString(),
    synth: {
      promptA: synth.promptA,
      promptB: synth.promptB,
      alpha: synth.alpha,
      magnitude: synth.magnitude,
      noise: synth.noise,
      duration: synth.duration,
      steps: synth.steps,
      cfg: synth.cfg,
      seed: synth.seed,
    },
    dimExplorer: {
      spectralMode: spectralMode.value,
      offsets: { ...dimensionOffsets },
    },
    axes: axisSlots.map(s => ({ axis: s.axis, value: s.value })),
    engine: {
      mode: engineMode.value,
      loopMode: loopMode.value,
      loopStartFrac: looper.loopStartFrac.value,
      loopEndFrac: looper.loopEndFrac.value,
      loopOptimize: looper.loopOptimize.value,
      crossfadeMs: looper.crossfadeMs.value,
    },
    envelope: {
      attackMs: modulation.envs[0]!.attackMs.value,
      decayMs: modulation.envs[0]!.decayMs.value,
      sustain: modulation.envs[0]!.sustain.value,
      releaseMs: modulation.envs[0]!.releaseMs.value,
    },
    modulation: {
      envs: modulation.envs.map(e => ({
        attackMs: e.attackMs.value, decayMs: e.decayMs.value,
        sustain: e.sustain.value, releaseMs: e.releaseMs.value,
        amount: e.amount.value, target: e.target.value, loop: e.loop.value,
      })),
      lfos: modulation.lfos.map(l => ({
        rate: l.rate.value, depth: l.depth.value,
        waveform: l.waveform.value, target: l.target.value, mode: l.mode.value,
      })),
    },
    driftLfos: driftLfo.lfos.map(d => ({
      rate: d.rate.value, depth: d.depth.value,
      waveform: d.waveform.value, target: d.target.value,
    })),
    autoRegen: autoRegenEnabled.value,
    wavetable: {
      scan: wavetableScan.value,
      interpolate: wtInterpolate.value,
      rangeStart: wtRangeStart.value,
      rangeEnd: wtRangeEnd.value,
    },
    effects: {
      delayEnabled: effects.delayEnabled.value,
      delayTimeMs: effects.delayTimeMs.value,
      delayFeedback: effects.delayFeedback.value,
      delayMix: effects.delayMix.value,
      reverbEnabled: effects.reverbEnabled.value,
      reverbMix: effects.reverbMix.value,
      reverbVariant: effects.reverbVariant.value,
    },
    sequencer: {
      enabled: sequencerEnabled.value,
      bpm: sequencer.bpm.value,
      stepCount: sequencer.stepCount.value,
      division: sequencer.division.value,
      glideTime: sequencer.glideTime.value,
      steps: sequencer.steps.map(s => ({
        active: s.active, semitone: s.semitone, velocity: s.velocity, gate: s.gate, glide: s.glide,
      })),
    },
    arpeggiator: {
      enabled: arpeggiator.enabled.value,
      pattern: arpeggiator.pattern.value,
      rate: arpeggiator.rate.value,
      octaveRange: arpeggiator.octaveRange.value,
    },
    filter: {
      enabled: filter.enabled.value,
      type: filter.type.value,
      slope: filter.slope.value,
      cutoff: filter.cutoff.value,
      resonance: filter.resonance.value,
      mix: filter.mix.value,
      kbdTrack: filter.kbdTrack.value,
    } as any,
  }

  const json = JSON.stringify(preset, null, 2)
  const blob = new Blob([json], { type: 'application/json' })
  const safeName = synth.promptA.replace(/[^a-zA-Z0-9_-]/g, '_').slice(0, 40)
  // A preset is settings, not a medium: it goes out as it is.
  saveFileAsIs(blob, `synth_preset_${safeName}.json`)
}

async function importPreset(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  input.value = '' // allow re-import of same file
  // A new import clears the last sentence, so the same failure twice is said twice.
  error.value = ''

  try {
    const text = await file.text()
    const preset: SynthPreset = JSON.parse(text)

    if (!preset.version || !preset.synth?.promptA) {
      error.value = t('latentLab.crossmodal.synth.invalidPresetFile')
      return
    }

    // Restore synth params
    synth.promptA = preset.synth.promptA
    synth.promptB = preset.synth.promptB ?? ''
    synth.alpha = preset.synth.alpha ?? 0
    synth.magnitude = preset.synth.magnitude ?? 1
    synth.noise = preset.synth.noise ?? 0
    synth.duration = preset.synth.duration ?? 3
    synth.steps = preset.synth.steps ?? 8
    synth.cfg = preset.synth.cfg ?? 1
    // A preset is a sound's recipe and goes out with its own seed, also when
    // that number already stands in the field. Not while a run is
    // out: its arrival would write its own seed over the preset's. The
    // preset's number then stands in the field as entered and outlasts that
    // arrival. A preset without a seed leaves the field as it is; the field
    // takes no negative number (components/SeedControl.vue).
    const presetSeed = preset.synth.seed
    if (typeof presetSeed === 'number' && Number.isInteger(presetSeed) && presetSeed >= 0) {
      synth.seed = presetSeed
      if (!generating.value) seedAutomatic.laidBack(null, presetSeed)
    }

    // Restore dimension explorer
    if (preset.dimExplorer) {
      spectralMode.value = preset.dimExplorer.spectralMode ?? 'relative'
      Object.keys(dimensionOffsets).forEach(k => delete dimensionOffsets[Number(k)])
      if (preset.dimExplorer.offsets) {
        for (const [k, v] of Object.entries(preset.dimExplorer.offsets)) {
          dimensionOffsets[Number(k)] = v
        }
      }
    }

    // Restore axes
    if (preset.axes) {
      for (let i = 0; i < axisSlots.length; i++) {
        const saved = preset.axes[i]
        if (saved) {
          axisSlots[i]!.axis = saved.axis
          axisSlots[i]!.value = saved.value
        } else {
          axisSlots[i]!.axis = ''
          axisSlots[i]!.value = 0
        }
      }
    }

    // Restore engine settings — always reset to defaults, preset may omit this section
    {
      const eng = preset.engine
      loopMode.value = eng?.loopMode ?? 'oneshot'
      looper.setLoopStart(eng?.loopStartFrac ?? 0)
      looper.setLoopEnd(eng?.loopEndFrac ?? 1)
      looper.setLoopOptimize(eng?.loopOptimize ?? false)
      looper.setCrossfade(eng?.crossfadeMs ?? 150)
    }

    // Restore envelope (legacy: single env)
    if (preset.envelope) {
      modulation.envs[0]!.attackMs.value = preset.envelope.attackMs ?? 0
      modulation.envs[0]!.decayMs.value = preset.envelope.decayMs ?? 0
      modulation.envs[0]!.sustain.value = preset.envelope.sustain ?? 1
      modulation.envs[0]!.releaseMs.value = preset.envelope.releaseMs ?? 0
    }

    // Restore full modulation bank (overrides legacy envelope if present)
    const mod = (preset as any).modulation
    if (mod) {
      if (mod.envs) {
        for (let i = 0; i < mod.envs.length && i < modulation.envs.length; i++) {
          const src = mod.envs[i]
          const dst = modulation.envs[i]!
          dst.attackMs.value = src.attackMs ?? 0
          dst.decayMs.value = src.decayMs ?? 0
          dst.sustain.value = src.sustain ?? 1
          dst.releaseMs.value = src.releaseMs ?? 0
          dst.amount.value = src.amount ?? (i === 0 ? 1 : 0.5)
          dst.target.value = src.target ?? (i === 0 ? 'dca' : 'none')
          dst.loop.value = src.loop ?? false
        }
      }
      if (mod.lfos) {
        for (let i = 0; i < mod.lfos.length && i < modulation.lfos.length; i++) {
          const src = mod.lfos[i]
          const dst = modulation.lfos[i]!
          dst.rate.value = src.rate ?? (i === 0 ? 2 : 0.5)
          dst.depth.value = src.depth ?? 0
          dst.waveform.value = src.waveform ?? 'sine'
          dst.target.value = src.target ?? 'none'
          dst.mode.value = src.mode ?? 'free'
        }
      }
    }

    // Restore drift LFOs + auto-regen
    if (preset.driftLfos) {
      for (let i = 0; i < preset.driftLfos.length && i < driftLfo.lfos.length; i++) {
        const src = preset.driftLfos[i]!
        const dst = driftLfo.lfos[i]!
        dst.rate.value = src.rate ?? 0.01
        dst.depth.value = src.depth ?? 0
        dst.waveform.value = (src.waveform as DriftWaveform) ?? 'sine'
        dst.target.value = (src.target as DriftTarget) ?? 'none'
      }
    }
    autoRegenEnabled.value = preset.autoRegen ?? false

    // Restore wavetable params
    const wt = (preset as any).wavetable
    if (wt) {
      if (wt.scan != null) wavetableScan.value = wt.scan
      if (wt.interpolate != null) wtInterpolate.value = wt.interpolate
      if (wt.rangeStart != null) wtRangeStart.value = wt.rangeStart
      if (wt.rangeEnd != null) wtRangeEnd.value = wt.rangeEnd
    }

    // Restore effects
    if (preset.effects) {
      effects.setDelayEnabled(preset.effects.delayEnabled ?? false)
      effects.setDelayTime(preset.effects.delayTimeMs ?? 250)
      effects.setDelayFeedback(preset.effects.delayFeedback ?? 0.3)
      effects.setDelayMix(preset.effects.delayMix ?? 0.3)
      effects.setReverbEnabled(preset.effects.reverbEnabled ?? false)
      effects.setReverbMix(preset.effects.reverbMix ?? 0.3)
      if (preset.effects.reverbVariant) {
        effects.setReverbVariant(preset.effects.reverbVariant as PlateVariant)
      }
    }

    // Restore sequencer — always reset to defaults, preset may omit this section
    {
      const seq = preset.sequencer
      sequencerEnabled.value = seq?.enabled ?? false
      sequencer.setBpm(seq?.bpm ?? 120)
      sequencer.setStepCount(seq?.stepCount as any ?? 8)
      sequencer.setDivision(seq?.division as any ?? '1/8')
      sequencer.setGlideTime((seq as any)?.glideTime ?? 80)
      if (seq?.steps) {
        for (let i = 0; i < seq.steps.length && i < sequencer.steps.length; i++) {
          const s = seq.steps[i]!
          sequencer.setStepActive(i, s.active)
          sequencer.setStepSemitone(i, s.semitone)
          sequencer.setStepVelocity(i, s.velocity)
          sequencer.setStepGate(i, s.gate)
          sequencer.setStepGlide(i, (s as any).glide ?? false)
        }
      } else {
        sequencer.resetGrid()
      }
    }

    // Restore arpeggiator
    if (preset.arpeggiator) {
      arpeggiator.setEnabled(preset.arpeggiator.enabled ?? false)
      arpeggiator.setPattern(preset.arpeggiator.pattern as any ?? 'up')
      arpeggiator.setRate(preset.arpeggiator.rate as any ?? '1/8')
      arpeggiator.setOctaveRange(preset.arpeggiator.octaveRange ?? 2)
    }

    // Restore filter (pure filter — modulators are in the modulation bank)
    // Always reset to defaults (incl. Off), preset may omit this section
    {
      const filt = preset.filter
      filter.setType(filt?.type as FilterType ?? 'lowpass')
      filter.setSlope((filt as any)?.slope ?? '12')
      filter.setCutoff(filt?.cutoff ?? 1)
      filter.setResonance(filt?.resonance ?? 0.7)
      filter.setMix((filt as any)?.mix ?? 1)
      filter.setKbdTrack((filt as any)?.kbdTrack ?? 0)
      filter.setEnabled(filt?.enabled ?? false)
    }

    // Regenerate audio with restored params
    await runSynth()

    // Restore engine mode after generation (wavetable needs frames)
    if (preset.engine?.mode === 'wavetable' && wavetableOsc.hasFrames.value) {
      setEngineMode('wavetable')
    }
  } catch (e) {
    error.value = `Preset import failed: ${(e as Error).message}`
  }
}

/** Play a single C3 test note (500ms) through the current engine. */
function testNote() {
  if (!hasLoadedAudio.value) return
  wireEnvelope()
  triggerEngine(MIDI_REF_NOTE, 0.9)  // C3
  setTimeout(() => releaseCurrentNote(), 500)
}

/**
 * What ONE run is made of, read at the press and read nowhere else.
 *
 * The answer arrives seconds later. Until 2026-09-05 the record was built from
 * the live `synth` object AFTER the await, so a slider moved while the sound
 * was being made was written into the record of a sound it had no part in —
 * and every control of the column could be moved, because none of them was
 * held. It is a plain local rather than a ref, unlike MMAudio's `runPrompt` /
 * `runFacts` / `madeAt`: those are refs because their cell READS them, and
 * nothing on this surface reads this.
 */
interface SynthRunParams {
  promptA: string
  promptB: string
  alpha: number
  magnitude: number
  noise: number
  duration: number
  steps: number
  cfg: number
  seed: number
}

// The two texts the platform's check refused last, as a press and the drift
// send them. The drift asks again on every bar with the texts as they stand;
// while they are the refused ones it does not ask, so a refusal is said once
// and not on every bar. A press always asks.
let refusedTexts: string | null = null
function textsKey(promptA: string, promptB: string): string {
  return JSON.stringify([promptA, promptB.trim() ? promptB : ''])
}

// ===== Synth =====
async function runSynth() {
  // The same gate the trigger in the bar reads. The two "Apply and regenerate"
  // buttons of the axes and the explorer call this as well, and without it an empty Prompt A
  // and a second press while a run was already out both reached the card.
  if (!canRun.value) return

  // The seed automatic (composables/useSeedAutomatic): the same seed when
  // something changed since the sound on the surface was made, a new one when
  // nothing did, the field's when it was typed. The seed goes into the field.
  const runInputs = inputsKey()
  const runSeed = seedAutomatic.seedForRun(runInputs)
  const asked = textsKey(synth.promptA, synth.promptB)

  // Track pre-generation state to restore after completion
  preGenTransport = transport.value === 'generating'
    ? preGenTransport
    : (transport.value === 'playing' ? 'playing' : 'idle')
  error.value = ''
  const prevSeed = resultSeed.value
  resultSeed.value = null

  // Snapshot A/B reference values before clearing stats (needed for relative→offset conversion)
  const prevStats = embeddingStats.value
  embeddingStats.value = null
  transport.value = 'generating'
  const signal = begin()
  try {
    // Everything this run is made of, read ONCE and here.
    const made: SynthRunParams = {
      promptA: synth.promptA,
      promptB: synth.promptB,
      alpha: synth.alpha / 2 + 0.5,
      magnitude: synth.magnitude,
      noise: synth.noise,
      duration: synth.duration,
      steps: synth.steps,
      cfg: synth.cfg,
      seed: runSeed,
    }

    // Build request body — always /synth, axes included when active
    const body: Record<string, unknown> = {
      prompt_a: made.promptA,
      alpha: made.alpha,
      magnitude: made.magnitude,
      noise_sigma: made.noise,
      duration_seconds: made.duration,
      steps: made.steps,
      cfg_scale: made.cfg,
      seed: made.seed,
    }
    if (made.promptB.trim()) {
      body.prompt_b = made.promptB
    }

    // Collect non-zero dimension offsets, converting from relative mix factors if needed
    const nonZeroOffsets: Record<string, number> = {}
    const isRelative = spectralMode.value === 'relative'
      && !!(prevStats?.emb_a_values && prevStats?.emb_b_values)
    const embAVals = prevStats?.emb_a_values
    const embBVals = prevStats?.emb_b_values
    const acts = prevStats?.all_activations

    for (const [k, v] of Object.entries(dimensionOffsets)) {
      if (v === 0) continue
      if (isRelative && embAVals && embBVals && acts) {
        // Convert mix factor to actual offset: delta needed to move activation toward A or B
        const dim = Number(k)
        const actEntry = acts.find(a => a.dim === dim)
        const currentVal = actEntry?.value ?? 0
        const aVal = embAVals[dim] ?? 0
        const bVal = embBVals[dim] ?? 0
        const targetVal = v > 0
          ? currentVal + Math.abs(v) * (aVal - currentVal)
          : currentVal + Math.abs(v) * (bVal - currentVal)
        const offset = targetVal - currentVal
        if (Math.abs(offset) > 0.0001) nonZeroOffsets[k] = offset
      } else {
        nonZeroOffsets[k] = v
      }
    }
    if (Object.keys(nonZeroOffsets).length > 0) {
      body.dimension_offsets = nonZeroOffsets
    }

    // Collect active semantic axes (only those moved away from center)
    const activeAxes: Record<string, number> = {}
    for (const slot of axisSlots) {
      if (slot.axis && Math.abs(slot.value) > 0.001) {
        activeAxes[slot.axis] = slot.value
      }
    }
    if (Object.keys(activeAxes).length > 0) {
      body.axes = activeAxes
    }

    const result = await apiPost('/api/cross_aesthetic/synth', body, { signal })

    // Store axis contributions for drawbar coloring
    axisContributions.value = result.success && result.axis_contributions
      ? result.axis_contributions
      : []

    if (result.success) {
      refusedTexts = null
      resultSeed.value = result.seed
      embeddingStats.value = result.embedding_stats
      // This sound is now the one the next press is compared with.
      seedAutomatic.arrived(runInputs, result.seed ?? runSeed)

      // Ensure signal chain is wired BEFORE any audio plays — otherwise
      // looper/WT connect directly to ac.destination, bypassing the DCA.
      if (!envelopeWired) wireEnvelope()

      // Load audio — never auto-play. User triggers sound via Test button or keyboard.
      await looper.loadBuffer(result.audio_base64)

      nextTick(drawWaveform)

      // Extract wavetable frames from the new buffer (full buffer on auto-extract)
      const buf = looper.getOriginalBuffer()
      if (buf) {
        await wavetableOsc.loadFrames(buf)
        wtRangeStart.value = 0
        wtRangeEnd.value = wavetableOsc.frameCount.value
        nextTick(drawWtFrame)
      }

      // Enforce correct engine mode
      if (engineMode.value === 'wavetable') {
        const ac = looper.getContext()
        wavetableOsc.setContext(ac)
      }

      // Always paused after generation — user triggers sound explicitly
      transport.value = 'paused'

      // Record for research export
      void keepTake(
        {
          tab: 'synth', prompt_a: made.promptA, prompt_b: made.promptB,
          alpha: made.alpha, magnitude: made.magnitude, noise_sigma: made.noise,
          ...(Object.keys(activeAxes).length > 0 ? { axes: activeAxes } : {}),
          duration: made.duration, steps: made.steps, cfg: made.cfg, seed: made.seed,
        },
        { seed: result.seed, generation_time_ms: result.generation_time_ms },
        result.audio_base64,
      )
    } else {
      // Whatever the server said, said in the reader's language: an answer that
      // says nothing at all comes out as the platform's own line, rather than as
      // an English sentence written here.
      error.value = generationErrorFor(result.error)
      transport.value = preGenTransport === 'playing' ? 'playing' : 'idle'
    }
  } catch (e) {
    if (signal.aborted || isAbortError(e)) {
      // Stopped at the trigger (UCD-771): the stream closed and the route
      // ended the prompt at ComfyUI. No error line; the sound that was loaded
      // before the press stays, and so do its numbers. A run that a newer
      // press replaced (`begin` aborts it) leaves the surface to that run.
      if (currentRun() === signal) {
        embeddingStats.value = prevStats
        resultSeed.value = prevSeed
        transport.value = preGenTransport === 'playing' ? 'playing' : 'idle'
      }
      return
    }
    if (refusalKeyOf(e)) refusedTexts = asked
    error.value = generationErrorFor(e)
    transport.value = preGenTransport === 'playing' ? 'playing' : 'idle'
  } finally {
    settle(signal)
  }
}

// ===== Beat-sync'd auto-regeneration =====

/** Background synth generation — doesn't touch transport, stores result as pending. */
async function runSynthBackground() {
  if (regenInFlight.value) return
  const asked = textsKey(synth.promptA, synth.promptB)
  if (asked === refusedTexts) return
  regenInFlight.value = true
  try {
    // Apply drift offsets to alpha and axes for background generation
    const driftedAlpha = synth.alpha + driftLfo.getOffsetForTarget('alpha')
    const body: Record<string, unknown> = {
      prompt_a: synth.promptA,
      alpha: driftedAlpha / 2 + 0.5,
      magnitude: synth.magnitude,
      noise_sigma: synth.noise,
      duration_seconds: synth.duration,
      steps: synth.steps,
      cfg_scale: synth.cfg,
      seed: synth.seed,
    }
    if (synth.promptB.trim()) body.prompt_b = synth.promptB

    // Dimension offsets (read current stats without clearing)
    const nonZeroOffsets: Record<string, number> = {}
    const stats = embeddingStats.value
    const isRelative = spectralMode.value === 'relative'
      && !!(stats?.emb_a_values && stats?.emb_b_values)
    for (const [k, v] of Object.entries(dimensionOffsets)) {
      if (v === 0) continue
      if (isRelative && stats?.emb_a_values && stats?.emb_b_values && stats?.all_activations) {
        const dim = Number(k)
        const actEntry = stats.all_activations.find((a: any) => a.dim === dim)
        const currentVal = actEntry?.value ?? 0
        const aVal = stats.emb_a_values[dim] ?? 0
        const bVal = stats.emb_b_values[dim] ?? 0
        const targetVal = v > 0
          ? currentVal + Math.abs(v) * (aVal - currentVal)
          : currentVal + Math.abs(v) * (bVal - currentVal)
        const offset = targetVal - currentVal
        if (Math.abs(offset) > 0.0001) nonZeroOffsets[k] = offset
      } else {
        nonZeroOffsets[k] = v
      }
    }
    if (Object.keys(nonZeroOffsets).length > 0) body.dimension_offsets = nonZeroOffsets

    // Semantic axes — apply drift offsets
    const axisTargets: DriftTarget[] = ['sem_axis_1', 'sem_axis_2', 'sem_axis_3']
    const activeAxes: Record<string, number> = {}
    for (let i = 0; i < axisSlots.length; i++) {
      const slot = axisSlots[i]!
      const drifted = slot.value + driftLfo.getOffsetForTarget(axisTargets[i]!)
      if (slot.axis && Math.abs(drifted) > 0.001) activeAxes[slot.axis] = drifted
    }
    if (Object.keys(activeAxes).length > 0) body.axes = activeAxes

    const result = await apiPost('/api/cross_aesthetic/synth', body)
    if (result.success) {
      pendingBase64.value = result.audio_base64
    }
  } catch (e) {
    // Said, not swallowed. This is the drift's own regeneration rather than a
    // press, and it used to fail into an empty `catch {}` — so a drift that had
    // stopped making sound was indistinguishable from a drift that was off.
    // Said WHERE IT STANDS, though: nothing scrolls under a hand that is on a
    // slider on a bar boundary nobody asked for.
    const said = generationErrorFor(e)
    if (refusalKeyOf(e)) refusedTexts = asked
    // Only where the sentence changes: the same sentence again runs no watch,
    // and the flag would outlast it into the next failure somebody pressed for.
    if (error.value !== said) {
      fromDrift = true
      error.value = said
    }
  } finally {
    regenInFlight.value = false
  }
}

/** Bar-boundary callback: swap pending audio + kick off next background gen. */
async function onBarStart() {
  // 1. Swap pending buffer into active engine
  if (pendingBase64.value) {
    const base64 = pendingBase64.value
    pendingBase64.value = null

    if (engineMode.value === 'wavetable') {
      // Decode → extract frames → worklet swaps seamlessly (scan position preserved)
      try {
        const wavBytes = Uint8Array.from(atob(base64), c => c.charCodeAt(0))
        const ac = looper.getContext()
        const buffer = await ac.decodeAudioData(wavBytes.buffer.slice(0))
        await wavetableOsc.loadFrames(buffer)
      } catch { /* decode failed — skip this swap */ }
    } else {
      // Looper: load new buffer + replay with crossfade
      await looper.loadBuffer(base64)
      looper.replay()
      // Also update WT frames for potential engine switch
      const buf = looper.getOriginalBuffer()
      if (buf) await wavetableOsc.loadFrames(buf)
    }

    nextTick(drawWaveform)
  }

  // 2. Kick off next background generation if drift is active
  if (autoRegenEnabled.value && hasActiveDrift.value) {
    runSynthBackground()
  }
}

// Ctrl+Z / Ctrl+Shift+Z for dimension offsets undo/redo
function onKeyDown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key === 'z' && !e.shiftKey) {
    e.preventDefault()
    undo()
  } else if ((e.ctrlKey || e.metaKey) && e.key === 'z' && e.shiftKey) {
    e.preventDefault()
    redo()
  } else if ((e.ctrlKey || e.metaKey) && e.key === 'y') {
    e.preventDefault()
    redo()
  }
}

/**
 * The looper's two canvases take their width from the right side, the strip
 * from the preparing column. Both sides change width with the window and the
 * instrument rail, and the right side with the fold of the column too, which
 * also gives the column back its width. Only the first of these is an event of
 * the window, so the sides themselves are watched.
 */
const plotEl = ref<HTMLElement | null>(null)
const prepEl = ref<HTMLElement | null>(null)
let sideWidth: ResizeObserver | null = null
function onResize() { drawWaveform(); drawWtFrame(); drawSpectralStrip() }

onMounted(() => {
  fetchSemanticAxes()
})

/**
 * KEPT ALIVE: leaving this instrument deactivates it instead of unmounting it
 * (views/latent_lab/crossmodal_lab.vue), so what mount and unmount did for the
 * keyboard listener and the watch on the two sides has to be done on the way
 * in and out as well.
 *
 * `onKeyDown` calls `preventDefault()` for Ctrl/Cmd+Z, Ctrl/Cmd+Shift+Z and
 * Ctrl/Cmd+Y. Left on the window it reaches every surface: measured 2026-09-05,
 * a fresh MMAudio undid typing with Cmd+Z, and after one visit here the same
 * keystroke was swallowed and drove THIS surface's dimension-offset stack while
 * the text stood unchanged. The watch on the two sides would redraw three
 * canvases that are no longer in the document.
 */
onActivated(() => {
  window.addEventListener('keydown', onKeyDown)
  sideWidth ??= new ResizeObserver(onResize)
  if (plotEl.value) sideWidth.observe(plotEl.value)
  if (prepEl.value) sideWidth.observe(prepEl.value)
  // A run that failed while this surface was away has its sentence standing at
  // the head of the column; bring it under the eye now that there is an eye.
  if (error.value) void bringFailureIntoView(errLine)
})

/**
 * Leaving the synth silences it.
 *
 * While the three instruments were one file this was `watch(activeTab, …)` in
 * the dispatcher, and three components behind a `<KeepAlive>` have no such
 * watch: the sequencer's 25 ms interval (composables/useStepSequencer.ts), the
 * arpeggiator's chained timeout and — with the drift on and auto-regeneration
 * ticked — a POST to /api/cross_aesthetic/synth on every bar all kept running on
 * a surface nobody was looking at, indefinitely (measured 2026-09-05).
 *
 * `transportStop()` is what the pause does, and it does more than that watch
 * did: it releases the envelope, takes the DCA to zero and drops the buffer the
 * drift had prepared. The state afterwards is `idle`, as it was, so coming back
 * finds the instrument where it was left, without a sound.
 *
 * An unmount takes another way out: `onDeactivated` does not run then, and
 * `onUnmounted` below disposes every engine.
 */
onDeactivated(() => {
  window.removeEventListener('keydown', onKeyDown)
  sideWidth?.disconnect()
  transportStop()
  transport.value = 'idle'
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeyDown)
  sideWidth?.disconnect()
  arpeggiator.dispose()
  sequencer.dispose()
  modulation.dispose()
  driftLfo.dispose()
  filter.dispose()
  effects.dispose()
  looper.dispose()
  wavetableOsc.dispose()
})
const pageContextStore = usePageContextStore()

// Which instrument is open. The catalogue (platform_items.json) is keyed to
// this, and carries what this place says about its own technology. It was the
// dispatcher's while the three instruments were one file; each of them names
// itself now, the way every other instrument of the lab does.
const pageContext = computed<PageContext>(() => ({
  activeViewType: `${TOOL}.${TAB}`,
  pageContent: {},
}))

watch(pageContext, (ctx) => {
  pageContextStore.setPageContext(ctx)
}, { immediate: true, deep: true })

/**
 * Said again on every arrival, because a kept-alive component runs its setup —
 * and the watch above with it — exactly once. Measured 2026-09-05: after opening
 * all three instruments the help overlay answered for ImageBind Guidance for the
 * rest of the visit while the address and the surface said audio-synth.
 *
 * Only written here, never cleared here: the instrument taking over writes its
 * own context in setup, which runs BEFORE the post-flush hooks, so a clear on
 * the way out would blank what the newcomer had just written. The clear belongs
 * to leaving the lab altogether, which is an unmount.
 */
onActivated(() => {
  pageContextStore.setPageContext(pageContext.value)
})

onBeforeUnmount(() => {
  // Before, not after: the instrument taking over writes the page context in
  // its own setup, and setup runs ahead of a post-flush onUnmounted. Clearing
  // afterwards blanked what the newcomer had just written.
  pageContextStore.clearContext(pageContext.value.activeViewType)
})
</script>

<style scoped>
/* The right side holds the instrument that plays the sound, which is more
   than any window shows at once. It scrolls on
   its own; the `overflow: hidden` of the raster plots (`.lab-plot`,
   assets/flow-stage.css) would cut the sequencer off. */
.as-plot {
  gap: 0.8rem;
  overflow-y: auto;
}

/* Each box keeps the height its content asks for, and the side scrolls past
   the ones that do not fit. `.lab-work > *` makes this side a column flex
   container, where an item may shrink below its content, and `.lab-section`
   below sets `overflow: hidden`, which takes the item's automatic minimum size
   to 0: while the first column version of this surface was built (2026-09-05,
   committed with this floor as e343e75b) every section was squeezed into a
   share of the side, clipped its own content, and nothing scrolled. The floor
   stands here and not in the shared
   file, where every other `.lab-plot` is a raster whose one child shares the
   height of the surface. */
.as-plot > * { flex: 0 0 auto; }

/* The axes and the Dimension Explorer stand in the preparing column, which is
   an overflowing column flex container as well (`.lab-prep`,
   assets/flow-stage.css), and clip like every `.lab-section`: the same floor
   keeps them at the height of their content. */
.lab-prep > .lab-section { flex: 0 0 auto; }

/* The menus open on the dark surface, the example prompts' menu in its child
   component included. `:where()` keeps the weight of a bare element selector,
   so that a menu's own class (`.axis-select`, `.midi-input-select select`,
   `.pe-select` in components/PromptExamples.vue) still decides what it sets
   itself. Until 2026-11-02 this stood in assets/crossmodal-stage.css, under
   the page class of that stage, with the same reach. */
:where(.lab-page) :deep(select),
:where(.lab-page) :deep(option),
:where(.lab-page) :deep(optgroup) {
  background: var(--surface-2);
  color: #ffffff;
  color-scheme: dark;
}

/* In the klappe the head of the duration stands as close to its axis as the
   names of the other fields stand to theirs (`.settings-grid > label`). */
.advanced-settings .xm-slider-header { margin-bottom: 0; }

/* Test C3, in the looper's status row. */
.test-btn {
  padding: 0.5rem 1rem;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 6px;
  color: rgba(255, 255, 255, 0.7);
  font-size: 0.8rem;
  cursor: pointer;
}
.test-btn:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.1);
}
.test-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

/* Looper widget */
.looper-widget {
  padding: 1rem;
  background: rgba(255, 255, 255, 0.03);
  transition: opacity 0.2s;
}

.looper-widget.disabled {
  opacity: 0.35;
  pointer-events: none;
}

.looper-status {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-bottom: 0.8rem;
}

.looper-indicator {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  flex-shrink: 0;
}

.looper-indicator.pulsing {
  background: #4CAF50;
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; box-shadow: 0 0 4px rgba(76, 175, 80, 0.4); }
  50% { opacity: 0.5; box-shadow: 0 0 8px rgba(76, 175, 80, 0.8); }
}

.looper-label {
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.6);
}

.looper-duration {
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.3);
  margin-inline-start: auto;
  font-variant-numeric: tabular-nums;
}

/* Loop interval dual-range */
.loop-interval {
  margin-bottom: 0.8rem;
}

.waveform-loop-container {
  position: relative;
  height: 3rem;
}

.waveform-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  border-radius: 4px;
}

.dual-range {
  position: relative;
  height: 1.5rem;
  top: 50%;
  transform: translateY(-50%);
}

.dual-range input[type="range"] {
  position: absolute;
  width: 100%;
  top: 0;
  pointer-events: none;
  appearance: none;
  -webkit-appearance: none;
  background: transparent;
  accent-color: #4CAF50;
}

.dual-range input[type="range"]::-webkit-slider-thumb {
  pointer-events: auto;
  -webkit-appearance: none;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #4CAF50;
  cursor: pointer;
  border: none;
}

.dual-range input[type="range"]::-moz-range-thumb {
  pointer-events: auto;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #4CAF50;
  cursor: pointer;
  border: none;
}

.dual-range input[type="range"]::-webkit-slider-runnable-track {
  height: 4px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.dual-range input[type="range"]::-moz-range-track {
  height: 4px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.transpose-row {
  display: flex;
  align-items: center;
  gap: 0.8rem;
}

.transpose-row label {
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.5);
  flex-shrink: 0;
}

.transpose-row input[type="range"] {
  flex: 1;
  accent-color: #4CAF50;
}

.transpose-value {
  font-size: 0.8rem;
  color: #4CAF50;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  min-width: 2.5rem;
  text-align: right;
}

/* Loop options / Transpose mode */
.loop-options {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-top: 0.3rem;
}

.optimized-hint {
  font-size: 0.7rem;
  color: #4CAF50;
  font-variant-numeric: tabular-nums;
}

.inline-toggle {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.5);
  cursor: pointer;
}

.inline-toggle.active {
  color: #4CAF50;
}

.inline-toggle input[type="checkbox"],
.inline-toggle input[type="radio"] {
  accent-color: #4CAF50;
}

/* Normalize row */
.normalize-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-top: 0.6rem;
  margin-bottom: 0.4rem;
}

.normalize-toggle {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.6);
  cursor: pointer;
}

.normalize-toggle input[type="checkbox"] {
  accent-color: #4CAF50;
}

.peak-display {
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.3);
  font-variant-numeric: tabular-nums;
}

/* Save buttons */
.save-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-top: 0.8rem;
  /* Six words of German are wider than six of English, and the column is
     narrower here than the full-width panel this row came from: the row breaks
     into a second line rather than pushing a button past the edge. */
  flex-wrap: wrap;
}

.save-separator {
  width: 1px;
  height: 1.2rem;
  background: rgba(255, 255, 255, 0.12);
}

.save-btn {
  padding: 0.4rem 0.8rem;
  font-size: 0.75rem;
  border-radius: 5px;
  cursor: pointer;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.15);
  color: rgba(255, 255, 255, 0.6);
  transition: all 0.2s;
}

.save-btn:hover {
  background: rgba(255, 255, 255, 0.1);
  color: #ffffff;
}

.record-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.record-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #f44336;
}

.record-btn.recording {
  border-color: rgba(244, 67, 54, 0.5);
  color: #f44336;
}

.record-btn.recording .record-dot {
  animation: pulse-record 1s ease-in-out infinite;
}

@keyframes pulse-record {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

/* MIDI section */
.midi-section summary {
  background: rgba(255, 255, 255, 0.03);
}

.midi-content {
  padding: 1rem;
}

.midi-unsupported {
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.35);
  font-style: italic;
}

.midi-input-select {
  margin-bottom: 1rem;
}

.midi-input-select label {
  display: block;
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.5);
  margin-bottom: 0.3rem;
}

.midi-input-select select {
  width: 100%;
  padding: 0.5rem;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 6px;
  color: #ffffff;
  font-size: 0.85rem;
}

.midi-mapping-table h5 {
  font-size: 0.75rem;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.5);
  margin-bottom: 0.5rem;
}

.midi-mapping-table table {
  width: 100%;
  font-size: 0.75rem;
  border-collapse: collapse;
}

.midi-mapping-table td {
  padding: 0.3rem 0.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.5);
}

.midi-mapping-table td:first-child {
  color: #4CAF50;
  font-weight: 700;
  width: 5rem;
}

/* Shared collapsible section style */
.lab-section {
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 8px;
  overflow: hidden;
}

.lab-section summary {
  padding: 0.7rem 1rem;
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.5);
  cursor: pointer;
  font-weight: 400;
}

.lab-section summary:hover {
  color: rgba(255, 255, 255, 0.7);
}

/* Section action bars (Semantic Axes + Dim Explorer) */
.section-action-bar {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  margin-top: 0.5rem;
  flex-wrap: wrap;
}

.action-icon {
  width: 18px;
  height: 18px;
  vertical-align: middle;
  opacity: 0.7;
}

/* Dimension Explorer */
.dim-explorer-section {
  padding: 0.6rem;
}

.dim-explorer-content {
  margin-top: 0.6rem;
}

.dim-mode-toggle {
  border-top: none;
  padding: 0.3rem 0 0;
}

.spectral-strip-container {
  position: relative;
  height: 120px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 4px;
  overflow: hidden;
}

.spectral-canvas {
  width: 100%;
  height: 100%;
  cursor: crosshair;
  display: block;
}

.spectral-empty {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.2);
  pointer-events: none;
}

.dim-info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 1.2rem;
  margin-top: 0.3rem;
  padding: 0 0.2rem;
}

.dim-hover-info {
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.5);
  font-variant-numeric: tabular-nums;
  font-family: monospace;
}

.dim-sort-mode {
  font-size: 0.65rem;
  color: rgba(255, 255, 255, 0.25);
}

.dim-btn {
  padding: 0.25rem 0.6rem;
  background: rgba(76, 175, 80, 0.15);
  border: 1px solid rgba(76, 175, 80, 0.3);
  border-radius: 4px;
  color: #4CAF50;
  font-size: 0.7rem;
  cursor: pointer;
  transition: background 0.2s;
}

.dim-btn:hover {
  background: rgba(76, 175, 80, 0.25);
}

/* The platform has ONE amber, `255 179 0` (`ChipSelect tone-amber`,
   `.ef-warn`). This surface carried a second one,
   `#FF9800`, in six places; two ambers a shade apart on one screen read as a
   fault in the screen. */
.dim-btn-reset {
  background: rgba(255, 179, 0, 0.1);
  border-color: rgba(255, 179, 0, 0.3);
  color: #FFB300;
}

.dim-btn-reset:hover {
  background: rgba(255, 179, 0, 0.2);
}

.dim-btn-generate {
  background: rgba(76, 175, 80, 0.25);
  border-color: rgba(76, 175, 80, 0.5);
  font-weight: 400;
}

.dim-btn-generate:hover:not(:disabled) {
  background: rgba(76, 175, 80, 0.4);
}

.dim-btn-generate:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.dim-btn-undo:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.dim-offset-status {
  font-size: 0.7rem;
  color: #4CAF50;
  font-variant-numeric: tabular-nums;
}

/* Section toggles (independent on/off sections) */
.section-toggle {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  padding: 0.5rem 0;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.section-toggle .inline-toggle {
  font-size: 0.85rem;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.7);
}

.section-toggle .inline-toggle input:checked + * {
  color: #4CAF50;
}

.wavetable-mode-row {
  display: flex;
  gap: 1rem;
  margin-bottom: 0.5rem;
}

.wavetable-mode-row .inline-toggle.disabled {
  opacity: 0.35;
}

.frame-badge {
  font-size: 0.6rem;
  background: rgba(76, 175, 80, 0.25);
  color: #4CAF50;
  padding: 0.1rem 0.3rem;
  border-radius: 3px;
  margin-inline-start: 0.3rem;
  font-weight: 700;
}

/* Re-extract button */
.wt-reextract-btn {
  padding: 0.2rem 0.6rem;
  font-size: 0.75rem;
  background: rgba(76, 175, 80, 0.15);
  color: #4CAF50;
  border: 1px solid rgba(76, 175, 80, 0.3);
  border-radius: 4px;
  cursor: pointer;
  margin-inline-start: auto;
}
.wt-reextract-btn:hover {
  background: rgba(76, 175, 80, 0.25);
}

/* Frame waveform visualizer */
.wt-frame-canvas {
  width: 100%;
  height: 60px;
  margin-top: 0.4rem;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 4px;
}

/* Wavetable controls */
.wavetable-controls {
  margin-top: 0.4rem;
  margin-bottom: 0.4rem;
}

.wavetable-controls input[type="range"] {
  width: 100%;
  accent-color: #4CAF50;
}

/* Semantic wavetable builder */
.wt-build-section {
  margin: 0.5rem 0;
}

.wt-build-row {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

.wt-axis-select,
.wt-frame-select {
  padding: 0.35rem 0.5rem;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 4px;
  color: #fff;
  font-size: 0.8rem;
}

.wt-axis-select {
  flex: 1;
}

.wt-frame-select {
  width: 60px;
}

.wt-build-btn {
  padding: 0.35rem 0.8rem;
  background: rgba(156, 39, 176, 0.2);
  border: 1px solid rgba(156, 39, 176, 0.4);
  border-radius: 4px;
  color: #CE93D8;
  font-size: 0.8rem;
  cursor: pointer;
  white-space: nowrap;
}

.wt-build-btn:hover:not(:disabled) {
  background: rgba(156, 39, 176, 0.35);
}

.wt-build-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.wt-progress {
  margin-top: 0.4rem;
  position: relative;
  height: 18px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 4px;
  overflow: hidden;
}

.wt-progress-bar {
  height: 100%;
  background: rgba(156, 39, 176, 0.4);
  transition: width 0.2s;
}

.wt-progress-label {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  text-align: center;
  font-size: 0.7rem;
  line-height: 18px;
  color: rgba(255, 255, 255, 0.7);
}

.effects-params {
  padding: 0.3rem 0;
}

.filter-params {
  padding: 0.3rem 0;
}

.mod-header {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.3rem 0;
}

.mod-header h5 {
  margin: 0;
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.6);
  min-width: 3rem;
}

.mod-target-select {
  padding: 0.2rem 0.4rem;
  font-size: 0.7rem;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 4px;
  color: rgba(255, 255, 255, 0.8);
}

.loop-toggle {
  font-size: 0.65rem !important;
}

.filter-type-select,
.lfo-select {
  padding: 0.2rem 0.4rem;
  font-size: 0.7rem;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 4px;
  color: rgba(255, 255, 255, 0.8);
}

.arp-select {
  padding: 0.3rem 0.5rem;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 5px;
  color: #ffffff;
  font-size: 0.75rem;
}

/* Step Sequencer controls */
.sequencer-controls {
  margin-bottom: 0.6rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.sequencer-transport {
  display: flex;
  align-items: center;
  gap: 0.8rem;
}

.seq-play-btn {
  padding: 0.4rem 1rem;
  border-radius: 6px;
  font-size: 0.8rem;
  cursor: pointer;
  transition: all 0.2s;
  background: rgba(76, 175, 80, 0.15);
  border: 1px solid rgba(76, 175, 80, 0.3);
  color: #4CAF50;
  font-weight: 700;
}

.seq-play-btn:hover:not(:disabled) {
  background: rgba(76, 175, 80, 0.25);
}

.seq-play-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.seq-step-count {
  display: flex;
  gap: 0;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 4px;
  overflow: hidden;
}

.step-count-btn {
  padding: 0.25rem 0.5rem;
  background: rgba(255, 255, 255, 0.03);
  border: none;
  border-inline-end: 1px solid rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.5);
  font-size: 0.7rem;
  cursor: pointer;
  transition: all 0.15s;
}

.step-count-btn:last-child {
  border-inline-end: none;
}

.step-count-btn.active {
  background: rgba(76, 175, 80, 0.15);
  color: #4CAF50;
  font-weight: 700;
}

.seq-division {
  display: flex;
  gap: 0;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 4px;
  overflow: hidden;
}

.division-btn {
  padding: 0.25rem 0.4rem;
  background: rgba(255, 255, 255, 0.03);
  border: none;
  border-inline-end: 1px solid rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.5);
  font-size: 0.65rem;
  cursor: pointer;
  transition: all 0.15s;
}

.division-btn:last-child {
  border-inline-end: none;
}

.division-btn.active {
  background: rgba(76, 175, 80, 0.15);
  color: #4CAF50;
  font-weight: 700;
}

/* Scan track with range brackets */
/* A TIME axis: the frames run from the first to the last, left to right,
   whatever direction the page around them runs in. Said out loud, because the
   two brackets that mark the range are drawn with a physical `border-left` and
   `border-right` and would otherwise be an unstated exception. */
.wt-scan-track {
  position: relative;
  height: 28px;
  margin-bottom: 0.2rem;
  direction: ltr;
}

.wt-scan-track input[type="range"] {
  width: 100%;
  position: relative;
  z-index: 2;
}

.wt-range-band {
  position: absolute;
  top: 4px;
  height: 20px;
  background: rgba(206, 147, 216, 0.1);
  border-radius: 2px;
  z-index: 0;
  pointer-events: none;
}

.wt-bracket {
  position: absolute;
  top: 0;
  width: 6px;
  height: 28px;
  z-index: 3;
  cursor: ew-resize;
  touch-action: none;
}

.wt-bracket-start {
  border-left: 2px solid #CE93D8;
  border-top: 2px solid #CE93D8;
  border-bottom: 2px solid #CE93D8;
  border-radius: 3px 0 0 3px;
  transform: translateX(-6px);
}

.wt-bracket-end {
  border-right: 2px solid #CE93D8;
  border-top: 2px solid #CE93D8;
  border-bottom: 2px solid #CE93D8;
  border-radius: 0 3px 3px 0;
}

.wt-scan-marker {
  position: absolute;
  top: 2px;
  width: 2px;
  height: 24px;
  background: #4CAF50;
  border-radius: 1px;
  z-index: 1;
  pointer-events: none;
  transform: translateX(-1px);
  transition: left 0.05s linear;
}

.wt-bracket:hover {
  border-color: #E1BEE7;
}

.midi-sync-badge {
  font-size: 0.7rem;
  padding: 0.2rem 0.5rem;
  background: rgba(33, 150, 243, 0.15);
  border: 1px solid rgba(33, 150, 243, 0.3);
  border-radius: 4px;
  color: #2196F3;
  font-weight: 400;
  margin-inline-start: auto;
}

.sequencer-settings-row {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}

.sequencer-preset {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.sequencer-preset label,
.sequencer-bpm label {
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.4);
  flex-shrink: 0;
}

.sequencer-preset select {
  padding: 0.3rem 0.4rem;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 5px;
  color: #ffffff;
  font-size: 0.75rem;
}

.sequencer-bpm {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex: 1;
}

.sequencer-bpm input[type="range"] {
  flex: 1;
  min-width: 80px;
  accent-color: #4CAF50;
}

.seq-bpm-value {
  font-size: 0.75rem;
  color: #4CAF50;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  min-width: 2rem;
  text-align: right;
}

/* Step Grid */
/* On-screen keyboard */
.keyboard-row {
  display: flex;
  gap: 2px;
  margin: 0.5rem 0;
}

.key-btn {
  flex: 1;
  padding: 0.5rem 0;
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.7);
  font-size: 0.65rem;
  cursor: pointer;
  transition: all 0.1s;
  user-select: none;
  touch-action: none;
}

.key-btn.black {
  background: rgba(255, 255, 255, 0.02);
  color: rgba(255, 255, 255, 0.4);
  border-color: rgba(255, 255, 255, 0.08);
}

.key-btn.active {
  background: rgba(76, 175, 80, 0.3);
  color: #4CAF50;
  border-color: rgba(76, 175, 80, 0.5);
}

.hold-btn {
  font-size: 0.6rem;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.hold-btn.active {
  background: rgba(255, 179, 0, 0.3);
  color: #FFB300;
  border-color: rgba(255, 179, 0, 0.5);
}

.key-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.seq-grid {
  display: grid;
  gap: 2px;
  padding: 0.4rem 0;
  /* A step needs about 24 px, so 32 steps need about 830 px, more than the
     right side has at most widths, and 16 steps more than it has on a narrow
     page. The row scrolls sideways in itself rather than being cut off by the
     section around it, which clips (`.lab-section`). */
  overflow-x: auto;
}

.seq-grid-5 { grid-template-columns: repeat(5, 1fr); }
.seq-grid-8 { grid-template-columns: repeat(8, 1fr); }
.seq-grid-10 { grid-template-columns: repeat(10, 1fr); }
.seq-grid-16 { grid-template-columns: repeat(16, 1fr); }
.seq-grid-32 { grid-template-columns: repeat(32, 1fr); }

.seq-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 4px 2px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.06);
  transition: border-color 0.1s, background 0.1s;
}

.seq-step.playing {
  border-color: rgba(76, 175, 80, 0.5);
  background: rgba(76, 175, 80, 0.06);
}

.seq-step.muted {
  opacity: 0.35;
}

.seq-step-num {
  font-size: 0.55rem;
  color: rgba(255, 255, 255, 0.25);
  font-variant-numeric: tabular-nums;
}

/* Vertical semitone slider */
.seq-semitone-slider {
  writing-mode: vertical-lr;
  direction: rtl;
  width: 18px;
  height: 60px;
  accent-color: #4CAF50;
  cursor: pointer;
}

.seq-semitone-val {
  font-size: 0.6rem;
  color: rgba(255, 255, 255, 0.5);
  font-variant-numeric: tabular-nums;
  min-height: 1em;
}

/* Step active toggle dot */
.seq-step-toggle {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.08);
  cursor: pointer;
  transition: all 0.1s;
  padding: 0;
}

.seq-step-toggle.on {
  background: rgba(76, 175, 80, 0.5);
  border-color: rgba(76, 175, 80, 0.7);
}

.seq-step-toggle.playing {
  background: #4CAF50;
  border-color: #4CAF50;
  box-shadow: 0 0 6px rgba(76, 175, 80, 0.7);
}

.seq-glide-btn {
  width: 16px;
  height: 14px;
  border-radius: 3px;
  border: 1px solid rgba(255, 255, 255, 0.15);
  background: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.3);
  font-size: 0.55rem;
  font-weight: 700;
  cursor: pointer;
  padding: 0;
  line-height: 1;
  transition: all 0.1s;
}

.seq-glide-btn.on {
  background: rgba(255, 179, 0, 0.3);
  border-color: rgba(255, 179, 0, 0.6);
  color: #FFB300;
}

/* Horizontal velocity slider (small) */
.seq-velocity-slider {
  width: 100%;
  height: 4px;
  accent-color: rgba(255, 255, 255, 0.4);
  cursor: pointer;
}

/* ADSR Envelope */
/* Synth box grouping */
.synth-box {
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  padding: 0.6rem;
  margin-bottom: 0.5rem;
}

/* The preset row is a box of the right side, which spaces its boxes with its
   own gap (`.as-plot`). */
.preset-box { margin-bottom: 0; }

/* Drift marker: ghost indicator showing modulated position on slider track */
.xm-slider-drift-track {
  position: relative;
  width: 100%;
}

.xm-slider-drift-track input[type="range"] {
  width: 100%;
}

.drift-marker {
  position: absolute;
  top: 50%;
  width: 3px;
  height: 14px;
  background: rgba(255, 167, 38, 0.7);
  border-radius: 1px;
  transform: translate(-50%, -50%);
  pointer-events: none;
  z-index: 2;
  transition: left 0.06s linear;
}

.drift-marker-wt {
  top: 50%;
  height: 100%;
  background: rgba(255, 167, 38, 0.5);
}

.axis-drift-track {
  grid-area: track;
  min-width: 0;
}

.drift-autoregen {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding-top: 0.5rem;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  margin-top: 0.4rem;
}

.regen-badge {
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  padding: 0.1rem 0.4rem;
  border-radius: 3px;
}

.regen-badge.generating {
  display: inline-flex;
  align-items: center;
  color: #ffa726;
  background: rgba(255, 167, 38, 0.12);
}

.regen-badge.ready {
  color: #66bb6a;
  background: rgba(102, 187, 106, 0.12);
}

.adsr-section {
  padding-top: 0.4rem;
}

.adsr-section h5 {
  font-size: 0.75rem;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.5);
  margin-bottom: 0.3rem;
}

.adsr-grid {
  display: grid;
  /* Two beside each other wherever there is room for two, one below the other
     where there is not. A fixed `1fr 1fr` kept two columns of 217 px each in a
     416 px column and pushed the envelope sliders out of the plot. */
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 0.6rem 1.2rem;
  margin-top: 0.5rem;
}

.adsr-slider {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.adsr-slider label {
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.5);
  min-width: 1.5rem;
  flex-shrink: 0;
}

.adsr-slider input[type="range"] {
  flex: 1;
  /* A range input carries an intrinsic width of ~129 px, and `min-width: auto`
     on a flex item honours it, so the row could not shrink below 217 px. */
  min-width: 0;
  accent-color: #4CAF50;
}

.adsr-value {
  font-size: 0.7rem;
  color: #4CAF50;
  font-variant-numeric: tabular-nums;
  min-width: 3rem;
  text-align: right;
  flex-shrink: 0;
}

/* Semantic Axes Section */
.semantic-axes-section summary {
  background: rgba(255, 255, 255, 0.03);
}

.semantic-axes-content {
  padding: 0.8rem;
}

.semantic-axes-slots {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  margin-bottom: 1rem;
}

.axis-slot {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding: 0.6rem;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
}

.axis-color-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
  align-self: flex-start;
}

.axis-select {
  width: 100%;
  padding: 0.4rem 0.5rem;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 4px;
  color: #ffffff;
  font-size: 0.8rem;
  color-scheme: dark;
}

.axis-select:focus {
  outline: none;
  border-color: rgba(76, 175, 80, 0.5);
}

/* Two lines: the two poles over the ends of the track, then the track with the
   value beside it. In one line each pole took 6rem, which in the preparing
   column left the track 67 px at 1440 x 900 and nothing at 1194 x 834
   (measured 2026-11-03). */
.axis-slider-row {
  display: grid;
  grid-template-columns: 1fr 1fr auto;
  grid-template-areas:
    "b a ."
    "track track value";
  align-items: center;
  column-gap: 0.5rem;
  row-gap: 0.15rem;
}

/* A pole name wraps between its words rather than being cut: at 900 x 700 a
   name has about 49 px. A word keeps its letters together, and its column
   takes the width of the longest word. Both names stand on the track,
   whichever of them wraps. */
.axis-pole-label {
  font-size: 0.68rem;
  color: rgba(255, 255, 255, 0.4);
  overflow-wrap: break-word;
  align-self: end;
}

.axis-pole-label.pole-b {
  grid-area: b;
}

.axis-pole-label.pole-a {
  grid-area: a;
  text-align: end;
}

.axis-range {
  flex: 1;
  min-width: 0;
}

.axis-value {
  grid-area: value;
  font-size: 0.75rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  min-width: 2.5rem;
  text-align: right;
}

/* Every number this surface prints is read left to right, whatever direction
   the page around it runs in. A sign, a slash and a space are bidi NEUTRALS:
   inside an Arabic or Hebrew paragraph the algorithm carries them to the far
   side of the digits, and the alpha readout −0.17 was read as 0.17− (measured
   in Arabic, 2026-09-05). The same isolate the marked slider gives the heads of
   its own axis (components/MarkedSlider.vue).

   The list covers every place a sign, a slash or a pair of numbers can appear,
   not only the ones a default surface happens to show: the octave buttons
   (`-1` / `+1`) and a step's semitone (`-12` / `+7`) are both rendered without
   any setting being touched and were both measured reversed in Arabic. The
   seven below them can each print one and are covered for the same reason. */
.xm-slider-value,
.transpose-value,
.peak-display,
.seq-bpm-value,
.adsr-value,
.axis-value,
.division-btn,
.seq-semitone-val,
.dim-hover-info,
.dim-offset-status,
.optimized-hint,
.looper-duration,
.wt-progress-label,
.frame-badge,
.midi-sync-badge {
  direction: ltr;
  unicode-bidi: isolate;
}

/* Narrow: the two sides stack, and the page scrolls in itself. Measured on the
   page, not the window, as in views/latent_lab/mmaudio.vue: the instrument
   rail takes 240 to 340 px of the window while it is open. Stacked, the right
   side is as tall as its content. */
.lab-page { container: synth / inline-size; }
@container synth (max-width: 640px) {
  .lab-main { overflow-y: auto; }
  .lab-stage { flex: 0 0 auto; }
  .lab-work, .lab-work.folded { grid-template-columns: 1fr; grid-template-rows: auto; row-gap: 16px; }
}
</style>

