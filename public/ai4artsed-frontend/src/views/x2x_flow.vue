<template>
  <!-- Root-level guards: a drag released outside the board drop zone must
       not trigger the browser's default file-drop navigation. -->
  <div
    class="flow-view"
    @dragover.prevent
    @drop.prevent
    @pointerover="hintOver"
    @pointerout="hintOut"
    @pointerdown.capture="closeSign"
  >
    <!-- The flow: three uniform nodes. They are the interface, not a diagram. -->
    <div class="map-wrap">
      <div ref="mapEl" class="fl-map" :style="{ aspectRatio: `${W} / ${H}` }">
        <svg class="edges" :width="cw" :height="ch">
          <line
            v-for="(e, i) in edgeLines"
            :key="i"
            :class="{ on: e.on }"
            :x1="e.p[0]"
            :y1="e.p[1]"
            :x2="e.p[2]"
            :y2="e.p[3]"
          />
        </svg>

        <!-- The reserved rectangle: of the whole top band, only this — hugging
             the three boxes, width flexible — is locked out of the canvas. It
             keeps material from falling behind or over the boxes; everything
             else in the band is reachable material space. -->
        <div class="lock-rect" :style="lockRectStyle"></div>

        <!-- preparation: what this takes shape as, and the machine that does it.
             What material is brought in is NOT decided here: the plus lies on
             the surface, where the material is to land. -->
        <div class="nd mix" :class="{ compact: isCompact(RMAP.create), low: rect(RMAP.create).height < 62 }" :style="rectStyle(RMAP.create)">
          <div class="cr-media">
            <MediumGlyph
              v-for="m in MEDIA"
              :key="m"
              :id="m"
              class="g"
              data-hold
              :class="{ lit: inferredMedia.has(m) && activeMedium !== m, primary: activeMedium === m && mediumClaimed, manual: manualMedium === m }"
              @click.stop="onMediumClick(m)"
              @pointerdown.stop="startHold(m)"
              @pointerup="endHold"
              @pointerenter="enterSign(mediumSign(m), $event)"
              @pointerleave="leaveMedium"
            />
          </div>
          <div
            class="cr-model"
            :class="{ held: modelChoiceInForce }"
            :data-hint="crModelTitle"
            :aria-label="crModelTitle"
            :data-own-card="crModelCard ? '' : undefined"
            @pointerenter="enterModelCard(paramsOpen ? undefined : crModelCard, $event)"
            @pointerleave="leaveModelCard"
            @pointerdown="pressModelCard(crModelCard, $event)"
            @pointerup="releaseModelCard"
            @pointercancel="releaseModelCard"
          >
            <!-- a model with values to set is a chip, and a press opens them -->
            <button v-if="paramRows.length" ref="paramsChip" type="button" class="cr-chip" :aria-expanded="paramsOpen" @click="onModelChip">
              <span class="cr-name">{{ createLabel }}</span>
              <svg width="8" height="5" viewBox="0 0 8 5" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M1 1l3 3 3-3" /></svg>
            </button>
            <span v-else class="cr-name">{{ createLabel }}</span>
            <!-- the net beside the model: a LoRA in the ring goes with this run -->
            <span v-if="carriedLoras.length" class="cr-lora" :data-hint="carriedLoraLabel" :aria-label="carriedLoraLabel"><LoraGlyph /></span>
          </div>
        </div>

        <!-- generation: a triangle until it runs, then the run's own card -->
        <div
          class="nd op"
          :class="{
            live: genPhase === 'pulse',
            ready: canRun,
            wide: genExpanded,
            anim: stageSettled,
            holding: !!holdOn,
            compact: isCompact(RMAP.gen),
          }"
          :style="[rectStyle(genRect), holdOn ? { '--hold': String(holdPct) } : {}]"
          :data-hint="canAbortGen ? t('x2xFlow.runGesture') : undefined"
          :aria-label="canAbortGen ? t('x2xFlow.runGesture') : undefined"
          :data-hold="canAbortGen ? '' : undefined"
          @click="onGenClick"
          @pointerdown="startStopHold($event)"
          @pointermove="moveStopHold"
          @pointerup="endStopHold"
          @pointercancel="endStopHold"
          @contextmenu="endStopHold"
          @mouseenter="genHover = true"
          @mouseleave="genHover = false"
        >
          <svg
            v-if="genPhase !== 'info' && !genExpanded"
            class="play"
            :class="{ off: !canRun }"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path d="M8 5.5 19 12 8 18.5Z" fill="currentColor" />
          </svg>

          <!-- The run, station by station: what is read, who transforms it,
               with which model, where that model runs, and what the card
               draws while it does. The panel itself is FlowRunPanel — the cover
               band opens the same one over its own chain. -->
          <FlowRunPanel v-else-if="genExpanded" :stations="runStations">
            <template #foot>
              <!-- The way OUT of a running box stands at the head of the line.
                   It is the only thing on this foot that can be acted on; the
                   figures beside it are read, not used. -->
              <span class="gr-stop" :class="{ armed: !!holdOn }">
                {{ genStopping ? t('x2xFlow.stopping') : t('x2xFlow.holdToStop') }}
              </span>
            </template>
          </FlowRunPanel>

          <!-- The caption: what resting on this box shows, or that the last
               run was stopped. -->
          <div
            v-if="runCaption && !genExpanded"
            class="run-cap"
            :class="{ 'run-cap-note': stoppedShown }"
          >
            {{ runCaption }}
          </div>

          <div v-if="genPhase === 'info' && !genExpanded" class="gi" :style="{ '--gi-lines': String(giLines) }">
            <!-- What THIS run is, not what the next one would be: after a
                 reading, modelMeta still holds the last generation's model. -->
            <div v-if="!giCrowded" class="gi-model">
              {{ readingRun ? readingLabel : resolveModelName(modelMeta) }}
            </div>
            <div class="gi-state">
              <span v-if="deviceBusy && !isExecuting" class="gi-run">{{ deviceBusyLine }}</span>
              <!-- A stopped run whose finished piece is still being laid down
                   holds this face for that moment. -->
              <span v-if="genStopped" class="gi-note">{{ t('x2xFlow.stopped') }}</span>
              <span v-if="analyzing" class="gi-run">{{ t('x2xFlow.analyzing') }}</span>
              <span v-else-if="adapting" class="gi-run">{{ t('x2xFlow.adapting') }}</span>
              <span v-else-if="safetyState === 'running'" class="gi-run">{{ t('x2xFlow.safetyRunning') }}</span>
              <template v-else-if="safetyState === 'passed'">
                <span class="gi-ok">✓ {{ t('x2xFlow.safetyPassed') }}</span>
                <span v-if="showTranslatedStamp" class="gi-note">{{ t('x2xFlow.safetyTranslated') }}</span>
              </template>
              <span v-else-if="safetyState === 'blocked'" class="gi-err">{{ t('x2xFlow.blocked') }}</span>
              <span v-if="queuePosition > 0" class="gi-note">{{ t('x2xFlow.queuePos', { n: queuePosition }) }}<template v-if="queueWaitLabel"> · {{ queueWaitLabel }}</template></span>
              <!-- The numbers this generation runs with, and where in it the
                   card is. The energy figures stand in the page header. -->
              <span v-for="p in cardParams" :key="p" class="gi-note">{{ p }}</span>
              <span v-if="runPhaseLine" class="gi-run gi-phase" :title="runPhaseLine">{{ runPhaseLine }}</span>
            </div>
            <!-- A run that did not come back states the CAUSE first, in red, and
                 what to DO underneath, in grey. The instruction may take two
                 lines; where it does, the model name above steps aside for as
                 long as the message stands. The engine's own words are in the
                 hover. -->
            <div
              v-if="generationErrorMessage"
              ref="giBodyEl"
              class="gi-body"
              :class="genFailShown ? 'gi-fail' : 'gi-err'"
              :title="genFailDetail || generationErrorMessage"
            >
              {{ generationErrorMessage }}
            </div>
            <!-- The backend writes its reasons in German and only in German,
                 and two of the Stage-3 ones are developer strings that would put
                 the matched forbidden terms back on the screen. The box says the
                 sentence the block message's `reason_key` names, as every other
                 surface does; it showed the reason raw until 2026-09-04. -->
            <div
              v-else-if="blockMessage"
              ref="giBodyEl"
              class="gi-body gi-err"
              :title="t(safetyBlockMessageKey(blockMessage))"
            >
              {{ t(safetyBlockMessageKey(blockMessage)) }}
            </div>
            <!-- While the generation runs, the prompt makes room for its numbers
                 and its phase; it comes back when the run is done. -->
            <div v-else-if="currentStage !== 'stage4'" ref="giBodyEl" class="gi-body" :title="interceptionResult">
              {{ interceptionResult }}
            </div>
            <div v-if="genFailAction" ref="giActEl" class="gi-state">
              <span class="gi-act">{{ genFailAction }}</span>
            </div>
            <div v-if="isExecuting" class="gi-bar">
              <div class="gi-fill" :style="{ width: generationProgress + '%' }"></div>
            </div>
          </div>

          <!-- What was picked could not be served by what lies there, so the
               automatic route runs. Said out loud, because the box otherwise
               names a model nobody chose. -->
          <div
            v-if="droppedChoice && genPhase !== 'info' && !genExpanded"
            class="run-note"
            :data-hint="droppedChoice"
            :aria-label="droppedChoice"
          >
            {{ droppedChoice }}
          </div>
        </div>

        <!-- output: the denoising preview, then the media itself -->
        <div class="nd out" :class="{ compact: isCompact(RMAP.output) }" :style="rectStyle(RMAP.output)">
          <img v-if="currentStage === 'stage4' && previewImage" class="out-media" :src="previewImage" alt="" />
          <div v-if="outPhase" class="out-phase">{{ outPhase }}</div>
          <img v-else-if="mediaUrl && mediaType === 'image'" class="out-media" :src="mediaUrl" alt="" />
          <video
            v-else-if="mediaUrl && mediaType === 'video'"
            class="out-media"
            :src="mediaUrl"
            controls
            draggable="true"
            :data-hint="t('x2xFlow.dragToBoard')"
            :aria-label="t('x2xFlow.dragToBoard')"
            @dragstart="onArtifactDrag($event, 'video')"
          ></video>
          <audio
            v-else-if="mediaUrl && (mediaType === 'audio' || mediaType === 'sound' || mediaType === 'music')"
            class="out-audio"
            :src="mediaUrl"
            controls
            draggable="true"
            :data-hint="t('x2xFlow.dragToBoard')"
            :aria-label="t('x2xFlow.dragToBoard')"
            @dragstart="onArtifactDrag($event, 'audio')"
          ></audio>
          <!-- What is dragged off the picture of a model is the model: dragged as
               a picture it lay on the board as a flat image. -->
          <img
            v-else-if="mediaType === '3d' && meshThumb"
            class="out-media"
            :src="meshThumb"
            draggable="true"
            :data-hint="t('x2xFlow.inspect3d')"
            :aria-label="t('x2xFlow.inspect3d')"
            @click="meshOpen = true"
            @dragstart="onArtifactDrag($event, '3d')"
            alt=""
          />
          <button
            v-else-if="mediaType === '3d'"
            class="out-link"
            draggable="true"
            @click="meshOpen = true"
            @dragstart="onArtifactDrag($event, '3d')"
          >
            {{ t('x2xFlow.inspect3d') }}
          </button>
          <button
            v-else-if="mediaType === 'code' && outputCode && codeKind"
            class="out-link"
            @click="codeOpen = true"
          >
            {{ t('x2xFlow.inspectCode') }}
          </button>
          <div v-else class="lbl">{{ t('x2xFlow.nOutput') }}</div>
          <!-- A model whose picture is still being taken shows a button, and a
               sketch has its marking in its code. -->
          <AiSign
            v-if="!outPhase && mediaUrl && mediaType !== 'code' && (mediaType !== '3d' || meshThumb)"
            :key="mediaType"
            :src="mediaUrl"
            :at="['audio', 'sound', 'music'].includes(mediaType) ? 'above' : 'medium'"
          />
        </div>
      </div>

      <!-- model choices, on a long press of a medium glyph -->
      <transition name="fade">
        <FlowBubbles
          v-if="bubblesFor"
          :style="bubblesStyle"
          :options="bubbleOptions"
          :active-id="resolvedConfigId"
          @pick="pickModel"
        />
      </transition>

      <!-- the values of the model, on a press of its name -->
      <transition name="fade">
        <FlowParams
          v-if="paramsOpen && paramRows.length"
          class="params"
          :style="paramsStyle"
          :rows="paramRows"
          :opener="paramsChip"
          @choose="chooseParam"
          @close="paramsOpen = false"
        />
      </transition>

      <!-- the card at the model's name in the create box -->
      <InfoCard
        :open="!!modelCardShown"
        :x="modelCardX"
        :y="modelCardY"
        :above="modelCardAbove"
        :interactive="!!modelCardShown?.modelKey"
        @enter="keepModelCard"
        @leave="dismissModelCard"
      >
        <InfoCardFacts v-if="modelCardShown" :info="modelCardShown" @opened="closeModelCard" />
      </InfoCard>

      <!-- the card at a sign: what it is, and what holding it does. The
           platform's card instead of a `title`, which a browser shows late
           and not every time. -->
      <InfoCard :open="!!signShown" :x="signX" :y="signY" :above="signAbove">
        <template v-if="signShown">
          <div v-if="signShown.head" class="sign-head">{{ signShown.head }}</div>
          <div v-if="signShown.text" class="sign-text">{{ signShown.text }}</div>
        </template>
      </InfoCard>

      <!-- the prompt as actually submitted, shown on hover while idle -->
      <transition name="fade">
        <div
          v-if="genHover && lastSubmittedPrompt && genPhase === 'idle'"
          class="gen-prompt"
          :style="genPromptStyle"
        >
          <div class="gen-prompt-head">{{ t('x2xFlow.promptSubmitted') }}</div>
          <div class="gen-prompt-body">{{ lastSubmittedPrompt }}</div>
        </div>
      </transition>

      <!-- The prompt was held in a panel of its own until 2026-08-28, and at
           the prompt until 2026-09-03. It is read and changed on the table, in
           the box the adaption wrote; a run goes on from there without a stop. -->
    </div>

    <!-- The viewport is the canvas. Material floats on it, nothing encloses it. -->
    <div
      ref="canvasEl"
      class="canvas"
      @pointerdown="onCanvasPointerDown"
      @wheel="onWheelZoom"
      @dragover.prevent="zoneGlow = true"
      @dragleave="onDragLeave"
      @drop.prevent="onDrop"
    >
      <div class="world" :style="worldStyle">
        <!-- The action zone: a place, not a frame. What lies in it is what the
             next generation reads, and nothing else: an empty zone reads
             nothing (UCD-489, 2026-11-23). -->
        <div
          class="zone"
          :class="{ glow: zoneGlow, holds: zoneArmed }"
          :style="zoneStyle"
          :data-hint="t('x2xFlow.zoneHint')"
          :aria-label="t('x2xFlow.zoneHint')"
        ></div>
        <span
          class="zone-grip"
          :style="{ left: zone.x + 'px', top: zone.y - zone.r + 'px' }"
          :data-hint="t('x2xFlow.zoneDrag')"
          :aria-label="t('x2xFlow.zoneDrag')"
          @pointerdown.stop.prevent="startZoneDrag"
        ></span>
        <span
          class="zone-size"
          :style="{ left: zone.x + zone.r + 'px', top: zone.y + 'px' }"
          :data-hint="t('x2xFlow.zoneResize')"
          :aria-label="t('x2xFlow.zoneResize')"
          @pointerdown.stop.prevent="startZoneResize"
        ></span>
        <button
          v-if="readableInZone"
          class="zone-read"
          :style="{ left: zone.x - zone.r + 'px', top: zone.y + 'px' }"
          :data-hint="t('x2xFlow.zoneRead')"
          :aria-label="t('x2xFlow.zoneRead')"
          @pointerdown.stop
          @click.stop="runReading"
        >
          <svg viewBox="0 -960 960 960" fill="currentColor" aria-hidden="true">
            <path d="M784-120 532-372q-30 24-69 38t-83 14q-109 0-184.5-75.5T120-580q0-109 75.5-184.5T380-840q109 0 184.5 75.5T640-580q0 44-14 83t-38 69l252 252-56 56ZM380-420q67 0 113.5-46.5T540-580q0-67-46.5-113.5T380-740q-67 0-113.5 46.5T220-580q0 67 46.5 113.5T380-420Z" />
          </svg>
        </button>
        <!-- The document card: a PDF the platform summarised. It is material
             like every other card: in the ring, the next run reads it
             (`effDocStrips`); outside it, it lies ready. The strip
             lies in the WORLD, among the cards, and is placed, moved and sized
             like them — its own coordinates, `landFromPlus` for the place it
             lands on, the shared drag/resize engine for the grip and the corner.
             Until 2026-09-28 it stood in the screen-fixed layer at a hardcoded
             60/60, so a second document lay exactly on the first and neither
             could be moved off it, and the card's grip and corner were drawn but
             wired to nothing.
             While the analysis runs the card already stands here, `busy`: the
             same half-opacity a picture wears while it uploads, over the strip's
             own head, which names the file that was picked. Its × takes the card
             off the board, so it does not carry the clear-canvas tooltip it was
             given here (`canvasClearConfirmYes`, "Clear canvas"); the cards
             above it name nothing there either.
             Drawn before the cards, so every card lies above a strip: on a
             full view a strip can land over the prompt box, and a prompt
             carried out of it landed under it, where nobody saw it arrive. -->
        <FlowCard
          v-for="s in sceneStrips"
          :key="s.id"
          class="doc-card"
          :class="{ busy: s.uploading, inzone: zoneStripIds.has(s.id) }"
          :style="{ left: s.x + 'px', top: s.y + 'px', width: s.w + 'px', height: s.h + 'px' }"
          bar
          closable
          resizable
          scroll
          :resize-title="t('x2xFlow.resize')"
          @grip-down="startItemDrag($event, s)"
          @resize-down="startCardResize($event, s, { mode: 'free' })"
          @close="removeSceneStrip(s.id)"
        >
          <template #bar>
            <span v-if="surplusStripIds.has(s.id)" class="asm-surplus" :data-hint="t('x2xFlow.surplusHint')" :aria-label="t('x2xFlow.surplusHint')"
              >?</span
            >
          </template>
          <!-- The wheel belongs to the card, as in the text card: on the table it
               pans, and what lies below the fold of a card stayed out of reach. -->
          <SceneStrip
            :doc="s.doc"
            :status="sceneStatus(s)"
            :waiting="sceneWaiting(s)"
            :since="s.stepSince"
            @carry="carryScenePrompt"
            @wheel.stop
          />
        </FlowCard>

        <!-- The box is FlowCard; where it sits and how wide it is stays here,
             and so does everything that makes it material you can pick up
             again — the bar, the grip, the delete button, the handle. -->
        <FlowCard
          v-for="it in items"
          :key="it.id"
          :class="[it.kind, { busy: it.uploading, inzone: zoneItemIds.has(it.id) || ringMeshes.includes(it) }]"
          :style="{ left: it.x + 'px', top: it.y + 'px', width: it.w + 'px' }"
          bar
          closable
          resizable
          :resize-title="t('x2xFlow.resize')"
          :hold-title="t('x2xFlow.flipToBack')"
          @grip-down="startMaterialDrag($event, it)"
          @resize-down="startItemResize($event, it)"
          @close="removeItem(it.id)"
        >
          <!-- The card names itself where the eye starts. Until 2026-08-28 an
               empty prompt box showed an example sentence as its placeholder,
               and a surface with nothing on it looked like a surface with a
               prompt on it: the start control stayed dark and the box beside it
               appeared to be filled. The example is gone, and the word that
               says what this box IS stands in its place. A box the run itself
               laid down names its station there instead. -->
          <template v-if="cardLabel(it) || it.run" #bar-lead>
            <span v-if="cardLabel(it)" class="asm-type" :class="{ medium: it.kind !== 'text' }">{{
              cardLabel(it)
            }}</span>
            <span v-if="it.run" class="asm-run">#{{ it.run }}</span>
            <!-- A station's box lies there empty until its first words arrive:
                 the seconds say that it is being written. -->
            <span
              v-if="it.station && !it.text && waitingStation === it.station && stationSeconds > 0"
              class="lab-prog"
              >{{ stationSeconds }} s</span
            >
          </template>
          <!-- The marks sit in the card's handle and take no press of their
               own: pressing one picks the card up like the rest of the bar.
               Until 2026-09-26 each stopped the press, and the card could not
               be picked up by them. -->
          <template #bar>
            <span
              v-if="it.failed"
              class="asm-surplus err"
              :data-hint="t('x2xFlow.errImageFailed')"
              :aria-label="t('x2xFlow.errImageFailed')"
              >!</span
            >
            <span
              v-else-if="readMarkIds.has(it.id)"
              class="asm-surplus words"
              :data-hint="t('x2xFlow.readIntoWordsHint')"
              :aria-label="t('x2xFlow.readIntoWordsHint')"
              >Tt</span
            >
            <span
              v-else-if="surplusIds.has(it.id)"
              class="asm-surplus"
              :data-hint="t('x2xFlow.surplusHint')"
              :aria-label="t('x2xFlow.surplusHint')"
              >?</span
            >
          </template>
          <template v-if="it.kind === 'text'">
            <textarea
              v-model="it.text"
              class="asm-ta"
              :style="{ height: it.h + 'px' }"
              @pointerdown.stop="takeCard(it)"
              @focus="takeCard(it)"
              @wheel.stop
            ></textarea>
          </template>
          <!-- The front is as tall as `h`: the player on top, and under it the
               start of the prompt and the hint that the card has a back. A
               sound is born tall enough for that, because a card that is only
               its player has nothing to hold it by (a press on the player is
               no hold). -->
          <div
            v-else-if="it.kind === 'audio'"
            class="asm-sound"
            :style="{ minHeight: it.h + 'px' }"
          >
            <AiSign :src="it.src" at="row" />
            <audio
              class="asm-audio"
              :src="it.src"
              controls
              @dblclick.stop.prevent="openInspect(it)"
            ></audio>
            <p v-if="it.meta?.original || it.meta?.prompt" class="asm-sound-prompt">
              {{ it.meta.original || it.meta.prompt }}
            </p>
            <p class="asm-sound-more">{{ t('x2xFlow.soundMore') }}</p>
          </div>
          <!-- A scene of the 3D window, as it was left. A click opens it there
               again. -->
          <div
            v-else-if="it.scene"
            class="asm-code"
            :data-hint="t('x2xFlow.scene3d.mode')"
            :aria-label="t('x2xFlow.scene3d.mode')"
            @click="openScene3d([it])"
          >
            <img v-if="it.thumb" class="asm-code-shot" :src="it.thumb" draggable="false" alt="" />
            <span v-else class="asm-code-name">3D</span>
          </div>
          <!-- A generated 3D model, live on the card (2026-12-15, until then
               the flat picture the run made of it, which now only stands in
               while the model loads). A drag turns it, a click opens it at
               size. The wheel stays the table's, as on every other card. In
               the zone it stands still: the view it stands in is the picture
               an image model reads (takeMeshPictures). -->
          <model-viewer
            v-else-if="it.kind === '3d'"
            class="asm-mesh"
            :data-mesh="it.id"
            :src="it.src"
            :poster="it.thumb"
            :alt="t('x2xFlow.inspect3d')"
            :auto-rotate="ringMeshes.includes(it) ? null : ''"
            camera-controls
            disable-zoom
            shadow-intensity="1"
            environment-image="neutral"
            interaction-prompt="none"
            touch-action="none"
            :data-hint="t('x2xFlow.inspect3d')"
            @pointerdown="meshPress = { x: $event.clientX, y: $event.clientY }"
            @click="openMesh($event, it)"
          ></model-viewer>
          <template v-else-if="it.kind === 'video'">
            <video
              class="asm-video"
              :src="it.src"
              controls
              @dblclick.stop.prevent="openInspect(it)"
            ></video>
            <AiSign :src="it.src" />
          </template>
          <!-- A source a perspective looked up. The front says what was
               searched for; a click turns it, because the article and the text
               it gave ARE the card — there is no front worth enlarging. -->
          <template v-else-if="it.kind === 'source' && it.source">
            <div
              class="asm-src"
              :style="{ minHeight: it.h + 'px' }"
              :data-hint="t('x2xFlow.sourceInspect')"
              :aria-label="t('x2xFlow.sourceInspect')"
              @click="openInspect(it)"
            >
              <img class="asm-src-logo" :src="wikipediaMark" alt="Wikipedia" draggable="false" />
              <span class="asm-src-term">{{ it.source.term }}</span>
            </div>
          </template>
          <!-- A generated sketch. The front is one still picture of it running,
               or the runtime's name when the canvas gave nothing; a click opens
               it at size, where it can be read, changed and run again. -->
          <template v-else-if="it.kind === 'code'">
            <div
              class="asm-code"
              :data-hint="t('x2xFlow.openSketch')"
              :aria-label="t('x2xFlow.openSketch')"
              @click="openInspect(it)"
            >
              <img v-if="it.thumb" class="asm-code-shot" :src="it.thumb" draggable="false" alt="" />
              <span v-else class="asm-code-name">{{
                it.codeKind === 'tonejs' ? 'Tone.js' : 'p5.js'
              }}</span>
            </div>
          </template>
          <template v-else>
            <img
              class="asm-img"
              :src="it.src"
              draggable="false"
              alt=""
              :data-hint="t('x2xFlow.inspect')"
              :aria-label="t('x2xFlow.inspect')"
              @click="openInspect(it)"
            />
            <AiSign :src="it.src" />
          </template>
          <AiSign v-if="it.kind === '3d' && !it.scene" :src="it.src" />
          <!-- The platform's one back (`MediaCardBack`) in the card's own
               `back` slot, as every other surface carries it: the flow board
               was once the one place where holding a card did nothing, while
               the same back stood in the layer the click opens. A click
               enlarges, a hold shows the back. -->
          <template v-if="backFor(it)" #back="{ flipped }">
            <MediaCardBack
              v-bind="backFor(it)!"
              :active="flipped"
              @toggle-favorite="toggleItemFav(it)"
              @download="downloadItem(it)"
              @print="printItem(it)"
            />
          </template>
        </FlowCard>

        <!-- perspectives: the zone applies them to what it reads, in entry order -->
        <div
          v-for="b in bubbles"
          :key="b.id"
          class="pb"
          :class="{ read: zoneBubbleIds.has(b.id), draws: b.draws }"
          :style="{ left: b.x + 'px', top: b.y + 'px' }"
          :data-hint="b.draws ? b.configName + ': ' + t('presetOverlay.drawsHint') : undefined"
          @pointerdown.stop="startBubbleDrag($event, b)"
          @click.stop="onFixtureClick($event, () => openPerspEdit(b))"
        >
          <!-- One disc, two hosts: the board owns the box and the gesture,
               the disc itself is components/PerspectiveBubble.vue. On the
               surface a perspective is not being looked for, it is lying there
               among others: its name stands read-ready the whole time, not only
               under the pointer. A random perspective wears the die for as long
               as its runs draw, and the name of the stance the last run drew.
               Keyed by that: the disc reads its slot once, when it is made. -->
          <PerspectiveBubble
            :key="b.draws ? 'draws' : 'stands'"
            :preview-id="b.previewId"
            :config-id="b.configId"
            :color="pbColor(b)"
            :name="discName(b)"
            :read="zoneBubbleIds.has(b.id)"
            :openable="false"
            revealed
          >
            <template v-if="b.draws" #default>
              <DiceGlyph light />
            </template>
          </PerspectiveBubble>
          <span
            v-if="zoneBubbleIds.has(b.id) && zoneChain.length > 1"
            class="pb-ord"
            :data-hint="t('x2xFlow.chainOrder', { n: chainIndex(b) })"
            :aria-label="t('x2xFlow.chainOrder', { n: chainIndex(b) })"
            >{{ chainIndex(b) }}</span
          >
          <!-- a perspective that brings an adapter with it ("Cooked Film") wears
               the net at its rim; in the ring under a model that does not
               carry that adapter, the "?" of unused material stands there. -->
          <span
            v-if="bubbleLoraFiles(b).length && zoneBubbleIds.has(b.id) && !bubbleLoraCarried(b)"
            class="asm-surplus pb-net-q"
            :data-hint="bubbleLoraTitle(b) + ' — ' + t('x2xFlow.surplusHint')"
            :aria-label="bubbleLoraTitle(b) + ' — ' + t('x2xFlow.surplusHint')"
            >?</span
          >
          <span
            v-else-if="bubbleLoraFiles(b).length"
            class="pb-net"
            :data-hint="bubbleLoraTitle(b)"
            :aria-label="bubbleLoraTitle(b)"
            ><LoraGlyph
          /></span>
          <button class="pb-del" :data-hint="t('x2xFlow.perspectiveClear')" :aria-label="t('x2xFlow.perspectiveClear')" @pointerdown.stop @click.stop="removeBubble(b.id)">×</button>
        </div>

        <!-- LoRAs: a disc like a perspective, the adapter's picture for a face
             where it has one (`loraPicture`), else the net. What lies in
             the zone is loaded with the image model of the next run — not
             applied one after another like the perspectives, so no chain
             number. A LoRA the run cannot load (another model picked by hand,
             a run that makes no picture) keeps lying there and wears the "?"
             of unused material: the pick holds, nothing is taken away. Its
             disc is greyed and says on hover why; its settings do not open,
             because a strength set there would go into no run. It can still
             be dragged out and removed. -->
        <div
          v-for="l in loraTiles"
          :key="l.id"
          class="pb lora-tile"
          :class="{ unused: loraUnusedIds.has(l.id) }"
          :style="{ left: l.x + 'px', top: l.y + 'px' }"
          @pointerenter="enterSign(loraUnusedSign(l), $event)"
          @pointerleave="leaveSign"
          @pointerdown.stop="closeSign(); startBubbleDrag($event, l)"
          @click.stop="onFixtureClick($event, () => { if (!loraUnusedIds.has(l.id)) openLoraEdit(l) })"
        >
          <PerspectiveBubble
            :src="loraPicture(l)"
            :name="l.name"
            :read="zoneLoraIds.has(l.id)"
            :read-color="LORA_COLOR"
            :openable="false"
            revealed
          >
            <template v-if="!loraPicture(l)" #default>
              <LoraGlyph light />
            </template>
          </PerspectiveBubble>
          <span
            v-if="loraUnusedIds.has(l.id)"
            class="asm-surplus pb-surplus"
            >?</span
          >
          <span
            v-if="l.strength !== 100"
            class="pb-pct"
            :data-hint="t('x2xFlow.loraStrength')"
            :aria-label="t('x2xFlow.loraStrength')"
            >{{ l.strength }} %</span
          >
          <button class="pb-del" :data-hint="t('x2xFlow.loraClear')" :aria-label="t('x2xFlow.loraClear')" @pointerdown.stop @click.stop="removeLoraTile(l.id)">×</button>
        </div>
      </div>

      <!-- the written half of the perspective: opens at its bubble, edits the live text -->
      <div
        v-if="perspEdit"
        class="persp-edit"
        :style="{ left: perspEdit.x + 'px', top: perspEdit.y + 'px', width: perspEdit.w + 'px' }"
        @pointerdown.stop
        @wheel.stop
      >
        <div class="pe-head">
          <input
            v-if="kept.canKeep"
            v-model="perspEditName"
            class="pe-name-input"
            :disabled="perspEditBubble?.draws && !perspEditBubble.drawn"
            :placeholder="t('x2xFlow.perspectiveNamePh')"
            :data-hint="t('x2xFlow.perspectiveNameHint')"
            :aria-label="t('x2xFlow.perspectiveNameHint')"
            @keydown.enter.prevent="keepCurrent"
          />
          <span v-else class="pe-name">{{
            (perspEditBubble && discName(perspEditBubble)) || t('x2xFlow.perspectiveLabel')
          }}</span>
          <button class="pe-close" @click="perspEdit = null">×</button>
        </div>
        <textarea
          ref="perspEditTa"
          v-model="perspEditText"
          class="pe-text"
          :placeholder="t(perspEditBubble?.draws ? 'presetOverlay.drawsHint' : 'x2xFlow.perspectiveWritePh')"
          :data-hint="t('x2xFlow.perspectivesHint')"
          :aria-label="t('x2xFlow.perspectivesHint')"
          @keydown.esc="perspEdit = null"
        ></textarea>
        <!-- Keeping is a gesture, never a side effect of typing: nothing leaves
             this page until somebody says so. Without a session there is no
             place to keep it, and the row is simply not there. -->
        <div v-if="kept.canKeep" class="pe-keep">
          <span class="pe-keep-note">{{ keepNote }}</span>
          <button
            class="pe-keep-btn"
            :disabled="keepBusy || !perspEditText.trim()"
            :data-hint="t('x2xFlow.perspectiveKeepHint')"
            :aria-label="t('x2xFlow.perspectiveKeepHint')"
            @click="keepCurrent"
          >
            {{ perspEditBubble?.promptId ? t('x2xFlow.perspectiveKeepAgain') : t('x2xFlow.perspectiveKeep') }}
          </button>
        </div>
      </div>

      <!-- the strength half of a LoRA: opens at its tile like the written half
           of a perspective. The strength is a percent of the trained strength
           on the axis LoRA Explorer runs on (50–100 %); the
           trigger and the model stand there to be read, nothing of them is
           changed here — the trigger goes in front of the prompt as it was
           trained. -->
      <div
        v-if="loraEdit && loraEditTile"
        class="persp-edit lora-edit"
        :style="{ left: loraEdit.x + 'px', top: loraEdit.y + 'px', width: loraEdit.w + 'px' }"
        @pointerdown.stop
        @wheel.stop
        @keydown.esc="loraEdit = null"
      >
        <div class="pe-head">
          <span class="pe-name">{{ loraEditTile.name }}</span>
          <button class="pe-close" @click="loraEdit = null">×</button>
        </div>
        <div class="le-row le-axis">
          <span class="le-k">{{ t('x2xFlow.loraStrength') }}</span>
          <MarkedSlider
            class="le-slider"
            :model-value="loraEditTile.strength"
            :min="50"
            :max="100"
            :step="1"
            :marks="LORA_MARKS"
            :aria-label="t('x2xFlow.loraStrength')"
            :value-text="`${loraEditTile.strength} %`"
            compact
            @update:model-value="setLoraStrength(loraEditTile, $event)"
          />
        </div>
        <div class="le-row">
          <span class="le-k">{{ t('x2xFlow.loraTrigger') }}</span>
          <span class="le-v">{{ loraEditTile.trigger || '—' }}</span>
        </div>
        <div class="le-row">
          <span class="le-k">{{ t('settings.loras.models') }}</span>
          <span class="le-v">{{ loraModelLabel(loraEditTile) }}</span>
        </div>
      </div>

      <div class="view-tools" @pointerdown.stop>
        <button title="+" @click="zoomBy(1.2)">+</button>
        <button title="−" @click="zoomBy(1 / 1.2)">−</button>
        <button title="1:1" @click="resetView">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7">
            <circle cx="12" cy="12" r="7" />
            <circle cx="12" cy="12" r="1.6" fill="currentColor" />
          </svg>
        </button>
      </div>
    </div>

    <!-- the perspective: a boxless, pulsing constellation you can put anywhere -->
    <button
      ref="perspEl"
      class="persp"
      :style="{ left: glyph.x + 'px', top: glyph.y + 'px' }"
      @pointerenter="enterSign({ text: t('x2xFlow.perspectiveSignHint') }, $event)"
      @pointerleave="leaveSign"
      @pointerdown.stop="grabSign($event, glyph)"
      @click="onGlyphClick"
    >
      <svg viewBox="0 -960 960 960" fill="currentColor" aria-hidden="true">
        <path d="M480-60q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm0-80q17 0 28.5-11.5T520-180q0-17-11.5-28.5T480-220q-17 0-28.5 11.5T440-180q0 17 11.5 28.5T480-140Zm-260-70q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm520 0q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm-520-80q17 0 28.5-11.5T260-330q0-17-11.5-28.5T220-370q-17 0-28.5 11.5T180-330q0 17 11.5 28.5T220-290Zm520 0q17 0 28.5-11.5T780-330q0-17-11.5-28.5T740-370q-17 0-28.5 11.5T700-330q0 17 11.5 28.5T740-290ZM220-510q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm520 0q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm-520-80q17 0 28.5-11.5T260-630q0-17-11.5-28.5T220-670q-17 0-28.5 11.5T180-630q0 17 11.5 28.5T220-590Zm520 0q17 0 28.5-11.5T780-630q0-17-11.5-28.5T740-670q-17 0-28.5 11.5T700-630q0 17 11.5 28.5T740-590Zm-260-70q-50 0-85-35t-35-85q0-50 35-85t85-35q50 0 85 35t35 85q0 50-35 85t-85 35Zm0-80q17 0 28.5-11.5T520-780q0-17-11.5-28.5T480-820q-17 0-28.5 11.5T440-780q0 17 11.5 28.5T480-740Z" />
      </svg>
    </button>

    <!-- bringing material in: the same free fixture as the perspective, one
         step on — it stands where the material is to land, and the three ways
         to bring some bloom around it on a click. It breathes in the same
         faint rhythm as the perspective beside it — one pulse for the pair,
         not one sign calling over the other. -->
    <button
      ref="addEl"
      class="addg"
      :class="{ open: addOpen }"
      :style="{ left: add.x + 'px', top: add.y + 'px' }"
      :data-hint="t('x2xFlow.bringMaterial')"
      :aria-label="t('x2xFlow.bringMaterial')"
      @pointerdown.stop.prevent="startPointDrag($event, add)"
      @click="onAddClick"
    >
      <svg viewBox="0 -960 960 960" fill="currentColor" aria-hidden="true">
        <path d="M440-440H200v-80h240v-240h80v240h240v80H520v240h-80v-240Z" />
      </svg>
    </button>

    <!-- the LoRA sign: the third free fixture, lower left of the plus as the
         perspective stands lower right of it — a pliable net over a rigid
         grid, in its own violet, breathing in the one rhythm of the three. A
         click opens the chooser; the sign is dragged by the same grip as the
         other two. -->
    <button
      ref="loraEl"
      class="lorag"
      :style="{ left: loraFix.x + 'px', top: loraFix.y + 'px' }"
      @pointerenter="enterSign({ head: 'LoRA', text: t('x2xFlow.loraSignHint') }, $event)"
      @pointerleave="leaveSign"
      @pointerdown.stop="grabSign($event, loraFix)"
      @click="onLoraGlyphClick"
    >
      <LoraGlyph />
    </button>

    <!-- What this surface is set to, out of the work: the same free fixture as
         on Together, in the other corner, above the zoom cluster. It holds the
         one action that is not part of the work itself: clearing the canvas. -->
    <SurfaceGear class="fixture-gear" :title="t('x2xFlow.surfaceSettings')">
      <button class="gear-action" @click="clearAsk = true">{{ t('x2xFlow.canvasClear') }}</button>
    </SurfaceGear>

    <!-- the three ways, on an arc around the plus. The arc turns toward the
         free middle of the view, so at the edge where the plus usually rests
         it never opens off the screen. -->
    <div v-if="addOpen" class="addopt" :style="{ left: add.x + 'px', top: add.y + 'px' }">
      <button
        v-for="(o, i) in addOptions"
        :key="o.id"
        class="ao"
        :style="{
          transform: `translate(-50%, -50%) translate(calc(var(--ao-r) * ${o.ux}), calc(var(--ao-r) * ${o.uy}))`,
          '--ao-d': i * 45 + 'ms',
        }"
        :data-hint="o.title"
        :aria-label="o.title"
        @pointerdown.stop
        @click.stop="o.run()"
      >
        <svg viewBox="0 -960 960 960" fill="currentColor" aria-hidden="true">
          <path :d="o.d" />
        </svg>
        <span class="ao-l">{{ o.label }}</span>
      </button>
    </div>

    <!-- Inspect: the piece at its own size, and beside it its back — what made
         it — on the platform's one layer for a medium looked at large. This
         page once drew a layer of its own here, with the back only after a
         550 ms hold; now one click opens both (one click, one view, on every
         surface). A looked-up source has no medium,
         so the Wikipedia mark stands in for one beside its record. -->
    <MediaFullscreen
      :src="inspectedSrc"
      :kind="inspectedKind"
      :code="inspected?.kind === 'code' ? inspected.text || '' : ''"
      :code-kind="inspected?.codeKind || 'p5js'"
      :back="inspectedBack"
      @close="inspected = null"
      @toggle-favorite="toggleInspectedFav"
      @download="downloadInspected"
      @print="printInspected"
    />

    <input ref="fileEl" type="file" accept="image/*" multiple hidden @change="onFilePick" />
    <!-- the document way has its own input: only PDFs reach the scene
         pipeline, and the image picker no longer offers them. -->
    <input ref="docFileEl" type="file" accept=".pdf" hidden @change="onDocFilePick" />

    <!-- The mesh at size: turn it, do not leave the flow for it. -->
    <div v-if="meshOpen" class="sketch-ov" @click.self="meshOpen = false">
      <model-viewer v-if="mediaUrl" :src="mediaUrl" camera-controls auto-rotate class="mesh-view"></model-viewer>
      <AiSign v-if="mediaUrl" :src="mediaUrl" />
      <button class="inspect-x" :title="t('x2xFlow.inspectClose')" @click="meshOpen = false">×</button>
    </div>

    <!-- What the machine wrote, at size: read it, change it, run it again. -->
    <div v-if="codeOpen" class="sketch-ov" @click.self="codeOpen = false">
      <div class="code-box">
        <CodeSandbox :code="outputCode" :kind="codeKind || 'p5js'" />
        <button class="inspect-x" :title="t('x2xFlow.inspectClose')" @click="codeOpen = false">
          &times;
        </button>
      </div>
    </div>

    <!-- Sketching: the same canvas the image input offers, on the board. -->
    <div v-if="sketchOpen" class="sketch-ov" @click.self="sketchOpen = false">
      <div class="sketch-box">
        <SketchCanvas @image-uploaded="onSketchUploaded" @image-removed="sketchOpen = false" />
        <button class="inspect-x" :title="t('x2xFlow.sketchClose')" @click="sketchOpen = false">×</button>
      </div>
    </div>

    <InterceptionPresetOverlay
      :visible="presetOverlayVisible"
      @preset-selected="onPresetSelected"
      @close="presetOverlayVisible = false"
    />

    <Scene3dEditor
      v-if="scene3dOpen"
      :things="scene3dOpen.things"
      :scenes="scene3dOpen.scenes"
      :wanted="scene3dOpen.wanted"
      v-model:list="scene3dList"
      :generator="scene3dGenerator"
      :own-things="scene3dThings"
      :name-of-config="labelForConfig"
      :take-picture="takeScenePicture"
      :render-picture="renderScenePicture"
      :take-film="takeSceneFilm"
      :keep-model="keepScene3dModel"
      :keep-object="keepScene3dObject"
      @shelve="scene3dThings = $event"
      @close="scene3dOpen = null"
    />

    <LoraPickOverlay v-model="loraOverlayVisible" :label-for="loraModelName" @pick="onLoraPicked" />

    <!-- The question stands over the surface, not in the gear (see the registry). -->
    <SurfaceConfirm
      v-if="clearAsk"
      :text="t('x2xFlow.canvasClearConfirm')"
      :yes="t('x2xFlow.canvasClearConfirmYes')"
      :cancel="t('common.cancel')"
      @confirm="clearCanvas"
      @cancel="clearAsk = false"
    />

    <!-- The document intake speaks here: a refused PDF, a second upload of one
         already analysed, an analysis that broke off, a service that did not
         answer. The ref IS that channel — without it the four speak() calls in
         the intake are no-ops, as they were from the move onto this page
         (UCD-124) until 2026-09-28. -->
    <PlatformVoice ref="platformVoice" :anchors="voiceAnchors" />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, nextTick, onMounted, onBeforeUnmount, shallowRef, markRaw } from 'vue'
import { useI18n } from 'vue-i18n'
import AiSign from '@/components/AiSign.vue'
import FlowCard from '@/components/FlowCard.vue'
import FlowRunPanel from '@/components/FlowRunPanel.vue'
import FlowBubbles, { type FlowBubble } from '@/components/FlowBubbles.vue'
import FlowParams from '@/components/FlowParams.vue'
import InfoCard from '@/components/InfoCard.vue'
import InfoCardFacts from '@/components/InfoCardFacts.vue'
import type { ChipInfo } from '@/components/ChipSelect.vue'
import { useInfoCard } from '@/composables/useInfoCard'
import { useOutputCards } from '@/composables/useOutputCards'
import { configuredModel, placeRoleId } from '@/composables/useModelRegister'
import MediumGlyph from '@/components/MediumGlyph.vue'
import InterceptionPresetOverlay from '@/components/InterceptionPresetOverlay.vue'
import PerspectiveBubble from '@/components/PerspectiveBubble.vue'
import LoraGlyph from '@/components/LoraGlyph.vue'
import DiceGlyph from '@/components/DiceGlyph.vue'
import { kindOf, rowsOf, sentOf, type ChoiceName, type ChoiceValue, type Chosen, type SentChoices } from '@/lib/runChoices'
import { drawnFrom, drawnName, type DrawnStance } from '@/lib/drawnStance'
import { INTERCEPTION_PRESETS, type InterceptionPreset } from '@/types/canvas'
import SurfaceGear from '@/components/SurfaceGear.vue'
import SurfaceConfirm from '@/components/SurfaceConfirm.vue'
import LoraPickOverlay from '@/components/LoraPickOverlay.vue'
import MarkedSlider, { type SliderMark } from '@/components/MarkedSlider.vue'
import SketchCanvas from '@/components/SketchCanvas.vue'
import CodeSandbox from '@/components/CodeSandbox.vue'
import MediaFullscreen from '@/components/MediaFullscreen.vue'
import MediaCardBack from '@/components/MediaCardBack.vue'
import type { MediaBack } from '@/components/mediaBack'
import PlatformVoice, { type VoiceAnchor } from '@/components/PlatformVoice.vue'
import '@google/model-viewer'
import {
  useGenerationStream,
  safetyBlockMessageKey,
  safetyBlockOf,
  classifyError,
  busyCauseKey,
  ssePayload,
  waitParts,
  durationLabel as durationWords,
  queueWaitLabel as queueWaitWords,
  type BusyNote,
  type GenerationErrorType,
  type SafetyBlock,
} from '@/composables/useGenerationStream'
import { useDeviceId } from '@/composables/useDeviceId'
import { useFlowBoardStore } from '@/composables/useFlowBoardStore'
import { useHold } from '@/composables/useHold'
import { READING_FRAMES, isReadingFrame } from '@/data/readingFrames'
import { RASTER_IMAGE_MODEL_SINGLE_DEFAULT } from '@/data/rasterImageModels'
import { p5jsFrame, SKETCH_FRAME_MESSAGE } from '@/lib/sketchFrame'
import { modelLine as sharedModelLine } from '@/lib/modelPlace'
import { useSafetyEventStore } from '@/stores/safetyEvent'
import { useFavoritesStore, type FavoriteItem } from '@/stores/favorites'
import { useModelAvailability } from '@/composables/useModelAvailability'
import { isAbortError, postStreamedRun, RunAbortedError, serverSentence } from '@/services/directRun'
import { apiPost, reportRefusal } from '@/composables/useLabRun'
import { useCurrentSession } from '@/composables/useCurrentSession'
import { usePageContextStore } from '@/stores/pageContext'
import { useKeptPerspectivesStore, keptColor } from '@/stores/keptPerspectives'
import { useLoraStore, loraPicture, LORA_COLOR, type LoraAdapter } from '@/stores/loras'
import { useConfigSelectionStore } from '@/stores/configSelection'
import { useLabAuthStore } from '@/stores/labAuth'
import type { PageContext } from '@/composables/usePageContext'
import { useFlowStage, type FlowRect } from '@/composables/useFlowStage'
import { useMediumInference, MEDIA, type MediumId } from '@/composables/useMediumInference'
import {
  useAssemblageBoard,
  AUDIO_CARD_H,
  type AsmItem,
  type AsmKind,
} from '@/composables/useAssemblageBoard'
import { downloadBlob, downloadMedia, mediaExtension, mediaFileName, runStem, unmarkedName } from '@/lib/downloadMedia'
import { printMedia } from '@/lib/printMedia'
// The minimal geometry the shared drag/resize engine reads and writes. The
// board's own items satisfy it; a scene strip card declares it (see BoardSceneStrip).
import type { BoardItem } from '@/composables/usePanZoom'
import { restingPlaces, JOG } from '@/composables/flowRestLayout'
import { findFreeSpot, type Rect, type Disc } from '@/composables/useFreeSpot'
import {
  resolveRoute,
  mediumFromZone,
  settleMedium,
  ROUTE_LABELS,
  IMAGE_INPUT_ROUTES,
  imageInputRoute,
  pictureReadingLabel,
} from '@/composables/useMaterialRouting'
import { classifyMusicRoles } from '@/composables/useTextRoles'
import {
  laysSoundUnderVideo,
  planComposition,
  type ComposeOp,
  type ComposeRole,
} from '@/composables/useCompositionRouting'
import {
  useMaterialIntake,
  uploadCheckedImage,
  uploadCheckedImageFromUrl,
  runPicturePath,
  wordStages,
  type QuickSafetyResult,
} from '@/composables/useMaterialIntake'
import {
  uploadSceneDocument,
  sceneBlockKey,
  fetchSceneJob,
  fetchSceneDocument,
  emptySceneDocument,
  documentText,
  type SceneDocument,
  type SceneJobState,
} from '@/composables/useSceneIntake'
import SceneStrip from '@/components/SceneStrip.vue'
import { layerPiece } from '@/lib/layerPiece'
import type { KeptModel, KeptScene, TableThing } from '@/components/Scene3dEditor.vue'
import { keepFilm, keepScene, renderScene, type KeptFile, type SceneFilm, type SeenScene } from '@/services/scene3dFiles'
import type { OwnThing } from '@/lib/scene3dFavorites'
import type { KeptEntry, ListedObject } from '@/composables/useScene3dWanted'
import { wordFeed, type WordFeed } from '@/composables/useWordFeed'
// Imported, not referenced by path: the backend serves dist root files from a
// fixed allow-list of names, so anything else there answers with index.html.
// Through the bundler it lands under /assets/, which is served.
import wikipediaMark from '@/assets/wikipedia-logo-64px.png'

import { drawSeed, STANDARD_SEED } from '@/composables/useSeedAutomatic'
import { signOf } from '@/composables/useMediaDisclosure'
import { markBlob } from '@/composables/useMediaMarking'
import { meshView, pictureOfMesh } from '@/lib/meshPicture'
import { suspectSignIn } from '@/lib/signInLapse'
const { t, locale } = useI18n()
const deviceId = useDeviceId()
const platformVoice = ref<InstanceType<typeof PlatformVoice> | null>(null)
const safetyStore = useSafetyEventStore()
const favStore = useFavoritesStore()
const { updateSession, clearSession } = useCurrentSession()

// Documents: a PDF the plus brings in is summarised; the cards stand on the
// board like every other thing worked on here, and a run reads them.
// The document space hangs on the canvas session (deviceId), the summaries stay
// stored past its end, and nothing reaches Tier-O.
interface BoardSceneStrip extends BoardItem {
  /**
   * The summarised document — or, while the worker is still on it, the stand-in
   * that carries the picked file's name and no summary, so the strip shows its
   * head alone under the busy dimming.
   */
  doc: SceneDocument
  /** The analysis is still running (see `intakeSceneDocument`). */
  uploading?: boolean
  /**
   * The analysis job the card stands behind, from the upload to the settled
   * document: kept with the board, so a return to the page follows it on
   * (`restoreSceneStrips`).
   */
  job?: { id: string; docId: string }
  /**
   * The session space the document was analysed in, where it is not this
   * page's (`deviceId`): a card kept with the board from another day reads its
   * document from there.
   */
  journalId?: string
  /** What the job reported last (`sceneStatus` reads it). */
  jobState?: SceneJobState
  /** The step the card names (`sceneStep`) and since when, for its seconds. */
  step?: string
  stepSince?: number
}
/** What a strip card measures when it lands. The corner sizes it from there. */
const SCENE_STRIP_W = 340
const SCENE_STRIP_H = 260
/** A strip's identity on the BOARD; the document's own id lives in `doc.docId`. */
let sceneSeq = 0
// A deep ref, like the board's own items: the drag and the corner write x/y/w/h
// on the strip itself, and a shallow ref shows neither.
const sceneStrips = ref<BoardSceneStrip[]>([])
const fileEl = ref<HTMLInputElement | null>(null)
const docFileEl = ref<HTMLInputElement | null>(null)
const pageContextStore = usePageContextStore()
// Who is looking: a failure the person at the surface cannot answer is passed
// on by a participant and read as a state by whoever runs the room.
const auth = useLabAuthStore()

// ---------- Platform voice: where a sentence about this page may dock ----------
// Only screen-fixed elements: the three flow nodes sit in .map-wrap and the
// perspective glyph in .canvas, so a docked sentence always lands in view.
// Nothing inside .world is used - the board pans and zooms away under it.
const voiceAnchors: VoiceAnchor[] = [
  // Preparation node: the medium glyphs and the resolved model
  { id: 'create', selector: '.nd.mix', words: ['eingabe', 'input', 'ausgangsmaterial', 'medium', 'medien'] },
  // Generation node: the run with its stations, safety state and progress
  { id: 'gen', selector: '.nd.op', words: ['transform', 'verwandl', 'verwandel', 'umwandl', 'generier', 'generat'] },
  // Output node: the denoising preview, then the finished medium
  { id: 'output', selector: '.nd.out', words: ['ergebnis', 'result', 'ausgabe', 'output'] },
  // The perspective glyph on the board (opens the preset overlay)
  { id: 'perspective', selector: '.persp', words: ['perspektive', 'perspective', 'blickwinkel'] },
  // The plus on the board: the three ways to bring material in
  {
    id: 'bring',
    selector: '.addg',
    words: ['hinzufügen', 'material', 'skizze', 'sketch', 'hochladen', 'upload'],
  },
]

type NodeId = 'create' | 'gen' | 'output'

// Three uniform nodes: what you bring, what turns it, what comes back.
// Stage 3 (check + translation) is not a station of its own — it folds into
// generation, where its state surfaces on the run's card.
const W = 1060
const H = 150
// The preparation node carries more instruments (the six media glyphs and the
// resolved model name) than generation or output, which show one glyph or
// one image — it alone gets extra width. The glyph row is sized in rem/vw and
// does NOT ride the stage scale, so the node has to be wide enough to hold it
// at the largest --flow-glyph-medium: 6 glyphs + 5 gaps of 0.34em is 7.7em,
// ~262px at the 2.125rem cap, against 300 world px = ~283 screen px at the
// design width. Margins and inter-node gaps stay equal (110 throughout) inside
// the same world width (W), so nothing else on the stage changes size.
const RMAP: Record<NodeId, FlowRect> = {
  create: { x: 110, y: 20, w: 300, h: 110 },
  gen: { x: 520, y: 20, w: 160, h: 110 },
  output: { x: 790, y: 20, w: 160, h: 110 },
}
const EDGES: [NodeId, NodeId][] = [
  ['create', 'gen'],
  ['gen', 'output'],
]

const { mapEl, cw, ch, rect, rectStyle, line, isCompact } = useFlowStage(W, H)

/**
 * The stage measures itself continuously while the map's height transitions
 * (on mount, and whenever it recedes), so every node rect moves frame by frame.
 * The generation node's pull must not animate THAT — it would drag behind the
 * layout and slide in from nowhere on load. It animates only once the stage
 * has held still for a moment.
 */
const stageSettled = ref(false)
let settleTimer: ReturnType<typeof setTimeout> | null = null
watch(
  [cw, ch],
  () => {
    stageSettled.value = false
    if (settleTimer) clearTimeout(settleTimer)
    settleTimer = setTimeout(() => {
      stageSettled.value = true
    }, 220)
  },
  { immediate: true }
)
onBeforeUnmount(() => {
  if (settleTimer) clearTimeout(settleTimer)
})

const edgeLines = computed(() =>
  EDGES.map(([a, b]) => ({
    p: line(RMAP[a], RMAP[b]),
    on: activeTarget.value === b,
  }))
)

// --- Assemblage board: the material, floating straight on the viewport ---
const canvasEl = ref<HTMLElement | null>(null)

const {
  zoom,
  pan,
  items,
  worldStyle,
  addText,
  addSource,
  addCode,
  addImage,
  addMedia,
  addMesh,
  removeItem,
  setItems,
  zoomBy,
  resetView: resetViewBase,
  startPan,
  startItemDrag,
  startItemResize,
  startCardResize,
  onWheelZoom,
  combinedText,
  imageItems,
  audioItems,
  videoItems,
  imagePaths,
  uploadsPending,
  uploadsFailed,
} = useAssemblageBoard()

/**
 * The piece under inspection: the medium at full size and, beside it, its
 * back. One click opens both. Formerly a click opened the medium alone and
 * only a 550 ms hold brought the back; the first click already zooms, so a
 * second one could never reach the object. That split is gone with the
 * page's own layer, and the platform's layer shows both at once.
 */
const inspected = ref<AsmItem | null>(null)
function openInspect(it: AsmItem) {
  inspected.value = it
}
/** Where the press on a 3D card began: the click that ends a turn opens nothing. */
let meshPress = { x: 0, y: 0 }
function openMesh(e: MouseEvent, it: AsmItem) {
  if (Math.hypot(e.clientX - meshPress.x, e.clientY - meshPress.y) <= 8) openInspect(it)
}
/** What the layer is handed: a looked-up source has no file, so its mark stands in. */
const inspectedSrc = computed(() => {
  const it = inspected.value
  if (!it) return null
  if (it.kind === 'source') return wikipediaMark
  return it.src || null
})
const inspectedKind = computed<'image' | 'video' | 'audio' | 'code' | '3d'>(() => {
  const k = inspected.value?.kind
  return k === 'video' || k === 'audio' || k === 'code' || k === '3d' ? k : 'image'
})
const sketchOpen = ref(false)
const meshOpen = ref(false)
/**
 * Two output configs hand back JavaScript instead of a file — p5.js draws, and
 * Tone.js plays. Until today the only surface that could run it was the text
 * page; it moved into CodeSandbox and opens from here.
 */
const codeOpen = ref(false)
const outputCode = ref('')
/** Fixed when the code arrives, not read off the current choice: the medium may
    well have been changed again while the piece was standing there. */
const codeKind = ref<'p5js' | 'tonejs' | ''>('')
const meshThumb = ref('')

// --- Action zone: a place on the board; what lies in it is what the run reads ---
// Only what lies in the zone goes into a run; an empty zone reads nothing, and
// material outside it lies ready until someone puts it in (UCD-489, 2026-11-23;
// until then an empty zone read the whole board).
// The zone lives in world coordinates, so membership is a fact of the
// arrangement and survives pan and zoom. Perspectives obey the same law:
// the bubble lying in the zone is the one that is read.
const ZONE_R_MIN = 140
const ZONE_R_MAX = 520
const zone = reactive({ x: 640, y: 270, r: 240 })
const zoneGlow = ref(false)

const zoneStyle = computed(() => ({
  left: zone.x - zone.r + 'px',
  top: zone.y - zone.r + 'px',
  width: zone.r * 2 + 'px',
  height: zone.r * 2 + 'px',
}))

const zoneItemIds = computed<Set<string>>(() => {
  const s = new Set<string>()
  for (const it of items.value) {
    // A source is evidence, not material: no run reads it. Counted here it would
    // make the circle hold (`zoneArmed`) with nothing in it a run could read. A
    // sketch is the same case for the same reason: no pipeline reads runnable
    // code. Nor does one read a 3D model; a run reads the picture of it
    // (picturedMeshes).
    if (it.kind === 'source' || it.kind === 'code' || it.kind === '3d') continue
    const dx = it.x + it.w / 2 - zone.x
    const dy = it.y + it.h / 2 - zone.y
    if (dx * dx + dy * dy <= zone.r * zone.r) s.add(it.id)
  }
  return s
})

/** The 3D models and scenes in the ring. The 3D studio takes them as they are
 *  (components/Scene3dEditor.vue); a run reads the picture of a
 *  model, where an image model was picked by hand (picturedMeshes). */
const ringMeshes = computed(() => items.value.filter((it) => {
  if (it.kind !== '3d' || !(it.src || it.scene)) return false
  const dx = it.x + it.w / 2 - zone.x
  const dy = it.y + it.h / 2 - zone.y
  return dx * dx + dy * dy <= zone.r * zone.r
}))
/** What lies in the ring and can stand in the 3D studio: the 3D models and
 *  scenes, and the pictures and videos, each on a sheet (lib/scene3dSheets.ts).
 *  A picture on its way up, or one that was refused, has no file to open. */
const ringThings = computed(() => items.value.filter((it) =>
  ringMeshes.value.includes(it) ||
  ((it.kind === 'image' || it.kind === 'video') &&
    zoneItemIds.value.has(it.id) && !!it.src && !it.uploading && !it.failed)))

/** The document cards in the ring, by the same measure as the cards above. */
const zoneStripIds = computed<Set<string>>(() => {
  const s = new Set<string>()
  for (const d of sceneStrips.value) {
    // Everything withheld, nothing to read: the case of the source above. A card
    // still being summarised counts, because a run has to wait for it.
    if (!d.uploading && !documentText(d.doc)) continue
    const dx = d.x + d.w / 2 - zone.x
    const dy = d.y + d.h / 2 - zone.y
    if (dx * dx + dy * dy <= zone.r * zone.r) s.add(d.id)
  }
  return s
})
/** Anything material in the ring, a document included. */
const zoneArmed = computed(
  () =>
    zoneItemIds.value.size > 0 ||
    zoneStripIds.value.size > 0 ||
    picturedMeshes.value.length > 0 ||
    (toStudio.value && ringMeshes.value.length > 0)
)

/**
 * The circle is the entire reading: every kind, only what lies inside. An empty
 * circle reads nothing; there is no fallback onto the table. Placing a piece in
 * the circle is the gesture that makes it material for the next run, whether a
 * hand brought it or a run let it fall.
 */
function effectiveOf(list: AsmItem[]): AsmItem[] {
  return list.filter((i) => zoneItemIds.value.has(i.id))
}
const effTextItems = computed(() =>
  effectiveOf(items.value.filter((i) => i.kind === 'text' && !!i.text && !!i.text.trim()))
)
/** The document cards this run reads: those in the ring, none with an empty ring. */
const effDocStrips = computed(() => sceneStrips.value.filter((s) => zoneStripIds.value.has(s.id)))
const effDocTexts = computed(() => effDocStrips.value.map((s) => documentText(s.doc)).filter(Boolean))
/** What is written in the ring. The medium is read from this alone (`inferenceText`). */
const effWrittenText = computed(() => effTextItems.value.map((i) => i.text!.trim()).join('\n\n'))
/** What the run reads: the written words first, so that an instruction stands before its material. */
const effCombinedText = computed(() =>
  [effWrittenText.value, ...effDocTexts.value].filter(Boolean).join('\n\n')
)
/**
 * The picture taken of a 3D model in the ring, under the card's id, with the
 * view it was taken in (meshView). Not kept with the board: after a reload the
 * viewer opens on its first view and the picture is taken anew.
 */
const meshPictures = ref<Record<string, { view: string; src: string; path: string; imageId: string }>>({})
/**
 * The 3D models in the ring as the pictures a run reads. With the medium image
 * or an image model picked by hand, a model lying there is meant as the picture
 * the image is made from (2026-12-18), as if a screenshot of it lay there.
 * `path` is there once a press has taken the picture (takeMeshPictures).
 * Without the pick a 3D model in the ring goes into no run.
 */
const picturedMeshes = computed<AsmItem[]>(() =>
  manualMedium.value !== 'image'
    ? []
    : ringMeshes.value
        .filter((it) => !!it.src)
        .map((it) => ({ ...it, kind: 'image' as const, runId: undefined, ...meshPictures.value[it.id] }))
)
const effImageItems = computed(() => [...effectiveOf(imageItems.value), ...picturedMeshes.value])
const effAudioItems = computed(() => effectiveOf(audioItems.value))
const effVideoItems = computed(() => effectiveOf(videoItems.value))
/**
 * The furthest station whose OWN box lies in the ring. A run started on one of
 * them takes the chain up from there: an interception is adapted for the chosen
 * medium, an adaption goes straight to the check and the translation. What is
 * READ stays what the ring says it is — the box only decides where the chain
 * picks up.
 */
const zoneStation = computed<'interception' | 'adaption' | null>(() => {
  if (effTextItems.value.some((i) => i.station === 'adaption')) return 'adaption'
  if (effTextItems.value.some((i) => i.station === 'interception')) return 'interception'
  return null
})
/**
 * The station a press takes the chain up from. A document in the run is new
 * words: they go through the whole chain, checks included, and the box is no
 * evidence of them.
 */
const zoneResume = computed(() => (effDocTexts.value.length ? null : zoneStation.value))
/** Where THIS run picked up, frozen when it started. */
const runResume = ref<'interception' | 'adaption' | null>(null)
// A document still being summarised counts too, unless this run does not read
// documents at all (`docsPassedOver`).
const effUploadsPending = computed(
  () =>
    effImageItems.value.some((i) => i.uploading) ||
    (!docsPassedOver.value && effDocStrips.value.some((s) => s.uploading))
)
const effUploadsFailed = computed(() => effImageItems.value.some((i) => i.failed))

// Zone drag: the same screen→world conversion as an item drag.
let zdX = 0
let zdY = 0
function onZoneMove(e: PointerEvent) {
  zone.x += (e.clientX - zdX) / zoom.value
  zone.y += (e.clientY - zdY) / zoom.value
  zdX = e.clientX
  zdY = e.clientY
}
function endZoneDrag() {
  window.removeEventListener('pointermove', onZoneMove)
  window.removeEventListener('pointerup', endZoneDrag)
}
function startZoneDrag(e: PointerEvent) {
  zdX = e.clientX
  zdY = e.clientY
  window.addEventListener('pointermove', onZoneMove)
  window.addEventListener('pointerup', endZoneDrag)
}
function onZoneResize(e: PointerEvent) {
  const p = dropPoint(e)
  if (!p) return
  zone.r = Math.round(Math.min(ZONE_R_MAX, Math.max(ZONE_R_MIN, Math.hypot(p.x - zone.x, p.y - zone.y))))
}
function endZoneResize() {
  window.removeEventListener('pointermove', onZoneResize)
  window.removeEventListener('pointerup', endZoneResize)
}
function startZoneResize(e: PointerEvent) {
  onZoneResize(e)
  window.addEventListener('pointermove', onZoneResize)
  window.addEventListener('pointerup', endZoneResize)
}

/** While material is in hand, the zone shows itself as the place to put it. */
function startMaterialDrag(e: PointerEvent, it: AsmItem) {
  zoneGlow.value = true
  window.addEventListener(
    'pointerup',
    (up) => {
      zoneGlow.value = false
      if (overMap(up)) intoZone(it, it.w, it.h)
    },
    { once: true }
  )
  startItemDrag(e, it)
}
/**
 * Released over the band of the three nodes. People new to the page carry
 * material and perspectives up there, to where the run is drawn; nothing up
 * there takes anything, and what was let go lay half under the band. What a
 * run uses lies in the zone, so that is where such a release puts it.
 */
function overMap(e: MouseEvent): boolean {
  const r = mapEl.value?.getBoundingClientRect()
  return !!r && e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom
}
let zoneGlowOff: ReturnType<typeof setTimeout> | undefined
function intoZone(obj: { x: number; y: number }, w: number, h: number) {
  // Around the centre, each one a step further round and out, so that several
  // carried up one after the other do not lie on top of each other.
  const n = zoneItemIds.value.size + zoneBubbleIds.value.size
  const d = n ? Math.min(zone.r * 0.55, 24 + n * 14) : 0
  obj.x = Math.round(zone.x - w / 2 + Math.cos(n * 2.4) * d)
  obj.y = Math.round(zone.y - h / 2 + Math.sin(n * 2.4) * d)
  zoneGlow.value = true
  clearTimeout(zoneGlowOff)
  zoneGlowOff = setTimeout(() => (zoneGlow.value = false), 900)
}
function onDragLeave(e: DragEvent) {
  const el = canvasEl.value
  if (el && e.relatedTarget && el.contains(e.relatedTarget as Node)) return
  zoneGlow.value = false
}

/**
 * A finished artifact falls onto the table next to the zone — visible material,
 * dormant until placed in. Successive falls fan out so nothing stacks.
 */
let fallSeq = 0
const fallenSrcs = new Set<string>()
/**
 * The record each finished run laid down with its piece, by run. A piece dragged
 * back out of the result box onto the board is the same piece and carries the
 * same record; without it the back of that card stood empty, with no words on it.
 */
const runRecords = new Map<string, AsmItem['meta']>()
function fallPoint(w: number, h: number): { x: number; y: number } {
  const i = fallSeq
  fallSeq += 1
  return {
    x: zone.x + zone.r + 40 + (i % 3) * 28,
    y: belowBand(zone.y - h / 2 + ((i % 5) - 2) * 34),
  }
}

/**
 * The highest a card the run lays down may lie, in world coordinates: under the
 * band of the three boxes, which is drawn over the canvas and takes every press
 * on its reserved rectangle. Both places below were measured from the zone
 * alone, so with the zone standing near the band a run laid its boxes under it
 * (2026-12-08): the bar of the interception box lay behind the boxes, it could
 * not be picked up, and the press selected the words of the band instead.
 * The band counts at its tallest: while a run goes, the middle box is pulled
 * out into the run's panel (`GEN_WIDE`), which reaches further down than the
 * other two, and that is exactly when the run lays its boxes. The same 16 the
 * plus keeps to the band (`landFromPlus`).
 */
function belowBand(y: number): number {
  const m = mapEl.value
  const c = canvasEl.value
  if (!m || !c) return y
  const mr = m.getBoundingClientRect()
  const wide = rect(GEN_WIDE)
  const bottom = Math.max(mr.bottom, mr.top + wide.top + wide.height) - c.getBoundingClientRect().top
  return Math.max(y, (bottom - pan.y) / zoom.value + 16)
}

/**
 * Where a run's own boxes go. The pile above is right for pictures and wrong
 * for text: 34px apart, two boxes of 240 are one box with a shadow, and the
 * interception and the adaption of a run have to be readable next to each
 * other. They take a column instead -- under each other as long as the board
 * shows room for the next one, then the column beside it.
 */
let stationSlot = 0
function stationPoint(w: number, h: number): { x: number; y: number } {
  const gap = 16
  const top = belowBand(zone.y - zone.r)
  const el = canvasEl.value
  // How far down the board actually reaches, in world coordinates: the stage is
  // panned and zoomed under these boxes, so the window's own height says
  // nothing about the room there is here.
  const bottom = el ? (el.clientHeight - pan.y) / zoom.value : top + 2 * (h + gap)
  const rows = Math.max(1, Math.floor((bottom - top) / (h + gap)))
  const i = stationSlot % (rows * 3)
  stationSlot += 1
  return {
    x: zone.x + zone.r + 40 + Math.floor(i / rows) * (w + gap),
    y: top + (i % rows) * (h + gap),
  }
}

/**
 * The end of a station's box. An empty one is litter and goes. One with words
 * in it stays as material -- unless `keepText` is off, which is for the two
 * cases where the words may not lie on the table: a run the page has let go
 * of, and a reading the check refused.
 */
function closeStationCard(it: AsmItem | null, keepText = true) {
  if (!it) return
  if (keepText && (it.text || '').trim()) return
  removeItem(it.id)
}

/**
 * Every box still being written into, by the id of the box. A run that is let
 * go of puts the pen down through here, and a hand reaching for a box takes
 * the rest of the text at once rather than racing the queue.
 */
const cardFeeds = new Map<string, WordFeed>()

/** A station's box, written into one word every 50 ms (useWordFeed). */
function feedInto(card: AsmItem): WordFeed {
  cardFeeds.get(card.id)?.stop()
  const f = wordFeed((text) => {
    card.text = text
  })
  const forget = () => {
    if (cardFeeds.get(card.id) === wrapped) cardFeeds.delete(card.id)
  }
  const wrapped: WordFeed = {
    push: (t) => f.push(t),
    finish: (t) => f.finish(t).then(forget),
    flush: () => {
      f.flush()
      forget()
    },
    stop: () => {
      f.stop()
      forget()
    },
  }
  cardFeeds.set(card.id, wrapped)
  return wrapped
}

// Leaving the page puts every pen down: an interval left running writes into a
// board that is no longer on screen. A box still being written is cut off by
// that as by a stop, and is forgotten the same way (see stopRunHere).
onBeforeUnmount(() => {
  if (memoryBoxCut()) lastChain.value = null
  for (const feed of [...cardFeeds.values()]) feed.stop()
})

/**
 * Somebody has reached for this box. Whatever is still queued goes in now:
 * a queue writing over a text that is being edited would take the edit back
 * word by word.
 */
function takeCard(it: AsmItem) {
  cardFeeds.get(it.id)?.flush()
}

/** What a card says it is, in its bar, before the dots: a text box its role,
 *  every other card its medium, in the word the medium glyphs use. A looked-up
 *  source is no medium and shows its own mark. */
function cardLabel(it: AsmItem): string {
  if (it.kind === 'source') return ''
  if (it.kind !== 'text') return mediumLabel(it.kind === 'audio' ? 'sound' : it.kind)
  // A box that was laid down for a reason says the reason.
  if (it.title) return it.title
  if (it.station === 'interception') return t('x2xFlow.runInterception')
  if (it.station === 'adaption') return t('x2xFlow.runAdaption')
  return t('x2xFlow.promptCardLabel')
}
function fallMedia(
  kind: 'audio' | 'video',
  src: string,
  runId: string,
  meta?: AsmItem['meta'],
  at?: { x: number; y: number } | null
) {
  // A drop is a deliberate gesture: it may repeat material; only self-falling
  // artifacts dedupe.
  if (!at && fallenSrcs.has(src)) return
  fallenSrcs.add(src)
  const size = kind === 'audio' ? { w: 260, h: AUDIO_CARD_H } : { w: 280, h: 170 }
  const p = at ? { x: at.x - size.w / 2, y: at.y - size.h / 2 } : fallPoint(size.w, size.h)
  const it = addMedia(kind, src, runId, p.x, p.y)
  // Which run made it, on the artifact as on the two boxes of words before it:
  // three pictures side by side say nothing about which run each came out of.
  if (!at) it.run = runOrdinal.value
  const record = meta ?? runRecords.get(runId)
  if (record) it.meta = record
}
/**
 * An image artifact is re-uploaded so it carries the server path i2x reads.
 *
 * Every picture is checked where it comes in, by the upload: one BROUGHT here
 * (`at` is the point it was let go at) like the run's own output falling onto
 * its own table (`at` null). The upload knows a recorded picture by its address
 * and its bytes and hands on the verdict it got at the result, so a fall asks
 * no model again. The fall does not release a held medium/model pick: only a
 * user upload does.
 */
async function fallImage(
  runId: string,
  url: string,
  meta?: AsmItem['meta'],
  at?: { x: number; y: number } | null
): Promise<string> {
  if (!at && fallenSrcs.has(url)) return ''
  fallenSrcs.add(url)
  const p = at ? { x: at.x - 95, y: at.y - 75 } : fallPoint(190, 150)
  const it = addImage(url, p.x, p.y)
  it.runId = runId
  if (!at) it.run = runOrdinal.value
  if (meta) it.meta = meta
  it.uploading = true
  try {
    // Checked on the way in, whatever made it, at this table's level. A
    // favourite or a picture handed over from another surface carries the level
    // of the session that made it, which need not be this one. The run's own
    // output carries the pass it got at the result, and the upload hands that
    // on. The drop path took the fall's exemption from the check until
    // 2026-09-04; the fall itself was exempt until 2026-10-31.
    const { up, safety } = await uploadCheckedImageFromUrl(url, `${runId}.png`)
    if (!up || !safety.safe) {
      // The url goes back out of the dedupe: a refusal is not a fall that has
      // happened, and the same picture must be able to arrive again.
      fallenSrcs.delete(url)
      removeItem(it.id)
      safetyStore.reportBlock(safety.block, {
        vlmDescription: safety.vlmDescription,
        operational: safety.operational,
      })
      return ''
    }
    if (safety.vlmDescription) safetyStore.reportAnalysis(safety.vlmDescription, true)
    it.imageId = up.imageId
    it.path = up.path
    it.src = up.servedUrl
    it.uploading = false
    // The path the pipelines read — and what a run that is going to READ its
    // own picture goes on with, instead of asking the table what lies there.
    return up.path
  } catch {
    it.uploading = false
    it.failed = true
    return ''
  }
}

/**
 * A generated sketch falls onto the table like every other artifact: dormant
 * material with its provenance on the back. What the card shows is one still
 * picture of the sketch running — see captureSketchFrame; until it arrives, or
 * when the canvas gives nothing, the card carries the runtime's name.
 */
/**
 * A 3D model falls onto the table like every other finished piece, or is laid
 * where it was dropped. The card carries the model's address and the picture the
 * run made of it; a model has nothing a run could read, so it is no material.
 */
function fallMesh(
  src: string,
  thumb: string,
  runId: string,
  meta?: AsmItem['meta'],
  at?: { x: number; y: number } | null
) {
  if (!at && fallenSrcs.has(src)) return
  fallenSrcs.add(src)
  const p = at ? { x: at.x - 140, y: at.y - 140 } : fallPoint(280, 280)
  const it = addMesh(src, thumb, runId, p.x, p.y)
  if (!at) it.run = runOrdinal.value
  const record = meta ?? runRecords.get(runId)
  if (record) it.meta = record
}

function fallCode(
  code: string,
  kind: 'p5js' | 'tonejs',
  runId: string,
  meta?: AsmItem['meta'],
  at?: { x: number; y: number } | null
) {
  // Same dedupe as the other falls, keyed on the run — a sketch has no url.
  // A drop is a deliberate gesture and repeats freely, as with fallMedia.
  const key = 'code:' + runId
  if (!at && fallenSrcs.has(key)) return
  fallenSrcs.add(key)
  const p = at ? { x: at.x - 120, y: at.y - 100 } : fallPoint(240, 200)
  const it = addCode(code, kind, runId, p.x, p.y)
  if (!at) it.run = runOrdinal.value
  if (meta) it.meta = meta
  if (kind === 'p5js') captureSketchFrame(it.id, code)
}

/** Frames waiting to hand their picture back: item id -> frame and its deadline. */
const capturing = new Map<string, { frame: HTMLIFrameElement; timer: number }>()

function endCapture(id: string) {
  const c = capturing.get(id)
  if (!c) return
  capturing.delete(id)
  window.clearTimeout(c.timer)
  c.frame.remove()
}

/**
 * One still picture of the sketch. A frame is built off-screen, given a moment
 * to draw, and taken down again — what it draws never appears anywhere. Nothing
 * depends on it: a sketch that draws nothing readable simply leaves the card
 * with the runtime's name on it.
 */
function captureSketchFrame(itemId: string, code: string) {
  const html = p5jsFrame(code, itemId)
  if (!html) return
  const frame = document.createElement('iframe')
  frame.setAttribute('sandbox', 'allow-scripts')
  frame.setAttribute('aria-hidden', 'true')
  frame.setAttribute('tabindex', '-1')
  frame.style.cssText =
    'position:fixed;left:-10000px;top:0;width:520px;height:520px;border:0;opacity:0;pointer-events:none'
  // The frame is torn down whether or not it ever answers.
  const timer = window.setTimeout(() => endCapture(itemId), 9000)
  capturing.set(itemId, { frame, timer })
  frame.srcdoc = html
  document.body.appendChild(frame)
}

/**
 * The picture the card actually keeps: 240 px wide, JPEG. The frame hands up a
 * full-size PNG, which is far too heavy for the board's session storage — the
 * whole board would stop surviving a reload to carry one screenshot.
 */
function shrinkFrame(png: string): Promise<{ url: string; h: number; flat: boolean }> {
  const nothing = { url: '', h: 0, flat: true }
  return new Promise((resolve) => {
    const img = new Image()
    img.onload = () => {
      const w = 240
      const h = Math.max(1, Math.round((img.naturalHeight / img.naturalWidth) * w))
      const cv = document.createElement('canvas')
      cv.width = w
      cv.height = h
      const ctx = cv.getContext('2d')
      if (!ctx) return resolve(nothing)
      ctx.drawImage(img, 0, 0, w, h)
      resolve({ url: cv.toDataURL('image/jpeg', 0.72), h, flat: isFlat(ctx, w, h) })
    }
    img.onerror = () => resolve(nothing)
    img.src = png
  })
}

/**
 * One colour and nothing else — the canvas of a sketch that has not started
 * drawing yet (p5 comes from a CDN, so the first moments are usually blank).
 * Told apart from a real picture by pixels, not by file size: a sketch may
 * legitimately draw on black, and a blank canvas may be any colour at all.
 */
function isFlat(ctx: CanvasRenderingContext2D, w: number, h: number): boolean {
  let d: Uint8ClampedArray
  try {
    d = ctx.getImageData(0, 0, w, h).data
  } catch {
    return false
  }
  const lo = [255, 255, 255]
  const hi = [0, 0, 0]
  for (let i = 0; i < d.length; i += 16) {
    for (let c = 0; c < 3; c++) {
      const v = d[i + c]!
      if (v < lo[c]!) lo[c] = v
      if (v > hi[c]!) hi[c] = v
    }
  }
  return hi[0]! - lo[0]! < 12 && hi[1]! - lo[1]! < 12 && hi[2]! - lo[2]! < 12
}

async function onSketchFrame(e: MessageEvent) {
  const d = e.data as { kind?: string; id?: string; png?: string } | null
  if (!d || d.kind !== SKETCH_FRAME_MESSAGE || typeof d.id !== 'string') return
  // The frame runs sandboxed, so its origin is the string 'null' and cannot be
  // checked. What can be checked is that this page asked for exactly this
  // picture, and that what came back is a PNG data url — which is inert.
  if (!capturing.has(d.id)) return
  const png = typeof d.png === 'string' ? d.png : ''
  if (!png.startsWith('data:image/png;base64,')) return
  const small = await shrinkFrame(png)
  // Nothing on it yet: keep the frame alive and wait for a later moment. An
  // empty square on the card is worse than the runtime's name.
  if (!small.url || small.flat) return
  endCapture(d.id)
  const it = items.value.find((i) => i.id === d.id)
  if (!it) return
  it.thumb = small.url
  it.h = small.h
}

onMounted(() => {
  window.addEventListener('message', onSketchFrame)
  window.addEventListener('pointerdown', clearDragMoved, true)
})
onBeforeUnmount(() => {
  window.removeEventListener('message', onSketchFrame)
  window.removeEventListener('pointerdown', onAddAway, true)
  window.removeEventListener('keydown', onAddKey)
  window.removeEventListener('pointerdown', clearDragMoved, true)
  Array.from(capturing.keys()).forEach(endCapture)
})

/** The three ways material reaches this surface, drawn as Material Symbols. */
const D_TEXT =
  'm40-200 210-560h100l210 560h-96l-51-143H187l-51 143H40Zm176-224h168l-82-232h-4l-82 232Zm504 104v-120H600v-80h120v-120h80v120h120v80H800v120h-80Z'
const D_IMAGE =
  'M200-120q-33 0-56.5-23.5T120-200v-560q0-33 23.5-56.5T200-840h320v80H200v560h560v-320h80v320q0 33-23.5 56.5T760-120H200Zm40-160h480L570-480 450-320l-90-120-120 160Zm440-320v-80h-80v-80h80v-80h80v80h80v80h-80v80h-80Z'
const D_SKETCH =
  'M200-200h57l391-391-57-57-391 391v57Zm-80 80v-170l528-527q12-11 26.5-17t30.5-6q16 0 31 6t26 18l55 56q12 11 17.5 26t5.5 30q0 16-5.5 30.5T817-647L290-120H120Zm640-584-56-56 56 56Zm-141 85-28-29 57 57-29-28Z'
// The document way (UCD-124): one PDF sign of its own — the text icon
// doubled would read as "A+" again. Material Symbols picture_as_pdf.
const D_PDF =
  'M720-360v-80h80q17 0 28.5 11.5T840-400q0 17-11.5 28.5T800-360h-80Zm-240-40h60q33 0 56.5-23.5T620-480v-80q0-33-23.5-56.5T540-640h-120v240h60v-40Zm0-100h60v80h-60v-80Zm-260-60h40v-60h60v160h40v-200h-60q-17 0-28.5 11.5T220-600v100q0 17 11.5 28.5t28.5 11.5ZM240-80q-33 0-56.5-23.5T160-160v-640q0-33 23.5-56.5T240-880h320l240 240v480q0 33-23.5 56.5T720-80H240Zm280-520v-200H240v640h480v-440H520ZM240-800v200-200 640-640Z'

/**
 * The plus: a free fixture in SCREEN space, like the perspective glyph, and
 * dragged by the same `startPointDrag`. Where it stands is where the material
 * lands — that is the whole reason it left the node box.
 */
const addEl = ref<HTMLElement | null>(null)
const perspEl = ref<HTMLElement | null>(null)
const loraEl = ref<HTMLElement | null>(null)
const add = reactive({ x: 28, y: 200 })
/** The LoRA sign, the third free fixture (screen space, like the other two). */
const loraFix = reactive({ x: 28, y: 300 })
const addOpen = ref(false)
/** Set when the sketch overlay is opened from the plus: its image lands as the plus's material does. */
let sketchFromPlus = false

/**
 * Where the working surface begins: under the map band. The band is painted
 * OVER the canvas, so this is the line above which nothing the plus opens can
 * be seen. Measured, because the band's height follows the viewport.
 */
const surfaceTop = ref(0)

/** Once a fixture has been moved by hand, its place is the hand's, not ours. */
let fixturesMoved = false
/**
 * The view's first framing (`frameBelowMap`) lays the signs once more, and the
 * prompt box of a fresh surface for the first time: the box lies in world
 * coordinates, and those hold only once the view has come to rest. A later
 * framing, by "1:1", does neither.
 */
let framed = false

/**
 * The prompt box a fresh surface starts with keeps to its resting place with
 * the signs as long as it lies where it was laid, as large as it was laid,
 * and the view has neither moved nor zoomed since (`laid` holds all of that).
 * Whatever a hand does to the box or to the view ends it, and so does its
 * removal.
 */
let restCard: { id: string; laid: string | null } | null = null

/**
 * The plus rests on the left of the working surface, just under the band —
 * the corner material comes in at. Measured on the same frame as the view
 * offset, and retried while the band is still without height.
 */
function measureSurface(): boolean {
  const m = mapEl.value
  const c = canvasEl.value
  if (!m || !c || m.clientHeight <= 0) return false
  surfaceTop.value = Math.round(m.getBoundingClientRect().bottom - c.getBoundingClientRect().top)
  return true
}

/**
 * The jitter the three free fixtures are laid out with. Drawn once, when the
 * view is built, and read on every measurement after that: the three keep the
 * place they were given while the window is resized, instead of hopping. Every
 * page draws a new one — the three signs lie loosely, never twice in quite the
 * same spot.
 */
const drift = {
  addX: Math.random(),
  addY: Math.random(),
  glyphX: Math.random(),
  glyphY: Math.random(),
  loraX: Math.random(),
  loraY: Math.random(),
}

/**
 * Where the three free fixtures rest while nobody has moved them, and the
 * prompt box of a fresh surface with them: under the left end of the band,
 * the signs as a triangle with the plus on top, the LoRA sign lower left of it
 * and the perspective sign lower right, the prompt box under the three. The
 * places are fractions of the width and height of the create box
 * (`restingPlaces`), so the arrangement holds at every viewport, only scaled;
 * `flowRestLayout.spec.ts` shows for every window width that none of the four
 * comes near another.
 *
 * Each sign is jogged a little by the draw above: loose, never twice in quite
 * the same spot, but never far from where it belongs. The test counts the jog
 * in.
 */
function placeFixtures() {
  const m = mapEl.value
  const c = canvasEl.value
  if (!m || !c || !cw.value || !ch.value || !measureSurface()) return
  const mr = m.getBoundingClientRect()
  const cr = c.getBoundingClientRect()
  const s = addEl.value?.offsetWidth || 76
  const g = perspEl.value?.offsetWidth || 56
  const n = loraEl.value?.offsetWidth || 56
  const node = rect(RMAP.create)
  const rest = restingPlaces({
    left: mr.left - cr.left + node.left,
    bottom: mr.top - cr.top + node.top + node.height,
    width: node.width,
    height: node.height,
  })
  const clampX = (v: number, w: number) => Math.round(Math.min(Math.max(v, 8), cr.width - w - 8))
  const clampY = (v: number, h: number) =>
    Math.round(Math.min(Math.max(v, surfaceTop.value + 8), cr.height - h - 8))
  const jog = (d: number, u: number) => (d - 0.5) * 2 * JOG * u
  add.x = clampX(rest.plus.x - s / 2 + jog(drift.addX, s), s)
  add.y = clampY(rest.plus.y - s / 2 + jog(drift.addY, s), s)
  glyph.x = clampX(rest.perspective.x - g / 2 + jog(drift.glyphX, g), g)
  glyph.y = clampY(rest.perspective.y - g / 2 + jog(drift.glyphY, g), g)
  loraFix.x = clampX(rest.lora.x - n / 2 + jog(drift.loraX, n), n)
  loraFix.y = clampY(rest.lora.y - n / 2 + jog(drift.loraY, n), n)
  if (framed) layRestCard(rest.promptBox)
}

/**
 * The prompt box of a fresh surface onto its resting place (`restCard`): the
 * place is its upper left corner in the view, its width and the height of its
 * text field, and the card is laid in world coordinates.
 */
function layRestCard(at: { x: number; y: number; w: number; h: number }) {
  if (!restCard) return
  const id = restCard.id
  const it = items.value.find((i) => i.id === id)
  const state = () => (it ? [it.x, it.y, it.w, it.h, pan.x, pan.y, zoom.value].join() : '')
  if (!it || (restCard.laid !== null && restCard.laid !== state())) {
    restCard = null
    return
  }
  it.x = Math.round((at.x - pan.x) / zoom.value)
  it.y = Math.round((at.y - pan.y) / zoom.value)
  it.w = Math.round(at.w / zoom.value)
  it.h = Math.round(at.h / zoom.value)
  restCard.laid = state()
}

/**
 * Source cards are placed by the machine, not by the user. A board holding
 * nothing else is an empty board and still needs something to write in. That
 * box is laid on its resting place once the view has come to rest
 * (`layRestCard`), and so is a box kept from an earlier visit, where the board
 * holds nothing but it and nothing is written in it. The resting place lies
 * outside the zone (`flowRestLayout`), so what is written in the box goes into
 * a run once the box is carried into the zone.
 */
function standRestCard(seed: string) {
  const material = items.value.filter((i) => i.kind !== 'source')
  const only = material.length === 1 ? material[0] : undefined
  if (!material.length) {
    const it = addText(60, 50)
    it.text = seed
    restCard = { id: it.id, laid: null }
  } else if (only?.kind === 'text' && !(only.text ?? '').trim()) {
    restCard = { id: only.id, laid: null }
  }
}

// The stage measures itself into cw/ch, so this is also what a resize runs
// through. The surface line is taken every time — the landing point and the
// arc read it — while the fixtures themselves are only re-homed as long as no
// hand has moved them.
function reHome() {
  if (fixturesMoved) {
    measureSurface()
    return
  }
  placeFixtures()
}
watch([cw, ch], reHome, { immediate: true })

// The band's own width is capped, so a wider window leaves cw/ch untouched
// while the band — centred in the view — slides sideways out from under the
// fixtures. The canvas does change with the window, so it carries the re-home.
let surfaceRO: ResizeObserver | null = null
onMounted(() => {
  // The register and the presets' metadata, so a restored tile and a
  // perspective that brings an adapter can name its model before the chooser
  // was ever opened.
  void loraStore.load()
  if (configStore.availableConfigs.length === 0) void configStore.loadConfigs()
  if (!canvasEl.value) return
  surfaceRO = new ResizeObserver(reHome)
  surfaceRO.observe(canvasEl.value)
})
onBeforeUnmount(() => surfaceRO?.disconnect())

/**
 * The landing point of what the plus brings in (`landFromPlus`), in world
 * coordinates: just under the plus,
 * and pulled in from the edges by half a card so it arrives whole on the
 * surface — the plus rests in the head row, and a card placed straight at it
 * would hang behind the band or out of the view. Half a card on screen grows
 * with the zoom, which is why the world size is scaled here.
 */
function addLandPoint(): { x: number; y: number } | null {
  const b = addEl.value?.getBoundingClientRect()
  const el = canvasEl.value
  if (!b || !el) return null
  const cr = el.getBoundingClientRect()
  const hw = 130 * zoom.value
  const hh = 80 * zoom.value
  const inset = (v: number, lo: number, hi: number) => (hi > lo ? Math.min(Math.max(v, lo), hi) : v)
  const sx = inset(b.left + b.width / 2 - cr.left, hw + 12, el.clientWidth - hw - 12)
  // Under the sign, not on it: a card whose middle sat where the plus stands
  // would bury it, and the next click would land on the card instead.
  const sy = inset(
    b.bottom - cr.top + 24 + hh,
    surfaceTop.value + hh + 12,
    el.clientHeight - footerClear() - hh - 12
  )
  return dropPoint({ clientX: cr.left + sx, clientY: cr.top + sy })
}

/**
 * FlowCard's bar (18 px) and its frame (1 px above and below): what a card
 * stands taller than its `h`, and the step by which material brought onto a
 * full surface is cascaded, so that each card's bar stays readable under the
 * next.
 */
const CARD_BAR = 20

/**
 * Where a card the plus brings in lands: on the free place nearest to the
 * landing point (`findFreeSpot` with `near`), anywhere on the visible surface
 * between the band and the footer. Free means clear of every card, tile, sign
 * and control, and of the ring as the circle it is drawn as: material lying in
 * it would change what the next run reads. Only where nothing on that surface
 * is free does the card lie on the landing point itself, shifted down and to
 * the right past the cards already lying there, as far as the surface and the
 * ring allow; past that it lies where it covers the least. A card counts
 * there twice, from the board and as drawn, a sign or control once, so a new
 * card lies over a sign sooner than over a card. A reach of two card widths
 * found nothing free on an iPad in landscape and laid the first card over the
 * prompt box.
 * The cards count as the board holds them and, once drawn, as they stand: an
 * image is as tall as its picture.
 */
// `BoardItem`, not `AsmItem`: what this needs is a place and a size, and a
// scene strip card is placed by it too.
function landFromPlus(it: BoardItem) {
  const p = addLandPoint()
  const el = canvasEl.value
  if (!p || !el) return
  const z = zoom.value
  const cr = el.getBoundingClientRect()
  const occupied: (Rect | Disc)[] = [{ x: zone.x, y: zone.y, r: zone.r }]
  for (const o of items.value) if (o !== it) occupied.push({ x: o.x, y: o.y, w: o.w, h: o.h + CARD_BAR })
  // Strips too, drawn or not: the re-read after a duplicate upload lands
  // several in one go, before any of them stands in the DOM, and each would
  // take the place of the one before.
  for (const o of sceneStrips.value) if (o !== it) occupied.push({ x: o.x, y: o.y, w: o.w, h: o.h + CARD_BAR })
  const drawn = (el.parentElement ?? el).querySelectorAll<HTMLElement>(
    '.world > .asm-item, .world > .pb, .addg, .persp, .lorag, .view-tools, .fixture-gear'
  )
  for (const n of drawn) {
    const b = n.getBoundingClientRect()
    if (!b.width || !b.height) continue
    occupied.push({
      x: (b.left - cr.left - pan.x) / z,
      y: (b.top - cr.top - pan.y) / z,
      w: b.width / z,
      h: b.height / z,
    })
  }
  const top = surfaceTop.value
  const view = {
    x: -pan.x / z,
    y: (top - pan.y) / z,
    w: el.clientWidth / z,
    h: (el.clientHeight - footerClear() - top) / z,
  }
  const h = it.h + CARD_BAR
  const gap = 16
  const s = findFreeSpot(view, occupied, it.w, h, {
    gap,
    step: 8,
    near: { x: p.x - it.w / 2, y: p.y - h / 2 },
    cascade: CARD_BAR,
  })
  it.x = Math.round(s.x)
  it.y = Math.round(s.y)
}

const addOptions = computed(() => {
  const el = canvasEl.value
  // Toward the middle of the free SURFACE, not of the whole view: the band at
  // the top is drawn over the canvas, so an arc that opened into it would be
  // covered by the boxes. At the very center any direction is as good as
  // another, and atan2(0, 0) settles on "to the right".
  const h = el ? el.clientHeight : 0
  const half = (addEl.value?.offsetWidth ?? 56) / 2
  // From the head row the arc opens straight down onto the free surface: aiming
  // at its middle would swing the upper option sideways into the perspective
  // sign standing right beside the plus. Anywhere else it turns toward the
  // middle of the surface, so it never opens off an edge.
  const a0 =
    add.y + half < surfaceTop.value
      ? Math.PI / 2
      : Math.atan2(
          surfaceTop.value + (h - surfaceTop.value) / 2 - (add.y + half),
          (el ? el.clientWidth / 2 : 0) - (add.x + half)
        )
  const three = [
    { id: 'text', d: D_TEXT, label: t('x2xFlow.bringText'), title: t('x2xFlow.addText'), run: bringText },
    { id: 'image', d: D_IMAGE, label: t('x2xFlow.bringImage'), title: t('x2xFlow.addImage'), run: bringImage },
    { id: 'sketch', d: D_SKETCH, label: t('x2xFlow.bringSketch'), title: t('x2xFlow.addSketch'), run: bringSketch },
    { id: 'document', d: D_PDF, label: t('x2xFlow.bringDocument'), title: t('x2xFlow.addDocument'), run: bringDocument },
  ]
  // 0.68 rad apart, not the half-circle a wider fan would draw: from the head
  // row the outer two have to come down clear of the boxes beside the plus,
  // and at this ring they still stand a good 60 px apart.
  return three.map((o, i) => {
    const a = a0 + (i - 1) * 0.68
    return { ...o, ux: Math.cos(a).toFixed(3), uy: Math.sin(a).toFixed(3) }
  })
})

/**
 * A click that ended a drag is not a click — the same guard as the glyph. A
 * keyboard press (`detail === 0`) never had a drag to end, and must not be
 * caught by a flag some earlier gesture left standing.
 */
function onAddClick(e: MouseEvent) {
  if (e.detail > 0 && dragMoved) return
  addOpen.value = !addOpen.value
}

function bringText() {
  addOpen.value = false
  const n = items.value.length
  landFromPlus(addText(60 + n * 18, 50 + n * 18))
}

function bringImage() {
  addOpen.value = false
  // A picked image lands as a text does: `placePicked` on the intake adapter.
  pickImage()
}

function bringSketch() {
  addOpen.value = false
  sketchFromPlus = true
  sketchOpen.value = true
}

function bringDocument() {
  addOpen.value = false
  // The document way carries its own input (accept=".pdf"); the image picker
  // no longer lists PDFs, so every pick here is a scene document.
  docFileEl.value?.click()
}

/** A document picked from the document way: every pick is a scene document. */
function onDocFilePick(e: Event) {
  const input = e.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = ''
  const pdf = files.find((f) => f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf'))
  if (pdf) void intakeSceneDocument(pdf)
}
/**
 * A PDF the plus brings in goes to the summary job. The canvas session
 * (deviceId) is the journal id: the document space hangs on it. The summary is
 * written in the language of the surface.
 *
 * The CARD STANDS ON THE BOARD FROM THE PICK ONWARDS, busy, the way a picture
 * does while it uploads: the analysis is a queued worker job and takes minutes,
 * and until 2026-09-28 those minutes had nothing on the surface at all: no card,
 * no mark, and a page-level `sceneBusy` flag written twice and read by nobody.
 * The card's own `uploading` is that state now, one per document, and it is gone.
 * What does not arrive takes its card with it again, and the voice says why.
 */
async function intakeSceneDocument(file: File) {
  const jid = deviceId
  if (!jid) return

  const pending = addSceneStrip(emptySceneDocument(file.name), true)
  // The upload request checks the file's name at the intake, which can ask
  // the classifier: the card waits from here on.
  pending.step = 'resonaScene.progressUpload'
  pending.stepSince = Date.now()
  try {
    const outcome = await uploadSceneDocument(file, jid, String(locale.value))
    if (outcome.status === 'rejected') {
      removeSceneStrip(pending.id)
      platformVoice.value?.speak(t(`resonaScene.rej.${outcome.reasonKey}`))
      return
    }
    if (outcome.status === 'refused') {
      removeSceneStrip(pending.id)
      platformVoice.value?.speak(t(sceneBlockKey(outcome.block)))
      return
    }
    if (outcome.status === 'duplicate') {
      await takeKnownDocument(pending, outcome.docId, outcome.jobId)
      return
    }
    pending.job = { id: outcome.jobId, docId: outcome.docId }
    await followSceneStrip(pending)
  } catch (e) {
    removeSceneStrip(pending.id)
    console.error('[X2X] Scene document intake failed:', e)
    platformVoice.value?.speak(t('resonaScene.unavailable'))
  }
}

/**
 * The platform knows this file. The card that stands for the upload becomes the
 * document's card at once, with no analysis. A card already standing for the
 * document stays and the new one goes; it reads the document again, because the
 * upload checked the summary anew and may have stored less, or the file's
 * summary in another language. A summary this session is still running is
 * followed on. Without a document (a file known only to the library) the card
 * goes, and the voice says why.
 */
async function takeKnownDocument(pending: BoardSceneStrip, docId: string, jobId?: string) {
  const standing = sceneStrips.value.find(
    (s) => s.id !== pending.id && !!docId && (s.doc.docId === docId || s.job?.docId === docId)
  )
  if (standing) {
    removeSceneStrip(pending.id)
    if (standing.job) return
    const held = await fetchSceneDocument(deviceId!, docId).catch(() => null)
    if (!sceneStrips.value.some((s) => s.id === standing.id)) return
    if (held) {
      // Read from this page's space, where the upload has just put it.
      standing.journalId = undefined
      settleSceneStrip(standing, held)
      platformVoice.value?.speak(t('resonaScene.duplicate'))
    } else {
      removeSceneStrip(standing.id)
      platformVoice.value?.speak(t('resonaScene.unavailable'))
    }
    return
  }
  if (jobId) {
    pending.job = { id: jobId, docId }
    await followSceneStrip(pending)
    return
  }
  const doc = docId ? await fetchSceneDocument(deviceId!, docId).catch(() => null) : null
  // Closed during the wait: no card is left to speak of.
  if (!sceneStrips.value.some((s) => s.id === pending.id)) return
  if (!doc) {
    removeSceneStrip(pending.id)
    platformVoice.value?.speak(t(docId ? 'resonaScene.unavailable' : 'resonaScene.inLibrary'))
    return
  }
  settleSceneStrip(pending, doc)
  platformVoice.value?.speak(t('resonaScene.duplicate'))
}

/**
 * Follow the card's analysis job to its end: the card settles into the
 * document, or goes, and the voice says why: the intake refused the
 * document, or the analysis did not complete.
 * Polling is the jobs route's own contract, and it has no deadline: the card
 * once waited ten minutes and then went while the worker went on (2026-09-28).
 * A poll that does not come through is asked again; a job the server no
 * longer knows ends the
 * wait (`gone`). Leaving the page, closing the card, or clearing the board
 * ends the following and leaves the job running.
 */
async function followSceneStrip(strip: BoardSceneStrip) {
  const job = strip.job
  if (!job) return
  const stopped = () =>
    sceneDisposed || strip.job !== job || !sceneStrips.value.some(s => s.id === strip.id)
  for (;;) {
    if (stopped()) return
    try {
      const state = await fetchSceneJob(job.id)
      if (stopped()) return
      strip.jobState = state
      const step = sceneStep(strip)
      if (step && step !== strip.step) {
        // The server measures how long the step has run: a card that comes
        // back to the page, or follows a job another upload started, counts
        // from the step's start.
        strip.step = step
        strip.stepSince = Date.now() - (state.stepSeconds ?? 0) * 1000
      }
      if (state.state === 'done') {
        const doc = await fetchSceneDocument(strip.journalId || deviceId!, job.docId)
        if (stopped()) return
        if (doc) {
          settleSceneStrip(strip, doc)
        } else {
          // The summary stands, and this session may not read it: the level
          // tightened while the job ran. The file coming in again is checked at it.
          removeSceneStrip(strip.id)
          platformVoice.value?.speak(t('resonaScene.unavailable'))
        }
        return
      }
      if (state.state === 'blocked') {
        refuseSceneStrip(strip, state.block)
        return
      }
      if (state.state === 'error' || state.state === 'cancelled' || state.state === 'gone') {
        failSceneStrip(strip)
        return
      }
    } catch {
      // Asked again below.
    }
    await new Promise(r => setTimeout(r, 2500))
  }
}

/** The analysis ended without a document: the card goes, and the voice says so. */
function failSceneStrip(strip: BoardSceneStrip) {
  removeSceneStrip(strip.id)
  platformVoice.value?.speak(t('resonaScene.analysisFailed'))
}

/** The intake refused the document: the card goes, and the voice says why. */
function refuseSceneStrip(strip: BoardSceneStrip, block?: SafetyBlock) {
  removeSceneStrip(strip.id)
  platformVoice.value?.speak(t(block ? sceneBlockKey(block) : 'resonaScene.rej.generic'))
}

/**
 * The step a running job reports (`message` in scene_ingest_service, set by
 * the worker and, inside the condensation, by knowledge_processing's
 * `on_step`), and the word the card says for it. The wait for the GPU slot
 * stands before the text recognition and is said as it; the safety check
 * comes twice, at the intake and over the finished summary.
 */
const SCENE_STEP_LABEL: Record<string, string> = {
  'gpu-wait': 'resonaScene.progressReading',
  docling: 'resonaScene.progressReading',
  intake: 'resonaScene.progressCheck',
  summary: 'resonaScene.progressSummary',
  profile: 'resonaScene.progressProfile',
  review: 'resonaScene.progressReview',
  correction: 'resonaScene.progressCorrection',
  check: 'resonaScene.progressCheck',
}

/**
 * The key of the step a busy card stands at, '' where it names none. A job
 * that has ended keeps the step it ended on while its document is fetched;
 * a card that came back to the page names nothing until the job answers.
 */
function sceneStep(s: BoardSceneStrip): string {
  const j = s.jobState
  if (!j) return s.step ?? ''
  if (j.state === 'queued') return 'resonaScene.progressQueued'
  if (j.state === 'running') return SCENE_STEP_LABEL[j.message ?? ''] ?? 'resonaScene.progressReading'
  return s.step ?? ''
}

/**
 * The line under a busy card's title: where its summary stands. The upload
 * comes first, then the queue behind another document (the worker takes one
 * at a time), then the text recognition and each step of the condensation
 * by its name. The parts are counted only where the library cut a long
 * document into several; a document under 120,000 characters is one, and
 * until 2026-11-29 its five minutes stood on "Section 0 of 1" and "1 of 1".
 */
function sceneStatus(s: BoardSceneStrip): string {
  if (!s.uploading) return ''
  const step = sceneStep(s)
  if (!step) return ''
  const p = s.jobState?.progress
  if (step === 'resonaScene.progressSummary' && p && p.unitsTotal > 1) {
    return t('resonaScene.progressSummaryParts', { done: p.unitsDone, total: p.unitsTotal })
  }
  return t(step)
}

/**
 * While the card waits, the ring turns behind the step's name and the
 * step's seconds count (the card keeps its own clock), as at a waiting
 * station of the run (`waitingStation`, FlowRunPanel). It waits from the
 * upload on, whose request checks the file's name and can ask the
 * classifier, until the job ends; a job that has ended is fetched, not
 * waited on.
 */
function sceneWaiting(s: BoardSceneStrip): boolean {
  if (!s.uploading) return false
  const j = s.jobState
  return j ? j.state === 'queued' || j.state === 'running' : !!s.step
}

/** The follow loops end with the page (`followSceneStrip`); the jobs do not. */
let sceneDisposed = false
onBeforeUnmount(() => {
  sceneDisposed = true
})

/** A strip as the kept board holds it (`boardRecord`). */
interface SavedSceneStrip {
  docId?: string
  title?: string
  job?: { id: string; docId: string }
  /** The session space the document was analysed in (`BoardSceneStrip.journalId`). */
  journalId?: string
  x: number
  y: number
  w: number
  h: number
}
/**
 * Strips whose document could not be read when the board was laid (the
 * network, a server error): kept with the board as they were kept
 * (`boardRecord`), and read again on the next visit.
 */
let unreadStrips: SavedSceneStrip[] = []

/**
 * The strips the kept board holds, back where they stood: an analysed
 * document is read again from the session space it was analysed in, a
 * running analysis stands busy again and is followed on. A document that
 * space no longer holds stays away; one that could not be read now stays with
 * the board (`unreadStrips`). Until 2026-09-28 a strip left the board
 * with the page and came back only with a second upload of the same file;
 * until 2026-12-08 a document of another day stayed away as well.
 */
async function restoreSceneStrips(saved: SavedSceneStrip[]) {
  const jid = deviceId
  unreadStrips = []
  if (!saved.length) return
  if (!jid) {
    unreadStrips = saved
    return
  }
  // Read in parallel and stood up together, in the order they were kept.
  const docs = await Promise.all(
    saved.map(async (s) => {
      if (s.job?.id || !s.docId) return null
      try {
        return await fetchSceneDocument(s.journalId || jid, s.docId)
      } catch {
        return undefined
      }
    })
  )
  if (sceneDisposed) return
  unreadStrips = saved.filter((_s, i) => docs[i] === undefined)
  const following: BoardSceneStrip[] = []
  saved.forEach((s, i) => {
    const place = { x: Number(s.x) || 60, y: Number(s.y) || 60, w: Number(s.w) || SCENE_STRIP_W, h: Number(s.h) || SCENE_STRIP_H }
    const away = typeof s.journalId === 'string' && s.journalId !== jid ? s.journalId : undefined
    if (s.job?.id && s.job.docId) {
      const strip = standSceneStrip(emptySceneDocument(String(s.title || '')), place)
      strip.uploading = true
      strip.job = { id: String(s.job.id), docId: String(s.job.docId) }
      strip.journalId = away
      following.push(strip)
    } else {
      const doc = docs[i]
      if (doc && !sceneStrips.value.some(o => o.doc.docId === doc.docId)) standSceneStrip(doc, place).journalId = away
    }
  })
  for (const strip of following) void followSceneStrip(strip)
}

/**
 * Stand a strip on the board: on the free place nearest the plus, like every
 * other card the plus brings in (`landFromPlus`).
 */
function addSceneStrip(doc: SceneDocument, uploading = false): BoardSceneStrip {
  const live = standSceneStrip(doc, { x: 60, y: 60, w: SCENE_STRIP_W, h: SCENE_STRIP_H })
  live.uploading = uploading
  // After it is in the list and before it is drawn: the placement reads the
  // cards standing on the board, and this one is not one of them yet.
  landFromPlus(live)
  return live
}

/**
 * Put a strip into the board's list at a given place and hand back the card
 * as the list holds it: a write on the object it was built from triggers no
 * render, so the settled document and the end of `uploading` stayed unseen
 * and the card stayed busy.
 */
function standSceneStrip(
  doc: SceneDocument,
  place: { x: number; y: number; w: number; h: number }
): BoardSceneStrip {
  sceneSeq += 1
  const strip: BoardSceneStrip = { id: `scene-${sceneSeq}`, doc, ...place }
  sceneStrips.value = [...sceneStrips.value, strip]
  return sceneStrips.value[sceneStrips.value.length - 1]!
}

/**
 * The summarised document takes over the card its analysis stood behind — same
 * card, same place, now with its summary and no longer busy. A document stands
 * on the table once, so a card of the same document goes, and this one takes its
 * place, because the ring goes by place: two uploads of one file can follow one
 * job, and the same file in another language replaces the summary the older card
 * shows.
 */
function settleSceneStrip(strip: BoardSceneStrip, doc: SceneDocument) {
  strip.doc = doc
  strip.uploading = false
  strip.job = undefined
  strip.jobState = undefined
  const older = sceneStrips.value.find((s) => s.id !== strip.id && s.doc.docId === doc.docId)
  if (older) Object.assign(strip, { x: older.x, y: older.y, w: older.w, h: older.h })
  sceneStrips.value = sceneStrips.value.filter((s) => s.id === strip.id || s.doc.docId !== doc.docId)
}

/** Take a whole strip off the board. The document space keeps it. */
function removeSceneStrip(id: string) {
  sceneStrips.value = sceneStrips.value.filter(s => s.id !== id)
}

/**
 * A section of a document goes into a new text card on the canvas — the flow's
 * own prompt instrument. A run reads the document's profile; a section reaches
 * a run this way.
 */
function carryScenePrompt(text: string) {
  const n = items.value.length
  const it = addText(60 + n * 18, 50 + n * 18)
  it.text = text
  // Where a text from the plus lands (`bringText`): at a fixed place it lay
  // under whatever stood there, the strip it came from included.
  landFromPlus(it)
}


/**
 * Capture, not bubble: two dozen fixtures on this board stop `pointerdown`
 * before it reaches the window (cards, bubbles, the run panel, the zoom
 * controls). Listening on the way down is the only way a click on any of them
 * closes the arc instead of leaving it lying open over the board.
 */
function onAddAway(e: PointerEvent) {
  if ((e.target as HTMLElement | null)?.closest('.addg, .addopt')) return
  addOpen.value = false
}
/**
 * `dragMoved` guards the click at the END of a drag, so it stays set until the
 * next gesture begins. Cleared here, in capture, so that the next gesture
 * really is the next one: a fixture that was dragged used to keep swallowing
 * the first click on anything whose handler stops propagation (the x on a
 * perspective, for one).
 */
function clearDragMoved() {
  dragMoved = false
}
function onAddKey(e: KeyboardEvent) {
  if (e.key === 'Escape') addOpen.value = false
}
watch(addOpen, (open) => {
  if (open) {
    window.addEventListener('pointerdown', onAddAway, true)
    window.addEventListener('keydown', onAddKey)
  } else {
    window.removeEventListener('pointerdown', onAddAway, true)
    window.removeEventListener('keydown', onAddKey)
  }
})

/**
 * A sketch is an image like any other. SketchCanvas already uploads it and runs
 * the same VLM input check, so it hands back the server path the pipelines read.
 */
function onSketchUploaded(d: { image_id: string; image_path: string; preview_url: string }) {
  if (!toStudio.value) clearManualChoice()
  const it = addImage(d.preview_url, 110, 100)
  if (sketchFromPlus) landFromPlus(it)
  sketchFromPlus = false
  it.imageId = d.image_id
  it.path = d.image_path
  it.src = `/api/media/uploads/${d.image_id}`
  it.uploading = false
  sketchOpen.value = false
}

// The 3D window takes what lies in the ring when it opens. Two things come back
// from it: the view, as a picture card, and the scene itself, which is kept on
// the table as a card and opens there again.
const Scene3dEditor = layerPiece(() => import('@/components/Scene3dEditor.vue'), '/x2x-flow')
const scene3dOpen = shallowRef<{
  things: TableThing[]
  scenes: KeptScene[]
  wanted?: { objects: ListedObject[]; text: string }
} | null>(null)
/** What was drawn into the library of that window out of the favourites. It is
 *  kept with the table and belongs to none of its scenes. */
const scene3dThings = shallowRef<OwnThing[]>([])
/** The build list of that window where it closed with none of its objects in a
 *  scene yet: with one, the list goes with the scene's card. */
const scene3dList = shallowRef<KeptEntry[]>([])

/** Opens these cards together, with the objects a prompt names as the list. Of
 *  several scenes the first is worked on, and what the others hold comes into
 *  it. */
function openScene3d(cards: AsmItem[], wanted?: { objects: ListedObject[]; text: string }) {
  scene3dOpen.value = {
    wanted,
    scenes: cards.flatMap((it) => it.scene ?? []),
    things: cards.filter((it) => !it.scene).map((it) => ({
      src: it.src!,
      ...(it.kind === 'image' || it.kind === 'video' ? { flat: it.kind } : {}),
      prompt: it.meta?.original || it.meta?.prompt || '',
      madeBy: it.meta?.config ? labelForConfig(it.meta.config) : '',
    })),
  }
}

/**
 * The scene the 3D window leaves: one 3D model in a run of its own, laid on the
 * table as a 3D card like every other (`fallMesh`). It takes the place of the
 * card the scene was opened from, which a scene kept before 2026-12-18 was as
 * well; otherwise it comes into the ring, where the next press with the 3D
 * studio picked opens it again with the cards beside it. What the server
 * refuses is thrown back to the window, which says it.
 */
async function keepScene3dModel({ replaces, ...kept }: KeptModel): Promise<void> {
  const data = await keepScene(kept, deviceId)
  const meta = { prompt: kept.names.join(', ') }
  const card = items.value.find((it) =>
    (replaces.scene && it.scene?.id === replaces.scene) || (replaces.src && it.src === replaces.src))
  const words = scene3dOpen.value?.wanted?.text ?? card?.splitFrom ?? scene3dList.value.find((one) => one.text)?.text
  if (card) {
    card.splitFrom = words
    delete card.scene
    card.src = data.mesh
    card.thumb = data.still
    card.runId = data.run_id
    card.meta = meta
    card.h = card.w
    return
  }
  const p = ringPoint(280, 280)
  const it = addMesh(data.mesh, data.still, data.run_id, p.x, p.y)
  it.meta = meta
  it.splitFrom = words
}

/** Single things of that scene, kept under the star as a run of their own. */
async function keepScene3dObject(kept: KeptFile): Promise<void> {
  const { run_id } = await keepScene(kept, deviceId)
  if (!(await favStore.addFavorite(run_id, '3d', deviceId, 'anonymous', 'x2x_flow'))) throw new Error(favStore.error ?? '')
}

/** The scene as Blender renders it, as a picture card. The window may have been
 *  closed while the card computed: then a failure is said on the page. */
async function renderScenePicture(seen: SeenScene, signal: AbortSignal): Promise<string> {
  try {
    const { run_id, image } = await renderScene(seen, deviceId, signal)
    const p = fallPoint(190, 150)
    const taken = await fallImage(run_id, image, { prompt: seen.names.join(', ') }, { x: p.x + 95, y: p.y + 75 })
    return taken && image
  } catch (e) {
    if (!scene3dOpen.value && !isAbortError(e) && !reportRefusal(e)) {
      platformVoice.value?.speak(t('x2xFlow.scene3d.renderFailed', { cause: serverSentence(e) || (e as Error).message }))
    }
    throw e
  }
}

/** The camera travelling through that scene, as a video card. The window may
 *  have been closed while the check ran: then a failure is said on the page. */
async function takeSceneFilm(film: SceneFilm, signal: AbortSignal): Promise<void> {
  try {
    const { run_id, video } = await keepFilm(film, deviceId, signal)
    const p = fallPoint(280, 170)
    fallMedia('video', video, run_id, { prompt: film.names.join(', ') }, { x: p.x + 140, y: p.y + 85 })
  } catch (e) {
    if (!scene3dOpen.value && !isAbortError(e) && !reportRefusal(e)) {
      platformVoice.value?.speak(t('x2xFlow.scene3d.filmFailed', { cause: serverSentence(e) || (e as Error).message }))
    }
    throw e
  }
}

/** One object of that window, generated: the words make a picture of it alone,
 *  and the picture the object, the order this page keeps for 3D (finishRun). A
 *  stream of its own: the window lies over the page, whose box shows no run. */
const OBJECT_3D = 'trellis2_image_to_3d'
const scene3dGenerator = computed(() => modelMissing(OBJECT_3D) || modelMissing(defaultConfigFor('image'))
  ? null : { model: labelForConfig(OBJECT_3D), make: generateScene3dObject })
async function generateScene3dObject(words: string, signal: AbortSignal): Promise<string> {
  const run = async (config: string, picture?: string) => {
    const { status, media_output: made, run_id, error } = await useGenerationStream().executeWithStreaming({
      prompt: `${words}. One single object, all of it in the picture, on a plain white background.`,
      output_config: config, input_image: picture, device_id: `${deviceId}_scene3d`, source_view: 'x2x_flow', force_translation: true,
    }, { signal })
    // What the check refused is said by the safety window already.
    if (status === 'blocked' || status === 'cancelled') throw new RunAbortedError()
    const id = made?.run_id || run_id
    if (status !== 'success' || !made || !id) throw new Error(error || t('x2xFlow.errNoMedia'))
    return { id, mesh: made.mesh_url || `/api/media/3d/${id}` }
  }
  const still = await run(defaultConfigFor('image'))
  const picture = await runPicturePath(`/api/media/image/${still.id}/0`, still.id)
  signal.throwIfAborted()
  if (!picture) throw new RunAbortedError()
  return (await run(OBJECT_3D, picture)).mesh
}

/** A place whose middle lies in the ring, where the card covers the least of
 *  what lies there and as much of it as possible is in view. To the right of
 *  the middle first. */
function ringPoint(w: number, h: number): { x: number; y: number } {
  const shared = (x: number, y: number, o: Rect) =>
    Math.max(0, Math.min(x + w, o.x + o.w) - Math.max(x, o.x)) *
    Math.max(0, Math.min(y + h + CARD_BAR, o.y + o.h) - Math.max(y, o.y))
  const el = canvasEl.value
  const z = zoom.value
  const top = surfaceTop.value
  const view = el && {
    x: -pan.x / z, y: (top - pan.y) / z, w: el.clientWidth / z, h: (el.clientHeight - footerClear() - top) / z,
  }
  const places = [0, 1, -1, 2, -2, 3, -3, 4].flatMap((turn) => [0, 0.5, 0.9].map((far) => {
    const a = (turn * Math.PI) / 4
    const x = Math.round(zone.x + Math.cos(a) * zone.r * far - w / 2)
    const y = Math.round(zone.y + Math.sin(a) * zone.r * far - h / 2)
    const covers = items.value.reduce((sum, o) => sum + shared(x, y, { ...o, h: o.h + CARD_BAR }), 0)
    return { x, y, loss: covers - (view ? 2 * shared(x, y, view) : 0) }
  }))
  return places.reduce((best, one) => (one.loss < best.loss ? one : best))
}

/** A view of the 3D window, as a picture a hand brought: checked by the upload
 *  like every other. False where it was refused, which the safety window says. */
async function takeScenePicture(file: File): Promise<boolean> {
  const { up, safety } = await uploadCheckedImage(file)
  if (!up || !safety.safe) {
    safetyStore.reportBlock(safety.block, {
      vlmDescription: safety.vlmDescription,
      operational: safety.operational,
    })
    return false
  }
  const p = fallPoint(190, 150)
  const it = addImage(up.servedUrl, p.x, p.y)
  it.imageId = up.imageId
  it.path = up.path
  return true
}

/** The view of a 3D model with the marking of the model: what is made from it
 *  is made from something generated, and not from somebody's picture. */
async function markedAsItsModel(view: File, id: string): Promise<File> {
  const src = items.value.find((it) => it.id === id)?.src
  const sign = src ? await signOf(src).catch(() => null) : null
  if (!sign) return view
  const { blob } = await markBlob(view, sign === 'modified')
  return new File([blob], view.name, { type: view.type })
}

/**
 * Takes the picture of every 3D model the next run reads as one
 * (picturedMeshes), in the view it stands in on its card, and hands it to the
 * upload with its checks like a picture a hand brought. A model that has not
 * been turned since the last press keeps the picture it has while the server
 * still has it, so that the chain's memory still knows the ring. False where the
 * run ends here: the picture could not be made, was refused, the run was
 * stopped, or the ring or the pick changed meanwhile. The last one is said as a
 * stop: the press asked for a ring that is not there any more.
 */
async function takeMeshPictures(): Promise<boolean> {
  const ids = picturedMeshes.value.map((it) => it.id)
  if (!ids.length) return true
  const token = beginRun()
  const pressed = ringAtPress()
  // A stop waits for the backend's answer while it keeps the run's token.
  const letGo = () => !live(token) || genStopping.value
  const changed = () => {
    if (ringAtPress() === pressed) return false
    stopRunHere()
    return true
  }
  genStopped.value = false
  takingPictures.value = true
  try {
    for (const id of ids) {
      const card = canvasEl.value?.querySelector(`[data-mesh="${id}"]`)
      if (!card) throw new Error('its card is not on the table')
      const view = meshView(card)
      const kept = meshPictures.value[id]
      const served = kept?.view === view && (await fetch(kept.src, { method: 'HEAD' }).catch(() => null))?.ok
      if (letGo() || changed()) return false
      if (served) continue
      const { up, safety } = await uploadCheckedImage(await markedAsItsModel(await pictureOfMesh(card), id))
      if (letGo() || changed()) return false
      if (!up || !safety.safe) {
        safetyStore.reportBlock(safety.block, {
          vlmDescription: safety.vlmDescription,
          operational: safety.operational,
        })
        return false
      }
      meshPictures.value[id] = { view, src: up.servedUrl, path: up.path, imageId: up.imageId }
    }
    return true
  } catch (e) {
    if (live(token))
      generationErrorMessage.value = t('x2xFlow.errObjectView', { cause: e instanceof Error ? e.message : String(e) })
    return false
  } finally {
    // A stop under way ends the run itself (abortGeneration) and says so.
    if (!letGo()) takingPictures.value = false
  }
}

/**
 * A source lands BESIDE the ring, in a column to its left: evidence is there to
 * be read, not to be fed back in. One card per article — several perspectives
 * in one chain can hit the same one, and so can the next run. The column wraps
 * rather than running off the bottom of the world.
 */
function dropSource(source: NonNullable<AsmItem['source']>) {
  // Two perspectives can reach the same article under different terms. Both
  // searches happened, so both are shown; only the identical search twice is
  // one card.
  const same = (i: AsmItem) =>
    i.kind === 'source' && i.source?.term === source.term && i.source?.lang === source.lang
  if (items.value.some(same)) return
  // A column to the left of the ring, from its top down. Below it would be
  // clearer of the parked perspectives, but on the default board that is past
  // the lower edge of the screen, and evidence nobody can see is not evidence.
  // Counted per run, so a moved or resized ring never pushes a later card off
  // the world; clamped so the leftmost column stays reachable.
  const x = Math.max(20, zone.x - zone.r - 260 - Math.floor(sourceSlot / 4) * 220)
  const y = zone.y - zone.r + (sourceSlot % 4) * 110
  sourceSlot += 1
  addSource(source, x, y)
}

/** Where a drop landed, in world coordinates (the world is panned and zoomed). */
function dropPoint(e: { clientX: number; clientY: number }): { x: number; y: number } | null {
  const el = canvasEl.value
  if (!el) return null
  const r = el.getBoundingClientRect()
  return {
    x: (e.clientX - r.left - pan.x) / zoom.value,
    y: (e.clientY - r.top - pan.y) / zoom.value,
  }
}
/**
 * Material that reaches this surface from somewhere else by a click, settled
 * once the board and the zone are in place. It goes INTO the zone: asking for
 * a session back is a deliberate gesture, and material that landed dormant
 * outside the ring would be a riddle.
 */
async function intakeFromElsewhere() {
  // A favourite restored by CLICK — the gallery sets the data and routes
  //    here (the drag path goes through material intake instead). The saved
  //    text arrives as material, which is what a text is on this surface. The
  //    store is emptied afterwards, as every other consumer does: left standing
  //    it would be restored again on the next visit, and picked up by any other
  //    page whose watcher runs on mount.
  const restore: any = favStore.pendingRestoreData
  if (!restore) return
  favStore.setRestoreData(null)
  const text: string =
    (typeof restore.input_text === 'string' && restore.input_text) ||
    (typeof restore.context_prompt === 'string' && restore.context_prompt) ||
    ''
  if (!text.trim()) return
  const it = addText(zone.x - 125, zone.y - 60)
  it.text = text
}

// --- Material intake: DnD dispatch, favorite restore, upload+safety ---------
// (shared composable; the zone law and dropPoint stay local)
const { pickImage, onFilePick, onDrop, onArtifactDrag } = useMaterialIntake({
  fileInput: fileEl,
  adapter: {
    toWorldPoint: dropPoint,
    placePicked: landFromPlus,
    addText,
    addImage,
    // A sound or a film dragged out of the result box: the card is the board's
    // own, and it takes the record of its run, which the drag does not carry.
    addMedia: (kind, src, runId, x, y) => {
      const it = addMedia(kind, src, runId, x, y)
      const record = runRecords.get(runId)
      if (record) it.meta = record
      return it
    },
    removeItem,
    placeArtifactImage: fallImage,
    placeArtifactMedia: fallMedia,
    placeArtifactCode: fallCode,
    placeArtifactMesh: fallMesh,
    artifactDragSource: () =>
      currentRunId.value && mediaUrl.value
        ? {
            runId: currentRunId.value,
            src: mediaUrl.value,
            thumb: mediaType.value === '3d' ? meshThumb.value : undefined,
          }
        : null,
    // A picture the user brings releases a held medium and model — but not a
    // chosen reading: the surface itself asks for material there, and following
    // that instruction must not throw the frame away. Nor the 3D studio, where
    // the picture is one more object.
    onUserImageIntake: () => {
      if (manualMedium.value !== 'text' && !toStudio.value) clearManualChoice()
    },
    reportSafetyBlocked: (r: QuickSafetyResult) =>
      safetyStore.reportBlock(r.block, {
        vlmDescription: r.vlmDescription,
        // Whether the check judged the picture or could not run at all.
        operational: r.operational,
      }),
    reportSafetyAnalysis: (d: string) => safetyStore.reportAnalysis(d, true),
  },
})

function onCanvasPointerDown(e: PointerEvent) {
  bubblesFor.value = null
  perspEdit.value = null
  loraEdit.value = null
  if (e.target === canvasEl.value) startPan(e)
}

// --- Screen-space drag for the perspective glyph ---
// The glyph is a picker, not material: it keeps its size and place while the
// world moves. The bubbles it spawns are material and live in the world.
let dragObj: { x: number; y: number } | null = null
let dragSize = 96
let dragX = 0
let dragY = 0
let dragMoved = false
let dragInset = 0

/** flow-stage.css owns the sizes; script reads them so there is one source. */
function readPx(token: string, fallback: number): number {
  const raw = getComputedStyle(document.documentElement).getPropertyValue(token)
  const n = parseFloat(raw)
  return Number.isFinite(n) ? n : fallback
}
/** The fixed footer gallery covers the canvas' bottom edge on every page. */
function footerClear(): number {
  return readPx('--footer-collapsed-height', 36) + readPx('--flow-gutter', 18)
}

function onPointDragMove(e: PointerEvent) {
  if (!dragObj) return
  const dx = e.clientX - dragX
  const dy = e.clientY - dragY
  // Measured from where the gesture STARTED, not per frame: a slow drag moves
  // 2px at a time and would never count. A finger never lands still, so its
  // slop has to be wider than a mouse's — at 3px per frame nearly every tap on
  // a fixture read as a drag, and the click at the end of it was swallowed.
  if (
    Math.abs(e.clientX - dragStartX) > dragSlop ||
    Math.abs(e.clientY - dragStartY) > dragSlop
  ) {
    dragMoved = true
    fixturesMoved = true
  }
  const el = canvasEl.value
  const maxX = el ? Math.max(0, el.clientWidth - dragSize) : Number.MAX_SAFE_INTEGER
  const maxY = el ? Math.max(0, el.clientHeight - dragSize - dragInset) : Number.MAX_SAFE_INTEGER
  dragObj.x = Math.min(Math.max(0, dragObj.x + dx), maxX)
  dragObj.y = Math.min(Math.max(0, dragObj.y + dy), maxY)
  dragX = e.clientX
  dragY = e.clientY
}
function endPointDrag() {
  dragObj = null
  window.removeEventListener('pointermove', onPointDragMove)
  window.removeEventListener('pointerup', endPointDrag)
}
let dragStartX = 0
let dragStartY = 0
let dragSlop = 4
function startPointDrag(e: PointerEvent, obj: { x: number; y: number }) {
  dragObj = obj
  // The dragged fixtures are sized by responsive CSS clamps; measure, don't guess.
  dragSize = (e.currentTarget as HTMLElement | null)?.offsetWidth || 96
  dragX = e.clientX
  dragY = e.clientY
  dragStartX = e.clientX
  dragStartY = e.clientY
  dragSlop = e.pointerType === 'touch' ? 10 : 4
  dragMoved = false
  dragInset = footerClear() // read once; the move handler runs per frame
  window.addEventListener('pointermove', onPointDragMove)
  window.addEventListener('pointerup', endPointDrag)
}

// --- Perspectives: curated preset (bubble) + the free prompt (the written half) ---
interface BoardPerspective {
  id: string
  /** The style key a run is addressed with: a preset name, or `custom:<id>`. */
  configId: string
  configName: string
  context: string
  /**
   * The preset whose PICTURE this bubble wears, and whose pipeline it runs
   * through. For a preset that is the preset itself; a kept perspective keeps
   * wearing the picture of what it was written over. Absent on bubbles stored
   * before perspectives could be kept — the disc falls back to configId.
   */
  previewId?: string
  /** Set once this perspective is kept: the row it belongs to. */
  promptId?: number
  /**
   * A random perspective: every run draws its stance on the server, so nothing
   * stands in `context`. What stands in `context` is what runs, here as on
   * every other disc.
   */
  draws?: boolean
  /** The stance the last run drew: its name on the disc, its text in the editor. */
  drawn?: DrawnStance
  /**
   * Written over a drawn stance: a fixed perspective of one's own. It runs as
   * the blank one does and is not the blank one, so a pick of "Your Call!"
   * leaves it alone. What stands here is the stance's name, which the disc
   * wears as long as it has a text. Gone once it is kept: a kept perspective is
   * known by its own key.
   */
  taken?: string
  zoneSeq?: number
  x: number
  y: number
}

const kept = useKeptPerspectivesStore()

/**
 * A SAVED perspective wears a colour of the platform's palette and never a
 * picture: its `previewId` names the preset it was written over, so with
 * that picture it stood beside that preset indistinguishable.
 * Given ones have no row and keep their picture.
 */
function pbColor(b: BoardPerspective): string {
  return b.promptId == null ? '' : keptColor(b.promptId, kept.items)
}
/** A disc's own name. The name taken from a stance goes with the stance's text. */
function ownName(b: BoardPerspective): string {
  return b.taken !== undefined && b.configName === b.taken && !b.context.trim()
    ? t('x2xFlow.perspectiveLabel')
    : b.configName
}
/** What a disc is called: the drawn stance, where a run drew one. */
function discName(b: BoardPerspective): string {
  return (b.draws && drawnName(b.drawn, String(locale.value))) || ownName(b)
}
/**
 * The stance drawn last, held: somebody writes on it or keeps it, and from here
 * on the disc carries that text and no run draws for it any more.
 */
function holdStance(b: BoardPerspective) {
  b.configName = drawnName(b.drawn, String(locale.value)) || t('x2xFlow.perspectiveLabel')
  b.context = b.drawn?.context ?? ''
  b.configId = 'user_defined'
  b.previewId = 'user_defined'
  b.draws = undefined
  b.drawn = undefined
  b.taken = b.configName
}
const presetOverlayVisible = ref(false)
const glyph = reactive({ x: 28, y: 240 })
const bubbles = ref<BoardPerspective[]>([])
let bseq = 0

/** One deterministic world size for bubbles, immune to viewport clamps. */
const PB = 144

// --- LoRAs: a tile on the table, loaded with the image model of the next run ---
interface BoardLora {
  id: string
  /** The file a run names, as the register lists it. */
  file: string
  name: string
  /** The word the captions were written under; the run puts it in front of the prompt. */
  trigger: string
  /** The output configs whose workflow loads this adapter; the first is what the automatic picks. */
  baseConfigs: string[]
  /** Percent of the trained strength, 50–100 (LoRA Explorer's axis). */
  strength: number
  zoneSeq?: number
  x: number
  y: number
}
const loraStore = useLoraStore()
const configStore = useConfigSelectionStore()
const loraTiles = ref<BoardLora[]>([])
let lseq = 0
const loraOverlayVisible = ref(false)
/** The strength axis: a notch every 10 % from half to the trained strength. */
const LORA_MARKS: SliderMark[] = [50, 60, 70, 80, 90, 100].map((v) => ({
  value: `${v}%`,
  pct: ((v - 50) / 50) * 100,
}))
/**
 * The strength a laid tile starts at, as a percent of the trained strength.
 * Not the full 100: at the trained strength a style adapter pulls the picture
 * all the way to its training material, and at some seeds that is
 * posterisation and blur (observed on solarization runs). The usual
 * practice of ComfyUI workflows is 0.7 to 0.8, and this platform follows it.
 * The perspectives that bring an adapter keep the strength their config sets.
 */
const LORA_DEFAULT_PCT = 80

// World-space drag for the bubbles — the same math as the material items.
let bubbleDrag: { x: number; y: number } | null = null
let bdStartX = 0
let bdStartY = 0
let bdPointX = 0
let bdPointY = 0
/**
 * A disc has one box, and its click opens it; a press on the disc drags it,
 * however long the press lasts. The click that ended a drag is not a click,
 * the same guard the glyphs at the edge use. The marks at its rim (the chain
 * number, the net, the "?", the strength) take no press of their own: until
 * 2026-09-26 each stopped it, and the disc could not be picked up by them.
 *
 * From 2026-09-23 to 2026-09-26 the discs also carried the platform's
 * InfoCard, after a pointer had rested on them for 350 ms and on a long press,
 * and the card coming up ended the drag. The rest was counted from the moment
 * the pointer entered the disc, and a press did not call it off, so a drag
 * lasting longer than that stopped under the hand. The card said what the box
 * says, and a pointer coming back onto a disc whose box was open brought the
 * card up beside the box, so a hold on an icon showed the info instead of
 * letting the icon be dragged. The name stands on the disc; the text of a
 * perspective, and a LoRA's strength, trigger and models, stand in its box.
 */
function onFixtureClick(e: MouseEvent, open: () => void) {
  if (e.detail > 0 && dragMoved) return
  open()
}

function onBubbleDragMove(e: PointerEvent) {
  if (!bubbleDrag) return
  if (Math.abs(e.clientX - bdPointX) > bdSlop || Math.abs(e.clientY - bdPointY) > bdSlop)
    dragMoved = true
  bubbleDrag.x = bdStartX + (e.clientX - bdPointX) / zoom.value
  bubbleDrag.y = bdStartY + (e.clientY - bdPointY) / zoom.value
}
function endBubbleDrag(e?: Event) {
  if (bubbleDrag && dragMoved && e instanceof MouseEvent && e.type === 'pointerup' && overMap(e))
    intoZone(bubbleDrag, PB, PB)
  bubbleDrag = null
  window.removeEventListener('pointermove', onBubbleDragMove)
  window.removeEventListener('pointerup', endBubbleDrag)
  window.removeEventListener('pointercancel', endBubbleDrag)
  window.removeEventListener('contextmenu', endBubbleDrag)
}
// A drag that is still running when the page goes (the top menu is reachable at
// any time) would leave its four listeners on the window, writing into a disc
// nobody shows any more.
onBeforeUnmount(() => endBubbleDrag())
/**
 * A finger never lands still: at a flat 3 px nearly every tap on a disc read as
 * a drag, and since 2026-09-23 the click at the end of it is the ONLY way into
 * the box. The same two numbers the fixtures at the edge use.
 */
let bdSlop = 4

function startBubbleDrag(e: PointerEvent, b: { x: number; y: number }) {
  // The left button of one primary pointer, as on a card (FlowCard): a right
  // press or a second pointer does not pick the disc up, and leaves the drag
  // already running as it is.
  if (e.button !== 0 || !e.isPrimary) return
  bdSlop = e.pointerType === 'touch' ? 10 : 4
  bubbleDrag = b
  bdStartX = b.x
  bdStartY = b.y
  bdPointX = e.clientX
  bdPointY = e.clientY
  dragMoved = false
  window.addEventListener('pointermove', onBubbleDragMove)
  window.addEventListener('pointerup', endBubbleDrag)
  window.addEventListener('pointercancel', endBubbleDrag)
  window.addEventListener('contextmenu', endBubbleDrag)
}

const zoneBubbleIds = computed<Set<string>>(() => {
  const ids = new Set<string>()
  for (const b of bubbles.value) {
    const dx = b.x + PB / 2 - zone.x
    const dy = b.y + PB / 2 - zone.y
    if (dx * dx + dy * dy <= zone.r * zone.r) ids.add(b.id)
  }
  return ids
})

// Registration: a bubble is stamped when it enters the zone — by drag, by a
// moved or resized zone, or by restore — and unstamped when it leaves. The
// stamps are the chain order.
let zseq = 0
watch(
  () => Array.from(zoneBubbleIds.value).sort().join(','),
  () => {
    for (const b of bubbles.value) {
      if (zoneBubbleIds.value.has(b.id)) {
        if (!b.zoneSeq) b.zoneSeq = ++zseq
      } else if (b.zoneSeq) {
        b.zoneSeq = undefined
      }
    }
  },
  { immediate: true }
)

/**
 * In the zone: applied. Outside: not. Several bubbles form a CHAIN — the
 * interception runs once per bubble, in the order they entered the zone,
 * each pass transforming the previous pass's output.
 */
const zoneChain = computed<BoardPerspective[]>(() =>
  bubbles.value
    .filter((b) => zoneBubbleIds.value.has(b.id) && b.zoneSeq)
    .sort((a, b) => (a.zoneSeq ?? 0) - (b.zoneSeq ?? 0))
)
const activePreset = computed<BoardPerspective | null>(() => zoneChain.value[0] ?? null)
/** Context of the LAST applied pass — what the generation run records. */
const activeContext = computed(
  () => zoneChain.value[zoneChain.value.length - 1]?.context ?? ''
)
/** All chain names, for the artifact's back side. */
const chainLabel = computed(() =>
  zoneChain.value.map(discName).filter(Boolean).join(' → ')
)
/** A random perspective lies in the zone: this ring is another one on every run. */
const zoneDraws = computed(() => zoneChain.value.some((b) => b.draws))
function chainIndex(b: BoardPerspective): number {
  return zoneChain.value.findIndex((x) => x.id === b.id) + 1
}

const zoneLoraIds = computed<Set<string>>(() => {
  const ids = new Set<string>()
  for (const l of loraTiles.value) {
    const dx = l.x + PB / 2 - zone.x
    const dy = l.y + PB / 2 - zone.y
    if (dx * dx + dy * dy <= zone.r * zone.r) ids.add(l.id)
  }
  return ids
})
// Stamped on entry like the perspectives: the first LoRA in the zone is the
// one whose model the automatic picks.
watch(
  () => Array.from(zoneLoraIds.value).sort().join(','),
  () => {
    for (const l of loraTiles.value) {
      if (zoneLoraIds.value.has(l.id)) {
        if (!l.zoneSeq) l.zoneSeq = ++zseq
      } else if (l.zoneSeq) {
        l.zoneSeq = undefined
      }
    }
  },
  { immediate: true }
)
/** The LoRAs in the zone, in the order they entered it. */
const zoneLoras = computed<BoardLora[]>(() =>
  loraTiles.value
    .filter((l) => zoneLoraIds.value.has(l.id) && l.zoneSeq)
    .sort((a, b) => (a.zoneSeq ?? 0) - (b.zoneSeq ?? 0))
)
// The register's word whenever it is read again: a tile laid under an older
// listing, or restored from the last session, takes the row's name, trigger
// and models over. A tile whose row is gone keeps what it has and lies there
// unused (loraCarried).
watch(
  () => loraStore.items,
  (rows) => {
    for (const l of loraTiles.value) {
      const row = rows.find((r) => r.file === l.file)
      if (!row) continue
      l.name = row.name
      l.trigger = row.trigger
      l.baseConfigs = [...row.base_configs]
    }
  }
)
/**
 * The files a perspective brings with it (`meta.loras` of the preset it wears
 * — a kept perspective inherits them from the preset it was written over, as
 * the resolver does on the server).
 */
function bubbleLoraFiles(b: BoardPerspective): string[] {
  const id = b.previewId || b.configId
  const cfg = configStore.availableConfigs.find((c) => c.id === id)
  return (cfg?.loras || []).map((x) => x.name)
}
/**
 * The model the automatic picks while a LoRA lies in the zone: the model that
 * carries the first LoRA there, and failing a tile, the one that carries what
 * the first perspective in the chain brings with it. Which model carries an
 * adapter is the register's word, never the surface's.
 */
const loraBase = computed<string | null>(() => {
  for (const l of zoneLoras.value) {
    const cfg = loraRouteBase(l.baseConfigs)
    if (cfg) return cfg
  }
  for (const b of zoneChain.value) {
    for (const file of bubbleLoraFiles(b)) {
      const cfg = loraRouteBase(loraStore.byFile(file)?.base_configs || [])
      if (cfg) return cfg
    }
  }
  return null
})
/**
 * The first of an adapter's models the automatic can route to: one of the
 * image models the pick offers, and one that is answering. A row may list a
 * model the route never picks for words alone (the picture-to-picture
 * variant), or one that is not installed here.
 */
function loraRouteBase(cfgs: string[]): string | null {
  const offered = configsByMedium.image.map((c) => c.id)
  return cfgs.find((c) => offered.includes(c) && !modelMissing(c)) ?? null
}

function onGlyphClick(e: MouseEvent) {
  if (e.detail > 0 && dragMoved) return
  presetOverlayVisible.value = true
}
function onPresetSelected(payload: {
  configId: string
  context: string
  configName: string
  previewId?: string
  promptId?: number
  pool?: string
}) {
  // A random perspective is laid down undrawn: its runs draw. What the chooser
  // drew for this pick is for the surfaces that hold one stance for all rows.
  const draws = payload.pool !== undefined
  const context = draws ? '' : payload.context
  const configName = payload.pool ?? payload.configName
  // The pick only lays the perspective on the table, next to the zone.
  // Placing it into the Aktivkreis — activating it — is the user's gesture,
  // never this handler's. Nothing that already lies somewhere is moved.
  let target = bubbles.value.find(
    (b) => b.configId === payload.configId && b.taken === undefined && !!b.draws === draws
  )
  if (target) {
    if (context.trim()) target.context = context
    target.configName = configName
    target.previewId = payload.previewId || payload.configId
    target.promptId = payload.promptId
  } else {
    bseq += 1
    // The lower arc, left to right. Straight up is where the flow band stands:
    // a perspective laid there lies UNDER the boxes and cannot be reached, so
    // nothing is laid there.
    const a = Math.PI * (0.12 + (bubbles.value.length % 9) * 0.095)
    target = {
      id: 'p' + bseq,
      configId: payload.configId,
      configName,
      context,
      previewId: payload.previewId || payload.configId,
      promptId: payload.promptId,
      ...(draws ? { draws } : {}),
      x: zone.x + Math.cos(a) * (zone.r + PB) - PB / 2,
      y: zone.y + Math.sin(a) * (zone.r + PB) - PB / 2,
    }
    bubbles.value.push(target)
  }
  presetOverlayVisible.value = false
  // An empty perspective is an invitation to write — open the editor at once.
  // A random one is empty too, and there is nothing to write.
  if (!draws && !target.context.trim()) {
    const tb = target
    void nextTick().then(() => openPerspEdit(tb))
  }
}
function removeBubble(id: string) {
  if (dragMoved) return
  bubbles.value = bubbles.value.filter((b) => b.id !== id)
}

function onLoraGlyphClick(e: MouseEvent) {
  if (e.detail > 0 && dragMoved) return
  loraOverlayVisible.value = true
}
/**
 * The pick lays the LoRA on the table beside the zone, on the same lower arc
 * the perspectives land on; placing it into the zone is the hand's gesture.
 * One that already lies somewhere is not moved.
 */
function onLoraPicked(l: LoraAdapter) {
  if (loraTiles.value.some((t) => t.file === l.file)) return
  lseq += 1
  const a = Math.PI * (0.12 + ((bubbles.value.length + loraTiles.value.length) % 9) * 0.095)
  loraTiles.value.push({
    id: 'l' + lseq,
    file: l.file,
    name: l.name,
    trigger: l.trigger,
    baseConfigs: [...l.base_configs],
    strength: LORA_DEFAULT_PCT,
    x: zone.x + Math.cos(a) * (zone.r + PB) - PB / 2,
    y: zone.y + Math.sin(a) * (zone.r + PB) - PB / 2,
  })
}
function removeLoraTile(id: string) {
  if (dragMoved) return
  loraTiles.value = loraTiles.value.filter((l) => l.id !== id)
  if (loraEdit.value?.id === id) loraEdit.value = null
}

// ---------- Clearing the canvas (behind the gear, asked over the surface) ----------
const clearAsk = ref(false)
/**
 * Everything lying on the canvas goes: the material, the perspectives, the
 * LoRA tiles, and with them the last transformation, which described that
 * material. The three stations stay, and so does the last result in the
 * output station: it is the product of the work, not the work's material.
 * The kept board follows through its watcher.
 */
function clearCanvas() {
  sceneStrips.value = []
  unreadStrips = []
  setItems([])
  bubbles.value = []
  loraTiles.value = []
  scene3dList.value = []
  perspEdit.value = null
  loraEdit.value = null
  interceptionResult.value = ''
  runResume.value = null
  clearAsk.value = false
}

function setLoraStrength(l: BoardLora, v: number) {
  l.strength = Math.round(Math.min(100, Math.max(50, v)))
}
/**
 * What this surface calls one of an adapter's models, and nothing where the
 * surface does not offer that config. The register derives EVERY config that
 * runs the adapter's base — the picture-to-picture variant of a model, and the
 * one that loads the same weights through the other backend — and neither is
 * on the pick here, so naming them would put a backend key on the screen.
 */
function loraModelName(id: string): string {
  for (const list of Object.values(configsByMedium)) {
    const hit = list.find((c) => c.id === id)
    if (hit) return hit.label.replace('\n', ' ')
  }
  return ''
}
function loraModelLabel(l: BoardLora): string {
  const names: string[] = []
  for (const c of l.baseConfigs) {
    const name = loraModelName(c)
    if (name && !names.includes(name)) names.push(name)
  }
  return names.join(' · ')
}
/** The name of a perspective's adapter as the register calls it, or its file. */
function bubbleLoraTitle(b: BoardPerspective): string {
  return bubbleLoraFiles(b)
    .map((f) => loraStore.byFile(f)?.name || f)
    .join(' · ')
}

/** The written half opens at its bubble and stays inside the canvas — never under the footer. */
const perspEdit = ref<{ id: string; x: number; y: number; w: number } | null>(null)
const perspEditTa = ref<HTMLTextAreaElement | null>(null)
const perspEditBubble = computed(
  () => bubbles.value.find((b) => b.id === perspEdit.value?.id) ?? null
)
/** The editor writes into its bubble — the text belongs to the bubble, not to a global. */
const perspEditText = computed({
  get: () => {
    const b = perspEditBubble.value
    return (b?.draws ? b.drawn?.context : b?.context) ?? ''
  },
  set: (v: string) => {
    const b = perspEditBubble.value
    if (!b) return
    if (b.draws) holdStance(b)
    b.context = v
  },
})
watch(perspEdit, async (v) => {
  if (!v) return
  await nextTick()
  const ta = perspEditTa.value
  if (!ta) return
  ta.focus()
  // Focus alone drops the caret at the end and scrolls a long preset text out
  // of view; open it at the top instead, reading from the first word.
  ta.setSelectionRange(0, 0)
  ta.scrollTop = 0
})
/**
 * Keeping a perspective (P3).
 *
 * The first keep writes a new row from the preset the text was written over —
 * pipeline and chunks are inherited from it, the wording is what stands here
 * now. Afterwards the bubble is addressed by its own key, so a run records what
 * actually ran. A second press writes the change into the same row; the wording
 * it replaces is snapshotted server-side, so editing never loses anything.
 */
const keepBusy = ref(false)
const keepNote = ref('')
const perspEditName = computed({
  get: () => (perspEditBubble.value ? discName(perspEditBubble.value) : ''),
  set: (v: string) => {
    const b = perspEditBubble.value
    if (!b) return
    if (b.draws) holdStance(b)
    b.configName = v
  },
})

async function keepCurrent() {
  const b = perspEditBubble.value
  if (!b || keepBusy.value) return
  if (b.draws && b.drawn) holdStance(b)
  const text = b.context.trim()
  if (!text) return
  keepBusy.value = true
  keepNote.value = ''
  try {
    if (b.promptId) {
      const saved = await kept.update(b.promptId, {
        name: b.configName.trim() || t('x2xFlow.perspectiveLabel'),
        context_text: text,
      })
      if (saved) {
        keepNote.value = t('x2xFlow.perspectiveKept')
        return
      }
      // Gone (dropped from the chooser, or the session ran out): the row this
      // tile pointed at does not exist any more. Without this the tile stayed
      // on that address for good and every further press answered 404.
      if (!kept.lastUpdateWasGone) {
        keepNote.value = kept.error || ''
        return
      }
      b.promptId = undefined
      b.configId = b.previewId || 'user_defined'
    }
    // What it runs through: the preset this text was written over. For a
    // perspective written from scratch that is the blank one.
    const base = b.previewId || b.configId || 'user_defined'
    const saved = await kept.keep(
      base,
      b.configName.trim() || t('x2xFlow.perspectiveLabel'),
      text,
    )
    if (!saved) {
      keepNote.value = kept.error || ''
      return
    }
    b.promptId = saved.id
    b.configId = saved.style_key
    b.configName = saved.name
    b.taken = undefined
    b.previewId = base
    keepNote.value = t('x2xFlow.perspectiveKept')
  } finally {
    keepBusy.value = false
  }
}

function openPerspEdit(b: BoardPerspective) {
  keepNote.value = ''
  const el = canvasEl.value
  if (!el) return
  const sx = b.x * zoom.value + pan.x
  const sy = b.y * zoom.value + pan.y
  const bubble = PB * zoom.value
  const w = Math.min(560, el.clientWidth - 16)
  const x = Math.min(Math.max(8, Math.round(sx + bubble / 2 - w / 2)), Math.max(8, el.clientWidth - w - 8))
  const H = 230
  let y = Math.round(sy + bubble + 10)
  if (y + H > el.clientHeight - footerClear()) y = Math.max(8, Math.round(sy - H - 10))
  loraEdit.value = null
  perspEdit.value = { id: b.id, x, y, w }
}

/** The strength half opens at its tile, placed as the written half is. */
const loraEdit = ref<{ id: string; x: number; y: number; w: number } | null>(null)
const loraEditTile = computed(
  () => (loraEdit.value && loraTiles.value.find((l) => l.id === loraEdit.value!.id)) || null
)
function openLoraEdit(l: BoardLora) {
  const el = canvasEl.value
  if (!el) return
  const sx = l.x * zoom.value + pan.x
  const sy = l.y * zoom.value + pan.y
  const bubble = PB * zoom.value
  const w = Math.min(420, el.clientWidth - 16)
  const x = Math.min(Math.max(8, Math.round(sx + bubble / 2 - w / 2)), Math.max(8, el.clientWidth - w - 8))
  const H = 170
  let y = Math.round(sy + bubble + 10)
  if (y + H > el.clientHeight - footerClear()) y = Math.max(8, Math.round(sy - H - 10))
  perspEdit.value = null
  loraEdit.value = { id: l.id, x, y, w }
}

interface OutputConfig {
  id: string
  label: string
  /** A developer note, half of it German. Never on screen — see bubbleOptions. */
  description?: string
  /** Shown as the entry's tooltip. Only the reading frames set one. */
  hint?: string
}

/** The way that makes a 3D scene out of single objects. A run that window kept
 *  carries the same word as what made it (KEPT_CONFIG, routes/scene3d_routes.py). */
const SCENE3D = 'scene3d'

// The curated text-to-X mapping, in the order the long-press ring draws it. It
// is not the whole list — configsFor adds the image-input routes to it. The
// order does NOT decide the default any more: see defaultConfigFor.
const configsByMedium: Record<MediumId, OutputConfig[]> = {
  image: [
    { id: 'commoncanvas_xl_c', label: 'Common\nCanvas', description: 'Trained only on Creative-Commons-licensed images' },
    { id: 'sd35_large_turbo', label: 'Stable Diffusion\nTurbo', description: 'Four steps instead of thirty, distilled from SD 3.5 Large' },
    { id: 'sd35_large', label: 'Stable\nDiffusion', description: 'Klassische Bildgenerierung' },
    { id: 'flux2', label: 'Flux 2', description: 'Hochwertige Bildgenerierung mit Flux 2 Dev' },
    { id: 'flux3', label: 'Flux 3\nKlein', description: 'FLUX 3 Image Klein (Black Forest Labs, 2026), without the prompt upsampler' },
  ],
  video: [
    { id: 'wan22_t2v_video_fast', label: 'Wan 2.2\n14B Fast', description: 'Schnelle 14B Videogenerierung (4 Steps)' },
    { id: 'ltx_video', label: 'LTX\nVideo', description: 'Schnelle lokale Videogenerierung' },
  ],
  sound: [
    { id: 'stableaudio_open', label: 'Stable\nAudio 3', description: 'Sound, noise and ambience — the adaption decides its length (10–240s)' },
    { id: 'heartmula_standard', label: 'HeartMuLa', description: 'Music from lyrics and style tags' },
  ],
  // 3d has no text path: the chunk reads an image. Picked with none lying
  // there, the run makes the picture first and the mesh from it (finishRun) —
  // the one medium where a hand-pick does NOT give way, because there is
  // nothing to give way to.
  // The second is no model: it opens the 3D window with what lies in the ring
  // (ringThings) and with the single objects the prompt is split into
  // (runScene3d). Its name comes from i18n (configsFor).
  '3d': [
    { id: OBJECT_3D, label: 'TRELLIS.2', description: 'Textured 3D mesh from an image' },
    { id: SCENE3D, label: '', description: 'A scene out of single objects, in the 3D window' },
  ],
  // The two configs that hand back JavaScript instead of a file. They came from
  // the text page, which was the only surface that could run what they wrote;
  // the surface is CodeSandbox now and opens from the output node. The first is
  // the code medium's default (defaultConfigFor), the one a p5.js perspective in
  // the ring routes to; devserver/tests/test_flow_zone_medium_configs.py holds
  // every offered code perspective to p5.js.
  code: [
    { id: 'p5js_code', label: 'p5.js', description: 'Generative graphics as runnable p5.js code' },
    { id: 'tonejs_code', label: 'Tone.js', description: 'Sound synthesis as runnable Tone.js code' },
  ],
  // Empty on purpose: what stands behind the text glyph are the reading frames,
  // and their names come from i18n, which a module constant cannot call.
  // configsFor builds them; see frameConfigs.
  text: [],
}

const currentRunId = ref<string | null>(null)

/** Every item kind this build can draw. Anything else is dropped on restore. */
const KNOWN_KINDS = new Set<string>(['text', 'image', 'audio', 'video', 'source', 'code', '3d'])

// --- Persistence: the board is kept per place or account (`flowBoard`,
// useFlowBoardStore; until 2026-12-08 in the tab alone) ---
onMounted(async () => {
  // Drop the default view below the map band (see frameBelowMap): rAF fires
  // after layout, so the map's height is real and the offset never lands short.
  requestAnimationFrame(() => frameBelowMap())
  void refreshAvailability()
  void kept.load()

  const board = await flowBoard.load()
  if (sceneDisposed) return
  if (board) await applyBoardRecord(board)
  if (sceneDisposed) return
  standRestCard(sessionStorage.getItem('t2i_input_text') || '')
  if (restCard && framed) void nextTick().then(reHome)

  // The zone keeps its place with the board; a first visit sets it under the
  // generation node, projected into world coordinates once the stage has
  // measured itself. Until then the mid-board default holds.
  if (!keptZone(board?.zone)) {
    void nextTick().then(() => {
      const cEl = canvasEl.value
      const mEl = mapEl.value
      if (!cEl || !mEl) return
      const g = rect(RMAP.gen)
      if (g.width <= 0) return
      const mr = mEl.getBoundingClientRect()
      const cr = cEl.getBoundingClientRect()
      zone.x = (mr.left + g.left + g.width / 2 - cr.left - pan.x) / zoom.value
      zone.y = (40 - pan.y) / zoom.value + zone.r + 60
    })
  }

  // Material arriving from elsewhere waits for the zone to be where it will
  // actually be: on a first visit the zone is positioned in a later microtask,
  // and anything placed before that lands at a default that is nowhere near it.
  // It waits for the kept board as well, which would otherwise be laid over it.
  void nextTick().then(() => void nextTick().then(intakeFromElsewhere))
  // Kept from here on, once the zone has its place.
  await nextTick()
  flowBoard.ready()
})

// --- Medium inference (ambient, from the assemblage text) ---
const interceptionResult = ref('')
// Written words only: the medium follows what someone asked for, and the word
// "film" in the summary of a report does not ask for a film. The text a Prompt
// Interception writes decides nothing either (since 2026-11-22): the box names a
// model before the press, and that is the model the run goes to.
const inferenceText = computed(() => effWrittenText.value)
const { media: inferredMedia, primary: inferredPrimary } = useMediumInference(inferenceText)

// A changed chain — swapped, reordered or rewritten — voids the last
// transformation the same way changed material does.
watch(
  () => zoneChain.value.map((b) => b.id + ':' + b.context).join('|'),
  (now, was) => {
    if (now !== was && interceptionResult.value) interceptionResult.value = ''
  }
)

// A changed material text voids the last run's transformed text: it no longer
// belongs to what lies there.
watch(effCombinedText, (now, was) => {
  if (now !== was && interceptionResult.value) interceptionResult.value = ''
})

/**
 * Two texts can declare their own relation: a song's words plus a description of
 * how it should sound. That constellation has one pipeline (heartmula_standard),
 * and it is a stronger statement about the medium than any catchword — so it
 * asserts `sound` and is not clamped by images lying around.
 */
const musicRoles = computed(() =>
  classifyMusicRoles(effTextItems.value.map((i) => i.text || ''))
)
const HEARTMULA = 'heartmula_standard'

// A pick — a medium or a model — holds. Neither a rewritten text, nor a fresh
// inference, nor an image lying on the board may take it back. The single event
// that releases it and restores automatic routing is a new image upload — except
// for the 3D studio, where a picture is one more object.
const manualMedium = ref<MediumId | null>(null)
const manualModel = ref<string | null>(null)
function clearManualChoice() {
  manualMedium.value = null
  manualModel.value = null
}
/** The 3D studio is picked: pictures, videos and 3D models stand in it as they
 *  are, and only words and sounds go through the chain. */
const toStudio = computed(() => manualModel.value === SCENE3D)

/**
 * A video and a sound the platform made lie in the reading: the press lays the
 * sound under the video and runs no model (planComposition). The medium is then
 * video, and the create box names no model.
 */
const soundUnderVideo = computed(() => !toStudio.value &&
  laysSoundUnderVideo(effAudioItems.value[0]?.runId, effVideoItems.value[0]?.runId)
)
/**
 * The medium the elements in the Aktivkreis settle (mediumFromZone): a video
 * and a sound laid together make it a video, a photography perspective an
 * image, a p5.js perspective code, and a
 * LoRA an image where the model that carries it is offered and answers
 * (loraRouteBase). A kept perspective is read through the preset it wears, as
 * bubbleLoraFiles reads its adapters.
 */
const zoneMedium = computed<MediumId | null>(() =>
  mediumFromZone(
    zoneChain.value.map((b) =>
      configStore.availableConfigs.find((c) => c.id === (b.previewId || b.configId))
    ),
    loraBase.value !== null,
    soundUnderVideo.value
  )
)

// Base medium, in the order settleMedium keeps: hand-set, a two-text
// constellation, an element in the Aktivkreis, the written words.
const baseMedium = computed<MediumId>(() =>
  settleMedium({
    manual: manualMedium.value,
    song: !!musicRoles.value,
    zone: zoneMedium.value,
    written: inferredPrimary.value,
  })
)
/** The frames, named for the screen. Built here because t() lives in setup. */
function frameConfigs(): OutputConfig[] {
  return READING_FRAMES.map((id) => ({
    id,
    label: t(`compare.vlmAnalysis.perspectives.${id}`),
    hint: t(`x2xFlow.frameHint.${id}`),
  }))
}
function configsFor(m: MediumId): OutputConfig[] {
  const base = m === 'text' ? frameConfigs() : configsByMedium[m] || []
  // The image-input routes stand in the same list as the text-to-X ones. They
  // are only offered, never made the default: defaultConfigFor still reads
  // configsByMedium, so an empty board keeps its text path.
  const extra = IMAGE_INPUT_ROUTES.filter(
    (r) => r.medium === m && !base.some((c) => c.id === r.id)
  ).map((r) => ({ id: r.id, label: r.label }))
  return [...base, ...extra].map((c) =>
    c.id === SCENE3D ? { ...c, label: t('x2xFlow.scene3d.mode'), hint: t('x2xFlow.scene3d.modeHint') } : c)
}
function defaultConfigFor(m: MediumId): string {
  if (m === 'text') return READING_FRAMES[0]
  // A picture opens on SD 3.5 Large, here as everywhere. It is read from the
  // platform's single image default rather than from the list above, where it
  // was whichever entry happened to stand first — CommonCanvas, and nobody's
  // choice.
  if (m === 'image') return RASTER_IMAGE_MODEL_SINGLE_DEFAULT
  return configsByMedium[m]?.[0]?.id || RASTER_IMAGE_MODEL_SINGLE_DEFAULT
}

/**
 * Media as operand: a sound on the board turns the run into a composition. What
 * is generated first (if anything) follows from the medium and what already lies
 * there. Sound that no plan consumes stays visible and is marked surplus.
 */
const composition = computed(() =>
  toStudio.value ? null : planComposition({
    hasText: !!effCombinedText.value.trim(),
    medium: baseMedium.value,
    audioRef: effAudioItems.value[0]?.runId ?? null,
    videoRef: effVideoItems.value[0]?.runId ?? null,
    // A picture that already lies there composes only when nothing else is
    // asked of it: a perspective in the reading has to be applied, not skipped.
    imageRef:
      zoneChain.value.length === 0
        ? (effImageItems.value.find((i) => i.runId)?.runId ?? null)
        : null,
  })
)

/**
 * Lyrics + style beat the medium's default model; a hand-picked model beats
 * both. A LoRA in the zone sets the picture's model to the one that carries it:
 * the automatic switches to the LoRA's model; a model picked by hand holds,
 * and a LoRA that model cannot load wears the "?".
 */
const t2xConfig = computed(() => {
  if (musicRoles.value && baseMedium.value === 'sound') return HEARTMULA
  if (baseMedium.value === 'image' && loraBase.value) return loraBase.value
  return defaultConfigFor(baseMedium.value)
})

/**
 * The hand-picked model as far as the route may honour it at all. Two picks are
 * held back here rather than refused, in the same spirit as the image-input
 * models the resolver drops:
 * - A reading frame is not an output config, it is a prompt key the analysis
 *   routes read. Handed on it would become `resolvedConfigId` and a run would
 *   post it to Stage 4, where no such config exists. `readingFrame` reads it.
 * - The music pipeline is spoken to in lyrics and a style. With nothing written
 *   there is nothing for it to set, and the surface would stand dark holding a
 *   pick it cannot serve; the medium stays `sound`, so what the material says
 *   becomes a sound by the medium's other path.
 */
const pickForRoute = computed<string | null>(() => {
  const m = manualModel.value
  if (!m || isReadingFrame(m)) return null
  if (m === HEARTMULA && !effCombinedText.value.trim()) return null
  return m
})

// Deterministic material route: a pinned pick wins as far as the material can
// feed it; otherwise the image count decides t2x / i2x / mi2x. A medium that was
// *asserted* — by hand, by an unambiguous two-text constellation, or by an
// element in the Aktivkreis — is never clamped by image count.
const route = computed(() =>
  resolveRoute({
    imageCount: effImageItems.value.length,
    medium: baseMedium.value,
    t2xConfigId: t2xConfig.value,
    pinnedConfigId: pickForRoute.value,
    mediumPinned:
      manualMedium.value !== null || zoneMedium.value !== null || !!musicRoles.value,
  })
)
// Medium after clamping (≥2 images ⇒ image) drives the glyphs and config.
const activeMedium = computed<MediumId>(() => route.value.medium)

// No glyph claims a medium that nothing backs (UCD-260): the default guess
// stays a guess — quiet, like the note under a dropped pick — while a signal
// in the text, a pick by hand, the two-text constellation or the material
// itself (images route somewhere real) each are an occasion. The create box
// still names the machine that will run, so nothing is hidden; only the claim
// is withheld until the text or the table gives one.
const mediumClaimed = computed(
  () =>
    manualMedium.value !== null ||
    zoneMedium.value !== null ||
    !!musicRoles.value ||
    inferredMedia.value.has(activeMedium.value) ||
    effImageItems.value.length > 0
)
const resolvedConfigId = computed<string>(() => route.value.outputConfigId)
/**
 * A hand-picked model that the material actually lets run. The mark under the
 * name in the create box says "this is your choice, and it holds" — set over a
 * name that is NOT the pick, because the route dropped it, it would say that of
 * the wrong model. A frame is not routed at all: it is read, so it always holds.
 */
/**
 * What was picked by hand, what runs instead, and nothing when the pick is in
 * force. The pick is not discarded — it takes effect the moment the material
 * carries it (pickForRoute / resolveRoute) — but until then the create box
 * names a model nobody chose, and that has to be said rather than left to be
 * noticed. A picked MEDIUM counts too: 3d with no picture makes a picture.
 */
const droppedChoice = computed<string>(() => {
  if (!willGenerate.value || soundUnderVideo.value) return ''
  const used = labelForConfig(runConfigId.value)
  if (manualModel.value && !modelChoiceInForce.value)
    return t('x2xFlow.choiceDropped', { picked: labelForConfig(manualModel.value), used })
  if (manualMedium.value && manualMedium.value !== activeMedium.value)
    return t('x2xFlow.choiceDropped', { picked: mediumLabel(manualMedium.value), used })
  return ''
})
const modelChoiceInForce = computed(() => {
  const m = manualModel.value
  if (!m) return false
  if (isReadingFrame(m)) return true
  return resolvedConfigId.value === m
})
/**
 * The config a press would REALLY execute. It differs from `resolvedConfigId`
 * in exactly one case, and everything that speaks about the run — the run, the
 * card that names what the prompt was reformulated for, the check whether that
 * model is even answering — has to ask here instead of there: with the text
 * medium the frame is a way of reading, not a config, and the object that gets
 * read is made by the medium's own image model.
 */
const runConfigId = computed<string>(() =>
  manualMedium.value === 'text' ? (loraBase.value ?? defaultConfigFor('image')) : resolvedConfigId.value
)

/**
 * The LoRAs in the zone that the next run loads: those whose model is the
 * model the run executes. Under any other model — picked by hand, or the route
 * of a picture in the ring — and in a run that makes no picture, a LoRA lies
 * there unused and says so with the "?" of unused material.
 */
/**
 * Whether the register carries a file under a config: a row names it, the
 * file lies in the folder, and the config is in the row's list. A tile keeps
 * a copy of that list from the moment it was laid; the register's word is the
 * current one, and the run is checked against that.
 */
function loraCarried(file: string, cfg: string): boolean {
  const row = loraStore.byFile(file)
  return !!row && row.present && row.base_configs.includes(cfg)
}
const carriedLoras = computed<BoardLora[]>(() => {
  if (!willGenerate.value || soundUnderVideo.value) return []
  const cfg = runConfigId.value
  return zoneLoras.value.filter((l) => loraCarried(l.file, cfg))
})
const loraUnusedIds = computed<Set<string>>(() => {
  const carried = new Set(carriedLoras.value.map((l) => l.id))
  return new Set([...zoneLoraIds.value].filter((id) => !carried.has(id)))
})
/**
 * Why a LoRA in the zone goes into no run, for the hover of its disc and of
 * its "?". Where the chosen model is the reason, the text says so and names
 * the models that carry the file. Every other reason (a run that makes no
 * picture, a file the register no longer has) keeps the text of unused
 * material.
 */
function loraUnusedSign(l: BoardLora): SignHint | undefined {
  const text = loraUnusedTitle(l)
  return text ? { text } : undefined
}
function loraUnusedTitle(l: BoardLora): string | undefined {
  if (!loraUnusedIds.value.has(l.id)) return undefined
  const row = loraStore.byFile(l.file)
  if (
    willGenerate.value &&
    !soundUnderVideo.value &&
    row?.present &&
    row.base_configs.length &&
    !row.base_configs.includes(runConfigId.value)
  )
    return t('x2xFlow.loraNotUsable', { models: row.base_configs.map(labelForConfig).join(', ') })
  return t('x2xFlow.surplusHint')
}
/** A perspective's own adapter goes with the run under the model that carries it, and only there. */
function bubbleLoraCarried(b: BoardPerspective): boolean {
  if (!willGenerate.value || soundUnderVideo.value) return false
  const cfg = runConfigId.value
  const files = bubbleLoraFiles(b)
  return files.length > 0 && files.every((f) => loraCarried(f, cfg))
}
/** What a run names to the server: the file, and the strength as a fraction. */
type RunLora = { name: string; strength: number }
/**
 * The tiles a run loads under the model it executes. Read from the tiles the
 * press found in the zone (`RunOrigin.tiles`), once that model is known — the
 * interception says what medium the words ask for, and the model follows.
 */
function runLoras(tiles: BoardLora[], cfg: string): RunLora[] {
  return tiles.filter((l) => loraCarried(l.file, cfg)).map((l) => ({ name: l.file, strength: l.strength / 100 }))
}
/** The names with their strength, as the create box and the card's back read them. */
function loraLabelOf(loras: RunLora[]): string {
  return loras
    .map((l) => `${loraStore.byFile(l.name)?.name || l.name} · ${Math.round(l.strength * 100)} %`)
    .join(', ')
}
const carriedLoraLabel = computed(() =>
  loraLabelOf(carriedLoras.value.map((l) => ({ name: l.file, strength: l.strength / 100 })))
)

/** The resolved model cannot be reached: the run says so instead of failing.
    Laying a sound under a video reaches no model. */
const routeUnavailable = computed(() => !soundUnderVideo.value && modelMissing(runConfigId.value))

/**
 * Material lies in the reading, nothing is written, and a medium or a model was
 * picked by hand: then the material itself says what is to be made of it — it is
 * read into words, and those words are the prompt. Everything around this is
 * handled by its own path and must never enter here: words already present, a
 * compose plan, a perspective in the zone, or no hand-pick at all (an unpicked
 * image routes to i2i, which consumes it; unpicked material with nothing else
 * written is simply read — see analysisReady).
 */
const readMaterialAsPrompt = computed(() => {
  if (effCombinedText.value.trim()) return false
  if (composition.value) return false
  if (zoneChain.value.length > 0) return false
  if (manualModel.value === null && manualMedium.value === null) return false
  const r = route.value
  if (r.outputConfigId === HEARTMULA) return false
  const hasImage = effImageItems.value.length > 0
  const hasAv = effAudioItems.value.length > 0 || effVideoItems.value.length > 0
  if (!hasImage && !hasAv) return false
  // A model was picked by hand, material lies there and nothing is written:
  // then the material says what to make of it. This holds for every count —
  // an image with no image slot, an image the model does take, too few for a
  // fusion, any audio or video. Asking how many pictures the model eats made
  // the surface absurd: with TWO pictures — what the fusion actually wants —
  // the triangle went dark, because nothing said what to fuse them into.
  return true
})

/**
 * Material in the ring the route cannot hand to the model. It falls away no
 * longer: it is READ. The picture, sound or video is put into words, and those
 * words go into the prompt in front of what was written: everything lying in
 * the ring that the route discards is read.
 *
 * One formula covers every route: a picture past the count the model takes (0
 * for a text-only model such as p5.js, 1 for i2i, up to ten for the multi-image
 * route), and any sound or video no composition consumes. The marker lives only
 * inside the zone, because only the zone is read; material lying outside is
 * left alone, it merely lies ready. A reading run takes everything as it is, so
 * it marks nothing.
 */
const readIntoWordsIds = computed<Set<string>>(() => {
  if (!willGenerate.value) return new Set<string>()
  const s = new Set<string>()
  const cap = route.value.maxImages
  // In the 3D studio a picture and a video stand themselves. They are read as
  // well where a perspective has no written words to work on.
  const stands = toStudio.value && (zoneChain.value.length === 0 || !!effCombinedText.value.trim())
  effImageItems.value.forEach((it, idx) => {
    if (!stands && idx >= cap) s.add(it.id)
  })
  const plan = composition.value
  // Exactly one sound is composed, and only when a plan exists at all.
  effAudioItems.value.forEach((it, i) => {
    if (!(plan && i === 0)) s.add(it.id)
  })
  // A video is consumed only when the plan actually reads one.
  effVideoItems.value.forEach((it, i) => {
    if (!stands && !(plan && i === 0 && plan.ready.video)) s.add(it.id)
  })
  return s
})

/** Those same pieces, in board order: what the run hands to the reading. */
const readIntoWordsItems = computed(() => ({
  images: effImageItems.value.filter((it) => readIntoWordsIds.value.has(it.id)),
  audio: effAudioItems.value.filter((it) => readIntoWordsIds.value.has(it.id)),
  video: effVideoItems.value.filter((it) => readIntoWordsIds.value.has(it.id)),
}))

/**
 * A reading over material in the ring takes every picture, sound and video
 * there, and it reads no WORDS: that is the one thing in the ring a run still
 * passes over, and the "?" marks it. (With no material the words are used after
 * all: they make the thing that is then read, see runGenerate.)
 */
const surplusIds = computed<Set<string>>(() => {
  if (willGenerate.value || readCount.value === 0) return new Set<string>()
  return new Set(effTextItems.value.map((it) => it.id))
})

const resolvedConfigLabel = computed(() => labelForConfig(resolvedConfigId.value))
/** How many pieces of material the next run would read. */
const readCount = computed(
  () => effImageItems.value.length + effAudioItems.value.length + effVideoItems.value.length
)
/**
 * The runs that read no document: a reading chosen by hand, which takes the
 * pictures, sounds and videos, a song from two texts, which takes those two, and
 * a video laid under a sound, which only joins the two. The cards stay where they
 * lie and carry the same "?" as the words above. The lens reads none either, and
 * stands outside this: it is a press of its own, and the "?" speaks of the next
 * start.
 */
const docsPassedOver = computed(
  () =>
    (manualMedium.value === 'text' && readCount.value >= 1) ||
    (route.value.outputConfigId === HEARTMULA && !!musicRoles.value) ||
    composition.value?.generate === null
)
const surplusStripIds = computed<Set<string>>(() =>
  docsPassedOver.value ? new Set(effDocStrips.value.map((s) => s.id)) : new Set<string>()
)
/**
 * Whether the next run makes a medium at all. Material alone in the circle is
 * READ (runAnalysisOnly): no config is used, no model runs. Everything that
 * names the model has to ask here first — two images with no words came out as
 * a comparison while the box, the run panel and the companion all said Qwen
 * Multi.
 */
const willGenerate = computed(() => !analysisReady.value)
/** What the create box says it will do — and a reading is two operations. */
const createLabel = computed(() => {
  // A chosen frame IS the choice in force, so the slot that shows what is in
  // force shows it — before anything else, and whether or not there is material
  // to read yet. Only an unasked-for reading names the act instead.
  if (readingFrame.value) return labelForConfig(readingFrame.value)
  // Laying a sound under a video runs no model, so the slot names none.
  if (willGenerate.value) return soundUnderVideo.value ? '' : resolvedConfigLabel.value
  return readCount.value === 2 ? t('x2xFlow.readsTwo') : t('x2xFlow.readsOne')
})
const MEDIUM_KEY: Record<MediumId, string> = {
  text: 'x2xFlow.mText',
  image: 'x2xFlow.mImage',
  video: 'x2xFlow.mVideo',
  sound: 'x2xFlow.mSound',
  '3d': 'x2xFlow.m3d',
  code: 'x2xFlow.mCode',
}
function mediumLabel(m: MediumId): string {
  return t(MEDIUM_KEY[m])
}
/**
 * The hover of a medium glyph: which medium it is, and the one thing about it
 * that nothing on the glyph shows, the hold that opens the models. What a
 * click does is not said. The text glyph keeps the bare name: its hold lists
 * the ways of reading, which are no models.
 */
function mediumSign(m: MediumId): SignHint {
  return { head: mediumLabel(m), text: m === 'text' ? '' : t('x2xFlow.holdChooseModel') }
}
/**
 * Many pieces lie on this board at once. The companion can only stand at one,
 * so it stands at the one whose card is open — and at the newest when none is.
 */
watch(inspected, (it) => {
  if (it?.runId) updateSession(it.runId, { mediaType: it.meta?.mediaType || it.kind })
})

/** The short name of ONE config, whatever the surface currently resolves to. */
function labelForConfig(id: string): string {
  // The frames are not in configsByMedium and their ids are backend keys —
  // unnamed here, a German key would stand on screen. The names come from the
  // comparison page's own list, which has named these same five methods, in six
  // languages, since long before this surface could reach them: one method, one
  // name, everywhere.
  if (isReadingFrame(id)) return t(`compare.vlmAnalysis.perspectives.${id}`)
  if (id === SCENE3D) return t('x2xFlow.scene3d.mode')
  for (const list of Object.values(configsByMedium)) {
    const hit = list.find((c) => c.id === id)
    if (hit) return hit.label.replace('\n', ' ')
  }
  return ROUTE_LABELS[id] || id
}
/**
 * Human-readable model name. `fallback` is the config the RUN was sent with —
 * never the one the surface shows now: a model picked by hand while the card
 * was still being computed would otherwise end up on a picture it never made.
 */
function resolveModelName(meta: Record<string, any> | null, fallback?: string): string {
  // Before stage 4 has said anything, the name of the config that WILL run —
  // runConfigId, not resolvedConfigId: with the text medium the latter is a
  // reading frame, and always the first one at that.
  const fb = fallback ? labelForConfig(fallback) : labelForConfig(runConfigId.value)
  if (!meta) return fb
  return meta.display_name || meta.model_file || meta.backend_type || fb
}

const bubblesFor = ref<MediumId | null>(null)
/**
 * Which models are actually installed and reachable. Asked once when the page
 * opens and on every long press, because a backend can come up or fall over
 * while the page stands there. The asking, the twenty seconds between two
 * questions and the rule that a failed check marks nothing stand in
 * composables/useModelAvailability.ts since 2026-09-23, where Mean Images
 * and the model choice of five instruments read the same answer.
 */
const {
  refresh: refreshAvailability,
  missing: modelMissing,
  accountMissing,
  accountParams,
} = useModelAvailability()
/**
 * Why a model cannot be picked, for the hover and for a run that asks for it
 * anyway. A cloud model whose provider holds no key or no credit says that
 * in its own hover sentence; the sentence for a model that is not installed
 * would name a cause that is not the case. It names the provider the
 * config's output chunk sends to, from the availability answer.
 */
function missingText(id: string): string {
  return accountMissing(id) ? t('x2xFlow.accountMissing', accountParams(id)) : t('x2xFlow.modelUnavailable')
}
/**
 * The card beside a model, in the list under a medium glyph and at the model's
 * name in the create box. It says what the t2x page's hover card said:
 * composables/useOutputCards.ts.
 */
const outputCards = useOutputCards()
function cardIds(): string[] {
  return [...Object.values(configsByMedium).flat().map((c) => c.id), ...IMAGE_INPUT_ROUTES.map((r) => r.id)]
}
onMounted(() => outputCards.ensure(cardIds()))
const {
  shown: modelCardShown,
  x: modelCardX,
  y: modelCardY,
  above: modelCardAbove,
  enter: enterModelCard,
  down: pressModelCard,
  up: releaseModelCard,
  leave: leaveModelCard,
  close: closeModelCard,
  keep: keepModelCard,
  dismiss: dismissModelCard,
  consumePress: consumeModelPress,
} = useInfoCard<ChipInfo>()
/** The model the create box names, where it names one that will run. */
const namedModel = computed(() =>
  willGenerate.value && !readingFrame.value && !soundUnderVideo.value ? resolvedConfigId.value : ''
)
/** The card at the model's name. */
const crModelCard = computed(() =>
  namedModel.value
    ? outputCards.infoFor(namedModel.value, locale.value, t, placeRoleId('flow', activeMedium.value))
    : undefined
)
/**
 * The values of the named model that can be set, and what they were set to:
 * shape, size and length (lib/runChoices.ts). Pictures, videos and sounds keep
 * their own, and a model that has no such step runs on its own value. They hold
 * for as long as the page stands. While the list is open, the card of the model
 * does not come up over it by itself.
 */
const paramsOpen = ref(false)
const paramsChip = ref<HTMLElement | null>(null)
const chosen = reactive<Record<'image' | 'video' | 'sound', Chosen>>({ image: {}, video: {}, sound: {} })
const paramRows = computed(() => {
  const choices = outputCards.choicesOf(namedModel.value)
  return rowsOf(choices, choices ? chosen[kindOf(choices)] : {}, auth.outputLimits)
})
function chooseParam(name: ChoiceName, value: ChoiceValue) {
  const choices = outputCards.choicesOf(namedModel.value)
  if (!choices) return
  const own = chosen[kindOf(choices)]
  // Back at the model's own value is not chosen: the next model has another.
  if (value === choices[name]?.default) delete own[name]
  else own[name] = value
}
function onModelChip() {
  // The press that held the name opened its card and ends here.
  if (consumeModelPress()) return
  closeModelCard()
  bubblesFor.value = null
  paramsOpen.value = !paramsOpen.value
}
/** Its hover where no card stands: a reading says what happens to the
    material, a frame what it looks at (the frame's hint in the list), and a
    model whose card has not come, or whose question failed, its full name. */
const crModelTitle = computed(() => {
  if (!willGenerate.value) return t('x2xFlow.readsMaterialHint')
  if (soundUnderVideo.value) return undefined
  const frame = readingFrame.value || (isReadingFrame(resolvedConfigId.value) ? resolvedConfigId.value : '')
  if (frame) return t(`x2xFlow.frameHint.${frame}`)
  return crModelCard.value ? undefined : resolvedConfigLabel.value
})

/** The names as the shared component takes them. */
const bubbleOptions = computed<FlowBubble[]>(() => {
  const m = bubblesFor.value
  if (!m) return []
  const out: FlowBubble[] = configsFor(m).map((c) => {
    // A route whose input is an image stands here like every other name, with
    // or without a picture in the ring. Picked with too few pictures it does not
    // run — the automatic route does (resolveRoute), and the create box names
    // that one. Striking it through would say the choice cannot be made, when
    // what is true is that it waits for a picture.
    return {
      id: c.id,
      label: c.label.replace('\n', ' '),
      // The only thing that really cannot be picked is a model that is not
      // answering. Otherwise the entry's own hint, which only the reading
      // frames carry — a frame's name says the method, not where it comes from
      // or what it looks at.
      title: modelMissing(c.id) ? missingText(c.id) : c.hint || undefined,
      disabled: modelMissing(c.id),
      info: outputCards.infoFor(c.id, locale.value, t, placeRoleId('flow', m)),
    }
  })
  // The way back. A pick holds, and until now the single thing that released it
  // was uploading an image — a gesture nobody performs in order to undo a
  // choice. It stands in the list the choice was made in.
  if (manualModel.value !== null || manualMedium.value !== null) {
    out.unshift({ id: null, label: t('x2xFlow.modelAuto'), title: t('x2xFlow.modelAutoHint') })
  }
  return out
})
const bubblesStyle = computed(() => {
  const r = rect(RMAP.create)
  return { left: `${r.left}px`, top: `${r.top + r.height + 6}px` }
})
const paramsStyle = computed(() => {
  const r = rect(RMAP.create)
  return { left: `${r.left + r.width / 2}px`, top: `${r.top + r.height + 6}px` }
})
// Same left/top-below-node geometry as bubblesStyle, anchored to RMAP.gen.
const genPromptStyle = computed(() => {
  const r = rect(RMAP.gen)
  return { left: `${r.left}px`, top: `${r.top + r.height + 6}px` }
})
// The reserved rectangle hugs the three boxes with a flexible width, so only it
// — not the whole top band — is locked out of the canvas. It lives inside
// .fl-map and shares its coordinate space, so rect() drives it directly.
const lockRectStyle = computed(() => {
  const a = rect(RMAP.create)
  const b = rect(RMAP.output)
  const pad = 8
  return {
    left: `${a.left - pad}px`,
    top: `${a.top - pad}px`,
    width: `${b.left + b.width - a.left + pad * 2}px`,
    height: `${Math.max(a.height, b.height) + pad * 2}px`,
  }
})

// The map is an absolute overlay, so the canvas now fills the view from y = 0 —
// whereas the material's coordinates were laid down when the canvas began *below*
// the map band. Without a matching vertical offset every piece rides up over the
// three boxes ("sitzt zu hoch"). That offset is exactly the band the map used to
// reserve as an in-flow row: its height + the 10px it sits from the top + the
// 10px it kept below + the old default pan of 40 == mapHeight + 60. Read the
// height straight off the laid-out map in a rAF — which runs *after* layout, so
// clientHeight is real, unlike rect() read in a nextTick (measured 0, bailed).
function frameBelowMap(tries = 20) {
  const h = mapEl.value?.clientHeight ?? 0
  if (h <= 0) {
    if (tries > 0) requestAnimationFrame(() => frameBelowMap(tries - 1))
    return
  }
  pan.y = h + 60
  // The view has only now come to rest, and with it the world coordinates the
  // prompt box of a fresh surface is laid in. Only the first time: "1:1" brings
  // the view back, and leaves the signs and the box where they lie.
  if (framed) return
  framed = true
  void nextTick(reHome)
}
function resetView() {
  resetViewBase()
  frameBelowMap()
}
// The same press-and-hold the preset circles use to show their name.
const { start: beginHold, cancel: endHold, consumeHeld } = useHold<MediumId>((m) => {
  bubblesFor.value = m
})
/** The card at a sign of the page: a head word and one short line. */
interface SignHint { head?: string; text: string }
const {
  shown: signShown,
  x: signX,
  y: signY,
  above: signAbove,
  enter: enterSign,
  leave: leaveSign,
  close: closeSign,
} = useInfoCard<SignHint>()
function leaveMedium() {
  endHold()
  leaveSign()
}
/** Every sign of the page that carries `data-hint` shows that line in the
    platform's card. One listener on the page root serves them all, so a sign
    needs the attribute and nothing else; the browser's own tooltip, which came
    late or not at all, is not used on this page. */
function hintOwner(t: EventTarget | null): HTMLElement | null {
  return t instanceof Element ? t.closest<HTMLElement>('[data-hint]') : null
}
function hintOver(e: PointerEvent) {
  const el = hintOwner(e.target)
  if (!el || el === hintOwner(e.relatedTarget)) return
  const text = el.dataset.hint
  if (text) enterSign({ text }, e, el)
}
function hintOut(e: PointerEvent) {
  const el = hintOwner(e.target)
  if (el && el !== hintOwner(e.relatedTarget)) leaveSign()
}
/** A sign that is picked up takes its card down: the card would stand where the
    sign no longer is. */
function grabSign(e: PointerEvent, obj: { x: number; y: number }) {
  closeSign()
  startPointDrag(e, obj)
}
function startHold(m: MediumId) {
  closeSign()
  void refreshAvailability()
  outputCards.ensure(cardIds())
  beginHold(m)
}
function favMediaType(it: AsmItem): FavoriteItem['media_type'] {
  if (it.meta?.mediaType === 'music') return 'music'
  if (it.meta?.mediaType === 'composition') return 'composition'
  if (it.kind === 'audio') return 'audio'
  if (it.kind === 'video') return 'video'
  // A sketch is its source text, and that is what the run holds. The still on
  // the card is drawn by this browser and lies in no run folder: kept as a
  // picture, the star was refused and sprang back under the finger.
  if (it.kind === 'code') return it.codeKind === 'tonejs' ? 'tonejs' : 'p5'
  if (it.kind === '3d') return '3d'
  return 'image'
}
function toggleItemFav(it: AsmItem) {
  if (!it.runId) return
  void favStore.toggleFavorite(it.runId, favMediaType(it), deviceId, 'anonymous', 'x2x_flow')
}
function toggleInspectedFav() {
  if (inspected.value) toggleItemFav(inspected.value)
}
/** The piece onto paper, the platform's way (lib/printMedia.ts). */
function printItem(it: AsmItem) {
  printMedia(it.src, { runId: it.runId, kind: favMediaType(it) })
}
function printInspected() {
  if (inspected.value) printItem(inspected.value)
}
/**
 * Save the piece: the file at its served address. A sketch is saved as the
 * run's own file, which carries the AI-origin disclosure in its header; the
 * text on the card is the model's answer as it came, without it. A sketch with
 * no run has only that text, and its name says so (`_ai_generated`).
 */
function downloadItem(it: AsmItem) {
  if (it.kind === 'code') {
    const name = `sketch_${it.runId || it.id}.js`
    if (it.runId) {
      void downloadMedia(`/api/media/${it.codeKind === 'tonejs' ? 'tonejs' : 'p5'}/${it.runId}`, name)
    } else {
      downloadBlob(new Blob([it.text || ''], { type: 'text/javascript' }), unmarkedName(name))
    }
    return
  }
  if (!it.src) return
  void downloadMedia(it.src, mediaFileName('flow', [runStem(it.runId || it.id)], mediaExtension(it.kind)))
}
function downloadInspected() {
  if (inspected.value) downloadItem(inspected.value)
}
/**
 * What stands beside the piece in the layer: the record its fall captured
 * (`meta`), or the source a perspective looked up. An upload has neither and
 * stands alone. Handing on is off — the piece already lies on this table. The
 * AI marking is read out of the file by the back itself, from the run and
 * the kind: `src` is the served upload the run reads, not the run's own file.
 */
/**
 * Which runs on the board carry a star: the store's own set (`keptRunIds`),
 * the one `isFavorited` reads, as a single lookup because the back of every
 * card asks it on every frame of a pan. Until 2026-12-07 this was derived here
 * from the list alone, and a run starred while the strip showed "All" stays
 * out of the list: the star was saved and stayed dark, and the next press
 * took it back.
 */
const favRunIds = computed(() => favStore.keptRunIds)
function backFor(it: AsmItem): MediaBack | null {
  if (it.source) return { source: it.source }
  if (!it.meta && !it.runId) return null
  // The words as they were written, what Prompt Interception made of them and
  // what the adaption made for the model: each stands apart where the run had
  // it, and the words that went to the model stand last. A run that changed
  // nothing has one text, which keeps its plain name.
  const m = it.meta
  const staged = !!(m?.intercepted || m?.adapted)
  const lastStage = m?.adapted ?? m?.intercepted
  return {
    mediaType: favMediaType(it),
    runId: it.runId ?? null,
    isFavorited: !!it.runId && favRunIds.value.has(it.runId),
    original: staged ? m?.original : undefined,
    originalLabel: t('x2xFlow.backOriginalLabel'),
    intercepted: m?.intercepted,
    interceptedLabel: t('x2xFlow.backInterceptedLabel'),
    adapted: m?.adapted,
    adaptedLabel: t('x2xFlow.backAdaptedLabel'),
    prompt: staged && m?.prompt === lastStage ? undefined : m?.prompt,
    configId: it.meta?.config,
    perspective: it.meta?.preset,
    loras: it.meta?.loras,
    safety: it.meta?.safety,
  }
}
const inspectedBack = computed<MediaBack | null>(() =>
  inspected.value ? backFor(inspected.value) : null
)

function onMediumClick(m: MediumId) {
  if (consumeHeld()) return
  manualMedium.value = m
  manualModel.value = null
  bubblesFor.value = null
}
function pickModel(id: string | null) {
  // null is the entry that hands the choice back to the surface.
  if (id === null) {
    clearManualChoice()
    bubblesFor.value = null
    return
  }
  // A model belongs to a medium: picking one pins both, so the resolved config
  // can never disagree with the medium the glyphs show.
  if (bubblesFor.value) manualMedium.value = bubblesFor.value
  manualModel.value = id
  bubblesFor.value = null
}
onBeforeUnmount(endHold)

// --- Flow run: interception (SSE) then generation, triggered from the node ---
const {
  generationProgress,
  previewImage,
  isExecuting,
  currentStage,
  modelMeta,
  encodingInfo,
  genStep,
  genTotalSteps,
  genPhaseName,
  queuePosition,
  queueWaitS,
  deviceBusy,
  busyMedium,
  checkDeviceActive,
  showTranslatedStamp,
  safetyChecks,
  stage3Model,
  executeWithStreaming,
  cancelGeneration,
  reset: resetStream,
} = useGenerationStream()

/**
 * How long until this run reaches the card, in words.
 *
 * Empty when the gate has no measurement for what is queued — before a model
 * has run a few times, and while its runs still sit too far apart to have a
 * middle, there is nothing to derive a minute from, and an invented number is
 * worse than none. Rounded to five seconds below a minute and to whole minutes
 * above it: the estimate is not accurate to the second and must not look as if
 * it were. The rounding decides the branch, not the raw value — otherwise 88
 * seconds reads "about 90 s" and 90 seconds reads "about 2 min", two names for
 * one duration, one of them a third too long.
 */
const durationLabel = (s: number | null | undefined) => durationWords(t, s)
const queueWaitLabel = computed(() => queueWaitWords(t, queueWaitS.value))
/**
 * The same figure for the step card, which is 96px wide and has room for a
 * number and a unit, not for a sentence.
 */
const queueWaitShort = computed(() => {
  const p = waitParts(queueWaitS.value)
  if (!p) return ''
  if (p.unit === 'h') {
    return p.m
      ? t('x2xFlow.queueWaitShortH', { h: p.n, m: p.m })
      : t('x2xFlow.queueWaitShortHOnly', { h: p.n })
  }
  return p.unit === 's'
    ? t('x2xFlow.queueWaitShortS', { n: p.n })
    : t('x2xFlow.queueWaitShortMin', { n: p.n })
})

/**
 * The run this device already has, named by what it is making. The medium is
 * the one the backend recorded for that run; where it did not, the line says
 * the same thing without naming it.
 */
const BACKEND_MEDIUM: Record<string, MediumId> = {
  text: 'text', image: 'image', video: 'video',
  audio: 'sound', music: 'sound', sound: 'sound',
  '3d': '3d', code: 'code',
}
const deviceBusyLine = computed(() => {
  const id = BACKEND_MEDIUM[busyMedium.value]
  return id
    ? t('mediaInput.deviceBusy', { medium: mediumLabel(id) })
    : t('mediaInput.deviceBusyPlain')
})

/**
 * Who holds the run on this device — asked before the box is offered, never
 * after a press. Only the backend knows it, so only the backend is asked: on
 * arrival and whenever this window comes back to the front, and while the
 * answer is yes the stream polls every 3 s and clears itself when the other run
 * ends. Nothing here keeps a state of its own that somebody would have to reset.
 */
function askDeviceRun() {
  if (isExecuting.value) return
  void checkDeviceActive(deviceId)
}
function onWindowVisible() {
  if (document.visibilityState === 'visible') askDeviceRun()
}
onMounted(() => {
  askDeviceRun()
  document.addEventListener('visibilitychange', onWindowVisible)
})
onBeforeUnmount(() => document.removeEventListener('visibilitychange', onWindowVisible))

const interceptionActive = ref(false)
const safetyState = ref<'idle' | 'running' | 'passed' | 'blocked'>('idle')
/**
 * The block message of the run that was stopped: where, on which text, and
 * why. Its checkpoint keeps a picture the platform refused from reading as a
 * refused prompt — the box would tell the reader to reword what was never the
 * subject.
 */
const blockMessage = ref<SafetyBlock | null>(null)
const generationErrorMessage = ref('')
/**
 * What a run that did not come back says. Three refs, one face:
 * `generationErrorMessage` is the CAUSE, stated, in red, and it is the box's
 * body as before; `genFailAction` is the one thing to DO about it, grey, under
 * the cause; `genFailDetail` holds the whole sentence and the engine's own
 * words for the hover.
 *
 * The cause has ONE line of 127 px and is clamped to it — every wording is
 * measured against that width. The instruction below may take two lines, and
 * where it does the model name steps aside (`giCrowded`) instead of the cause
 * being cut. Whatever does not fit is in the hover, not cut off on the surface.
 *
 * The instruction hangs on the reason by its very text. Anything else that
 * writes the body — the next run, a stop, one of the older messages that
 * already carries its own instruction — lets the instruction and the engine's
 * words fall away with it, so no instruction can outlive its failure.
 */
const genFail = ref<{ why: string; act: string; detail: string } | null>(null)
const genFailShown = computed(
  () => !!genFail.value && genFail.value.why === generationErrorMessage.value
)
const genFailAction = computed(() => (genFailShown.value ? genFail.value!.act : ''))
const genFailDetail = computed(() => (genFailShown.value ? genFail.value!.detail : ''))

/**
 * The box says what to do, never what the engine said: `Step step_1_… failed:
 * Backend error: …` was standing on the surface of a workshop table.
 *
 * The class comes from the platform's one classifier. Two of the classes are
 * not the doing of the person at the surface — the service is not reachable, or
 * what was asked for is not installed here — and there the instruction depends
 * on who is looking: a participant passes it on, an educator or admin IS the
 * addressee and reads the cause alone. The text-instead-of-picture case keeps
 * its own long sentence, which already says what to do.
 */
/**
 * What to do about a card that is busy — which depends on how long it will be.
 * A training holds it for hours and a queue for minutes, and "try again" is an
 * answer only to the second.
 */
function busyAction(busy?: BusyNote): string {
  if (!busy) return t('generationError.startAgain')
  const time = durationLabel(busy.remaining_s)
  if (busy.reason === 'long_hold') {
    return time
      ? t('generationError.trainingLeft', { time })
      : t('generationError.trainingUnknown')
  }
  if (busy.reason === 'queue_full' && busy.waiting) {
    return time
      ? t('generationError.queueWaitAct', { n: busy.waiting, time })
      : t('generationError.queueWaitingAct', { n: busy.waiting })
  }
  return t('generationError.startAgain')
}

function failRun(raw: string, kind?: GenerationErrorType, busy?: BusyNote) {
  const type: GenerationErrorType = kind ?? classifyError(raw || '')
  const passOn = auth.isParticipant || !auth.isAuthenticated
  let act = ''
  let why = ''
  let full = ''
  if (type === 'offline') {
    act = passOn ? t('generationError.tellLeader') : ''
    why = t('generationError.causeUnreachable')
    full = t('generationError.serviceSilent')
  } else if (type === 'missing') {
    act = passOn ? t('generationError.takeAnother') : ''
    why = t('generationError.causeNoModel')
    full = t('generationError.notHere')
  } else if (type === 'no_key') {
    act = passOn ? t('generationError.tellLeader') : ''
    why = t('generationError.causeNoKey')
    full = t('generationError.noKey')
  } else if (type === 'local_failed') {
    act = passOn ? t('generationError.tellLeader') : ''
    why = t('generationError.causeLocalModel')
    full = t('generationError.localSilent')
  } else if (type === 'busy') {
    // The cause is the state the gate named, and the instruction is measured
    // against it. Both used to be one sentence for four different states.
    why = t(busyCauseKey(busy ?? { reason: 'busy' }))
    act = busyAction(busy)
    full = t('generationError.busy')
  } else if (type === 'text_not_image') {
    // The platform's own sentence, and long by design: it explains why a prompt
    // that reads like a story is continued as one. It stays whole in the hover.
    why = raw || t('generationError.unknown')
  } else {
    act = t('generationError.startAgain')
    why = t('generationError.causeAborted')
    full = t('generationError.brokeOff')
  }
  generationErrorMessage.value = why
  genFail.value = { why, act, detail: [full, raw].filter(Boolean).join('\n') }
}

/**
 * How many lines the body may draw. The box rides the stage's scale, the type
 * rides the viewport: on a small stage the three lines it was fixed at do not
 * fit the space that is left, and the third one was cut through the middle of
 * its glyphs. So the count is read off the space itself, and the last line the
 * box shows is a whole one.
 */
const giBodyEl = ref<HTMLElement | null>(null)
const giLines = ref(3)
let giRO: ResizeObserver | null = null

/**
 * An instruction that needs a second line gets it from the model name, and only
 * then: measured at the instruction itself, because whether it wraps depends on
 * the language, not on the class of the failure. Hiding the name does not change
 * the instruction's width, so this settles in one pass.
 */
const giActEl = ref<HTMLElement | null>(null)
const giCrowded = ref(false)
let giActRO: ResizeObserver | null = null
watch(giActEl, (el) => {
  giActRO?.disconnect()
  giActRO = null
  if (!el) {
    giCrowded.value = false
    return
  }
  giActRO = new ResizeObserver(() => {
    const lh = parseFloat(getComputedStyle(el).lineHeight)
    if (!lh) return
    giCrowded.value = el.scrollHeight > lh * 1.5
  })
  giActRO.observe(el)
})
onBeforeUnmount(() => giActRO?.disconnect())
/**
 * Watched at the element, not at the state that changes it. The box arrives at
 * its resting size through a CSS transition out of the wide run card, and no
 * reactive source fires when it gets there — a count taken from the state alone
 * kept the wide card's value and cut the resting box's last line in half again.
 */
watch(giBodyEl, (el) => {
  giRO?.disconnect()
  giRO = null
  if (!el) return
  giRO = new ResizeObserver(() => {
    const lh = parseFloat(getComputedStyle(el).lineHeight)
    if (!lh) return
    giLines.value = Math.max(1, Math.floor(el.clientHeight / lh))
  })
  giRO.observe(el)
})
onBeforeUnmount(() => giRO?.disconnect())
const mediaUrl = ref('')
const mediaType = ref('')
// A composition runs over POST (/api/media/compose), so it has no stream.
const directRunning = ref(false)
// The last prompt actually sent to the model, held for the hover overlay on
// the generation node — independent of interceptionResult, which the board
// clears the moment the material text changes.
const lastSubmittedPrompt = ref('')
const genHover = ref(false)
/**
 * The config the run in flight was sent to. The stations name THIS one and not
 * what the table would route to now: material moves while a run runs. Empty
 * between runs, where the live route is the honest answer.
 */
const runningConfigId = ref('')
/**
 * The stream has ended and the piece is not on the table yet. A picture is
 * uploaded back so the pipelines may read it, and over a slow link that is the
 * longest stretch of the whole run. Without this the box drops to its resting
 * face right there: it would accept a second press — which lets go of this very
 * run, and with it a reading that was still to come — and refuse the hold that
 * stops a run.
 */
const settling = ref(false)
/**
 * The flow is making the picture the chosen model reads, and the run is NOT
 * over between the two generations. Without this the box falls back to its
 * resting face while the first picture is still being taken over: it would look
 * idle, accept a second press that kills the chain it just started, and refuse
 * the hold that stops a run — for as long as an upload takes.
 */
const provisioning = ref(false)
/** The run is taking the pictures of the 3D models it reads (takeMeshPictures). */
const takingPictures = ref(false)
const busy = computed(
  () =>
    interceptionActive.value ||
    isExecuting.value ||
    // Another window on this device already holds the run. The box does not
    // take a press it knows the backend would refuse: a refusal that arrives
    // after the press is an explanation nobody asked for, and there is nothing
    // here that a learner did wrong.
    deviceBusy.value ||
    directRunning.value ||
    settling.value ||
    provisioning.value ||
    takingPictures.value ||
    analyzing.value ||
    adapting.value
)
// An image still uploading, or one that failed to, is material the run would
// have to ignore. The flow waits or refuses rather than dropping it.
// Material alone in the circle -- no words, no perspective, nothing picked by
// hand: the run reads instead of making. One piece is described, two are read
// side by side, three or more one after another (runAnalysisOnly does all
// three, and names what it did).
const analysisReady = computed(() => {
  // Text is not a medium something is made IN, it is the medium a reading
  // comes out as. Chosen, it says: read what lies here — however much, and
  // whatever else is written in the ring.
  if (manualMedium.value === 'text') return readCount.value >= 1
  return (
    !effCombinedText.value.trim() &&
    !composition.value &&
    zoneChain.value.length === 0 &&
    readCount.value >= 1 &&
    // A picked model or medium is a request to MAKE something of this material.
    // Without this the pick was discarded: Qwen Edit on a single image ran a
    // description of it, because reading came first and never asked. Reading
    // stays reachable on its own — the mark on the circle does nothing else.
    // (This also covers readMaterialAsPrompt, which needs a hand pick to be true.)
    manualModel.value === null &&
    manualMedium.value === null
  )
})
/**
 * The frame this reading is held in, or '' for the plain one. Only a chosen
 * text medium sets a frame: a reading that happened by itself, because nothing
 * else could be made of the material, keeps reading as it always did.
 */
const readingFrame = computed(() =>
  manualMedium.value === 'text' ? (manualModel.value ?? defaultConfigFor('text')) : ''
)
// The model in the box can change under a resting pointer: the medium follows
// the words as they are typed. A card that stands then names the new model, or
// goes where there is none. It stands here, below `analysisReady` and
// `readingFrame`: a watch reads its source at once, and `crModelCard` reads
// both, `analysisReady` through `willGenerate`. Above them the setup throws and
// the page stays empty (bb33dc01).
watch(crModelCard, (card) => {
  if (modelCardShown.value === null) return
  if (card) modelCardShown.value = card
  else closeModelCard()
})
/**
 * Nothing here says what to make: no words, no composition, no perspective on
 * the material, and neither of the two paths that make the material speak for
 * itself (a reading, or a reading used as the prompt).
 *
 * Since material without words is always read — whatever model is in force —
 * this now amounts to: nothing lies in the ring at all. It is the resting state
 * of an empty ring, whatever lies on the table around it, not a judgement about
 * a constellation.
 */
const nothingToRunFrom = computed(
  () =>
    (!effCombinedText.value.trim() &&
    !composition.value &&
    !analysisReady.value &&
      !readMaterialAsPrompt.value &&
      !(toStudio.value && (ringThings.value.length > 0 || scene3dList.value.length > 0)) &&
      !(readCount.value > 0 && zoneChain.value.length > 0))
)
// The flow always makes something — that is what it is for. What can stop a
// press is therefore only what the surface CANNOT resolve by choosing: a run
// already going, an upload still in flight or broken, and an empty ring. A
// model whose input picture is missing is not on that list — the pick gives way
// to automatic routing (resolveRoute). Nor is material without words: it gets
// read (see readMaterialAsPrompt).
const canRun = computed(
  () =>
    !nothingToRunFrom.value &&
    !busy.value &&
    !effUploadsPending.value &&
    !effUploadsFailed.value
)
// Reaching Stage 4 means the check passed — it is the only way through.
watch(currentStage, (s) => {
  if (s === 'stage3') safetyState.value = 'running'
  else if (s === 'stage4') safetyState.value = 'passed'
})

/**
 * The generation node has three faces: a triangle at rest, a pulse while the
 * language model rereads the material, and the run's card from Stage 3 on.
 * A successful run hands the node back to the triangle, and so does a run that
 * was stopped; the card holds only while the run works and when it ends
 * blocked or in error. The record of a finished inference belongs to the media
 * object itself (flipback, planned).
 */
const genPhase = computed<'idle' | 'pulse' | 'info'>(() => {
  if (interceptionActive.value) return 'pulse'
  if (
    takingPictures.value ||
    isExecuting.value ||
    directRunning.value ||
    settling.value ||
    provisioning.value ||
    adapting.value ||
    analyzing.value ||
    safetyState.value !== 'idle' ||
    generationErrorMessage.value
  )
    return 'info'
  return 'idle'
})

const activeTarget = computed<NodeId | null>(() => {
  if (interceptionActive.value || currentStage.value === 'stage3') return 'gen'
  if (currentStage.value === 'stage4') return 'output'
  return null
})

// ---------- Page context: what this page is, and what lies on it now ----------
// The same spine every other view registers on (setPageContext -> formatForLLM).
// Without it the chat and the platform voice are handed a route path and
// nothing else, and the page gets described from nowhere.
const pageContext = computed<PageContext>(() => ({
  activeViewType: 'x2x_flow',
  pageDescription:
    'Der x2x-Fluss. Oben stehen drei Knoten nebeneinander: der erste Knoten (die sechs Medienzeichen Bild, Video, Klang, 3D, Code und Text, und das aufgelöste Modell; Text ist das eine Medium, das nicht erschlossen, sondern nur gewählt wird, und bedeutet, dass der Lauf das Material liest, statt etwas zu machen), Generieren (führt die Verwandlung aus und zeigt Prüfung, Fortschritt und Fehler) und Ausgabe (zeigt das fertige Medium). Der lange Druck liegt auf jedem der sechs Medienzeichen und öffnet die Modelle, die für dieses Medium eingetragen sind; bei Text stehen dort die fünf Deutungsrahmen statt eines Modells. In den Listen von Bild und Video stehen zusätzlich die Wege, die ein Bild als Eingang nehmen und dafür ein Bild in der Zone verlangen; aus Bildern ein neues Bild macht Flux 3 Multi, aus einem bis zehn. Ist das Medium Bild von Hand gewählt, zählt ein 3D-Objekt in der Zone als Bild: Der Lauf nimmt es in der Ansicht auf, in die es gedreht ist; ohne diese Wahl liest kein Lauf ein 3D-Objekt. Bei 3D steht neben dem Modell das 3D-Studio: Bilder, Videos und 3D-Objekte in der Zone stehen darin als Objekte, und die Objekte, die der Text nennt, kommen als Bauliste dazu; der Knopf „Manuell bearbeiten“ im ersten Knoten öffnet dasselbe Fenster mit dem, was davon in der Zone liegt. Ein Modell, das die Verfügbarkeitsabfrage als abwesend meldet, steht in der Liste und bleibt unwählbar. Sobald von Hand gewählt wurde, steht „auto" obenan in jeder dieser Listen und gibt die Wahl zurück; ein über Dateiwahl oder Ablegen hereingeholtes Bild gibt sie ebenfalls zurück, außer bei gewähltem Text, ebenso eine Skizze; das gewählte 3D-Studio bleibt bei beiden stehen. Fehlen einer Hand-Wahl hier die Voraussetzungen — etwa ein Weg, der ein Bild verlangt, wenn nur Text in der Zone liegt —, tritt die automatische an ihre Stelle, und der Generieren-Knoten sagt im Ruhezustand, welche genommen wurde; 3D allein bleibt bestehen, weil es dorthin keinen zweiten Weg gibt: dann macht der Lauf zuerst das Bild und daraus das Gitter. Während der Generieren-Knoten läuft, zeigt er die Position in der Warteschlange, meist samt geschätzter Wartezeit, die Zahl der Schritte des Modells, den Fortschritt in Prozent und den Verbrauch, den die Grafikkarte währenddessen meldet, in Watt und Wattstunden, aufgeklappt zusätzlich in Gramm CO₂ — bei einem auswärtigen Dienst steht dort, dass es dafür keine Zahlen gibt, und bei Kompositionsläufen bleibt die Anzeige leer. Solange er aufgeklappt ist und ein lokales Bildmodell läuft, sagt er außerdem, dass die Wörter zu Zahlen werden, und bei einem zu langen Prompt, wie viele davon CLIP nie erreichen. Den Schritt von n zeigt der Ausgabe-Knoten. Ein langer Druck auf den Generieren-Knoten hält einen laufenden Lauf an. Darunter liegt der Tisch, verschieb- und zoombar, auf dem das Material frei liegt. Auf dem Tisch liegt ein grünes Plus; ein Klick darauf fächert die vier Wege auf, Material hereinzuholen — Text, Bild, Skizze, Dokument —, und was dabei entsteht, fällt dorthin, wo das Plus steht; das Plus selbst lässt sich verschieben. Ein Klick auf eine Bildkarte zeigt sie in voller Größe, ein langer Druck dreht sie auf ihre Rückseite; bei Klang und Video führt der Doppelklick zur vollen Größe, während der einfache Klick den Spieler bedient, und eine Quellenkarte öffnet mit einem Klick gleich ihre Rückseite. Eine Skizze öffnet sich zum Lesen, Ändern und erneuten Laufenlassen. Ein hereingeholtes Bild wird auf seinen Inhalt geprüft; ob eine Datei sich selbst als KI-erzeugt ausweist, steht auf der Rückseite der Karten, die aus einem Lauf dieser Plattform stammen. Was in der Zone liegt und beim Weg zum Modell übrig bleibt, wird für diesen Lauf in Worte gelesen und trägt dafür ein Zeichen; bei einem lesenden Lauf trägt überzähliger Text das Zeichen, dass er ungenutzt bleibt. Ergebnisse lassen sich herunterladen, Bilder auch drucken; Klang und Video lassen sich von der Ausgabe auf den Tisch ziehen, die übrigen fallen am Ende des Laufs von selbst dorthin. Der nächste Lauf liest nur, was in der Zone liegt, dem Kreis auf dem Tisch; ist die Zone leer, geht nichts in den Lauf ein, und der Generieren-Knoten lässt sich nicht starten, auch wenn außerhalb Material liegt. Liegt Bild, Klang oder Video dort, steht neben der Zone eine Lupe: sie liest, was gerade gilt, statt etwas zu machen — ein Stück wird beschrieben, zwei werden verglichen, mehr werden nacheinander gelesen und aneinandergehängt; die Lupe liest ohne Perspektive, auch wenn eine im Kreis liegt. Ein Dokument (PDF) fasst die Plattform zusammen; die Karte zeigt Profil, Abschnitte und Glossar, und ein Lauf liest von ihr das Profil, nach dem geschriebenen Text. Solange die Zusammenfassung einer Karte läuft, die ein Lauf lesen würde, lässt er sich nicht starten. Der Knopf unter einem geöffneten Abschnitt legt diesen als eigene Textkarte auf den Tisch. Ein von Hand gewählter lesender Lauf über Bild, Klang oder Video, ein Song aus zwei Texten und das Zusammenlegen von Video und Klang gehen an den Dokumenten vorbei; die Karte trägt dann dasselbe Zeichen wie überzähliger Text. Auch die Lupe liest keine Dokumente. Eine Datei, die die Plattform in derselben Sprache schon zusammengefasst hat, erkennt sie wieder: die Karte zeigt die vorhandene Zusammenfassung, geprüft auf der Stufe dieser Sitzung. Eine Datei, die nur die Wissensbibliothek kennt, geht wieder vom Tisch, und die Stimme sagt, warum. Ein pulsendes Zeichen auf dem Tisch öffnet die Perspektiven; eine Perspektive in der Zone wird im erzeugenden Lauf auf das angewendet, was aus dem Material an Worten geworden ist, mehrere nacheinander in der Reihenfolge, in der sie hineingelegt wurden. Eine Perspektive lässt sich auch selbst schreiben: ein Klick auf ihre Blase öffnet sie zum Lesen und Ändern, und wer angemeldet ist, legt sie unter einem Namen im eigenen Konto ab; eine bereits eigene lässt sich zusätzlich als zweite daneben stellen. Ein Lauf hält fest, welche Perspektive ihn eröffnet hat, und erkennt daran die eigene. Während der Prompt Interception kann eine Perspektive in Wikipedia nachschlagen; was sie fand, liegt danach als eigene Karte auf dem Tisch, die vorn das Wikipedia-Zeichen und den Suchbegriff trägt und auf der Rückseite Sprache, Grund des Nachschlagens, Artikel und Anfangs-Zusammenfassung. Medium und Modell werden aus dem Material erschlossen, nicht ausgewählt; eine Wahl von Hand überschreibt das und wird gehalten. Ein drittes Zeichen auf dem Tisch, ein biegsames Netz über einem starren Gitter, öffnet die LoRAs: Adapter, die über einem Bildmodell aus einer Reihe von Bildern trainiert sind und dessen Ausgabe in Richtung dieser Bilder verschieben, sobald ihr Trigger-Wort im Prompt steht. Angeboten wird, was das Register dieser Sitzung freigibt, in bis zu drei Gruppen: die der Plattform, die des Kurses und die eigenen Trainings; ist nichts freigegeben, sagt die Auswahl das. Das gewählte LoRA liegt als Kachel auf dem Tisch; liegt es in der Zone, lädt der nächste Lauf, der ein Bild macht, es unter dem Modell, das es trägt: die Automatik wählt dieses Modell (heute für jedes LoRA im Register Stable Diffusion 3.5 Large), der Knoten mit den Medienzeichen zeigt neben dem Modell das Netz, der Server stellt das Trigger-Wort dem Prompt voran, wo der Prompt es noch nicht trägt, und die Rückseite der fertigen Karte nennt unter „LoRA“ den Adapter mit seiner Stärke. Ein Klick auf die Kachel öffnet ihre Stärke, 50 bis 100 Prozent der trainierten, voreingestellt 80, daneben Trigger und tragende Modelle; das × entfernt sie. Eine Wahl von Hand bleibt stehen: kann das gewählte Modell das LoRA nicht laden, oder macht der Lauf kein Bild, bleibt die Kachel liegen und trägt das Fragezeichen „für diese Generierung nicht verwendet“; nichts wird unwählbar. Die Perspektive „Cooked Film“ bringt einen eigenen Adapter mit und trägt dafür das Netz an ihrer Blase; unter einem Modell, das ihn nicht trägt, dasselbe Fragezeichen. Welche LoRAs angeboten werden, steht im LoRA-Register der Einstellungen (Admin): Datei, Name, Trigger, tragende Modelle, Freigabe an die Plattform, an einen Kurs oder an niemanden; ein Training von der Seite LoRA Training wird dort eingetragen, bevor es irgendwo angeboten wird.',
  pageContent: {
    // What is written. The chat takes this without the run's check.
    inputText: effWrittenText.value,
    interceptionResult: interceptionResult.value,
    selectedCategory: activeMedium.value,
    // Empty, not the UI word: this is the config slot, and a reading uses none,
    // nor does laying a sound under a video.
    selectedConfig: willGenerate.value && !soundUnderVideo.value ? resolvedConfigLabel.value : '',
    activeModels: willGenerate.value && !soundUnderVideo.value && resolvedConfigId.value ? [resolvedConfigId.value] : [],
    activeRoleId: placeRoleId('flow', willGenerate.value ? activeMedium.value : 'reading'),
  },
}))

watch(
  pageContext,
  (ctx) => {
    pageContextStore.setPageContext(ctx)
  },
  { immediate: true, deep: true }
)

onBeforeUnmount(() => {
  pageContextStore.clearContext(pageContext.value.activeViewType)
  // The companion's run is a module-level singleton. Left standing, it follows
  // the user to the next page and both answers about, and writes into, a run
  // that is no longer on screen.
  clearSession()
})

/**
 * The interception applies every bubble in the zone to what the zone reads —
 * one pass per bubble, in the order they entered, each pass a full
 * three-element interception (task instruction + bubble context + text).
 * No bubble in the zone: user_defined, which the backend owes the user verbatim
 * (meta.passthrough_when_context_empty) — except at the kids and youth filters,
 * where Stage 2 is mandatory and DOES rewrite the text.
 *
 * Whether a picture goes to the model travels with every pass: it decides
 * whether the interception may write a scene of its own at all. Without it, an
 * instruction on a picture ("make a realistic vacation photo out of the drawing")
 * came back as an invented beach, and the image editor rendered the invention
 * instead of the drawing it was handed.
 */
async function runInterception(
  prompt: string,
  token: number,
  onPicture = route.value.maxImages > 0,
  /**
   * What the run was started with. A random perspective is drawn while the
   * chain runs, so its stance is written in here, for the record and the card.
   */
  born: RunOrigin | null = null
): Promise<string> {
  const chain = zoneChain.value
  // No perspective, no interception: the backend owes the text back verbatim,
  // and a box repeating the prompt box would name a step that did not happen.
  if (!chain.length) {
    if (born?.draws) Object.assign(born, { preset: undefined, presetId: 'user_defined', context: '' })
    return runInterceptionStep(prompt, 'user_defined', '', '', onPicture)
  }
  let text = prompt
  // A ring with a random perspective in it at the press: what ran is written
  // into `born`, and that is also a text somebody wrote over the disc before
  // its turn came.
  let drew = !!born?.draws
  const applied: { id: string; name: string; context: string }[] = []
  for (const b of chain) {
    // A chain let go of does not go on to the next perspective.
    if (!live(token)) return text
    // What the last run drew goes when the next draw begins.
    if (b.draws) b.drawn = undefined
    const id = b.configId || 'user_defined'
    let stance = { id, name: ownName(b), context: b.context || '' }
    text =
      (await runInterceptionStep(
        text,
        id,
        b.context || '',
        ownName(b),
        onPicture,
        true,
        b.draws
          ? (drawn) => {
              drew = true
              stance = {
                id,
                name: drawnName(drawn, String(locale.value)) || b.configName,
                context: drawn.context,
              }
              // Written over in the meantime, the disc keeps what was written.
              if (b.draws) b.drawn = drawn
            }
          : undefined
      )) || text
    applied.push(stance)
  }
  if (born && drew) {
    const last = applied[applied.length - 1]
    born.preset = applied.map((a) => a.name).filter(Boolean).join(' → ') || undefined
    born.presetId = last?.id ?? 'user_defined'
    born.context = last?.context ?? ''
    // The boxes of this run carry it, the ones that lie there and the adaption
    // still to come: a run taken up from one of them asks no perspective, and
    // names the stance its words were written under.
    runStance = { preset: born.preset, presetId: born.presetId, context: born.context }
    for (const i of items.value)
      if (i.station && i.run === runOrdinal.value) i.stance = runStance
  }
  return text
}

/**
 * Every Stage 1+2 stream currently open, each as the one call that closes it.
 * A stop needs a handle on them: closing an EventSource is the only way to make
 * the model stop writing into a run the page has already let go of.
 */
const openInterceptions = new Set<() => void>()

/** One Stage 1+2 pass via SSE — resolves with the transformed text. */
function runInterceptionStep(
  prompt: string,
  schema: string,
  context: string,
  perspective: string,
  onPicture = false,
  // A pass under a perspective writes onto the table while it works. A pass
  // without one is a passthrough and has nothing of its own to show.
  onTable = false,
  /** Told the stance the server drew, where the perspective is a random one. */
  onDrawn?: (drawn: DrawnStance) => void
): Promise<string> {
  return new Promise((resolve, reject) => {
    const card = onTable ? fallText('', 'interception') : null
    const feed = card ? feedInto(card) : null
    const base = ''
    const params = new URLSearchParams({
      schema,
      input_text: prompt,
      context_prompt: context,
      enable_streaming: 'true',
      device_id: deviceId,
    })
    // The language of this surface: the server draws the stance of a random
    // perspective and reads it in this one, unless the script of the text names
    // another. A given perspective brings its text along in it.
    if (onDrawn) params.set('user_language', String(locale.value))
    // The text is an instruction on a picture the model gets with it.
    if (onPicture) params.set('image_input', 'true')
    interceptionRunId.value = null
    const es = new EventSource(`${base}/api/schema/pipeline/interception?${params.toString()}`)
    let acc = ''
    let done = false
    const drop = () => {
      if (done) return
      done = true
      es.close()
      openInterceptions.delete(drop)
      feed?.stop()
      closeStationCard(card)
      reject({ stopped: true })
    }
    openInterceptions.add(drop)
    es.addEventListener('connected', (ev: Event) => {
      try {
        interceptionRunId.value = JSON.parse((ev as MessageEvent).data).run_id || null
      } catch {
        /* ignore */
      }
    })
    es.addEventListener('stage_start', (ev: Event) => {
      try {
        const d = JSON.parse((ev as MessageEvent).data)
        interceptionModel.value = d.model || ''
        const drawn = drawnFrom(d.drawn)
        if (drawn) {
          perspective = drawnName(drawn, String(locale.value)) || perspective
          onDrawn?.(drawn)
        }
      } catch {
        /* ignore */
      }
    })
    es.addEventListener('chunk', (ev: Event) => {
      try {
        const part = JSON.parse((ev as MessageEvent).data).text_chunk || ''
        acc += part
        feed?.push(part)
      } catch {
        /* ignore */
      }
    })
    es.addEventListener('complete', () => {
      done = true
      es.close()
      openInterceptions.delete(drop)
      // The stream is over; the box goes on being written until the queue is
      // empty. The run does not wait for that -- the next station has its own
      // box, and the two fill beside each other.
      if (feed) void feed.finish(acc).then(() => closeStationCard(card))
      else closeStationCard(card)
      resolve(acc)
    })
    // A perspective may look things up while it reads — whitelist-only, on
    // Wikipedia — and what it finds goes into its reading. That happened
    // invisibly until now: the events were already on this stream, and nobody
    // listened. Each article lands beside the ring as a card of its own.
    es.addEventListener('wikipedia_lookup', (ev: Event) => {
      try {
        const d = JSON.parse((ev as MessageEvent).data)
        if (d?.status !== 'complete' || !Array.isArray(d.terms)) return
        for (const r of d.terms) {
          // Misses get a card too. The platform's own documentation promises
          // that a lookup shows what was searched for AND what was not found —
          // and after the transform modes were removed this card is the only
          // place any of it is visible.
          if (!r?.term) continue
          dropSource({
            term: String(r.term),
            title: String(r.title ?? r.term),
            url: r.success ? String(r.url ?? '') : '',
            extract: r.success ? String(r.extract ?? '') : '',
            lang: String(r.lang ?? ''),
            perspective,
            why: String(r.why ?? ''),
          })
        }
      } catch {
        /* a malformed lookup event is not worth breaking the run over */
      }
    })

    es.addEventListener('blocked', (ev: Event) => {
      done = true
      es.close()
      openInterceptions.delete(drop)
      let block: SafetyBlock | null = null
      try {
        block = safetyBlockOf(JSON.parse((ev as MessageEvent).data))
      } catch {
        /* ignore */
      }
      feed?.stop()
      closeStationCard(card, false)
      reject({ blocked: true, block })
    })
    es.onerror = (ev: Event) => {
      if (done) return
      done = true
      es.close()
      // The server's `error` event carries the cause (`_error_event`,
      // routes/schema_pipeline_routes.py), and the caller hands it to
      // failRun; a connection that broke or was refused carries no data.
      const d = (ev as MessageEvent).data ? ssePayload(ev as MessageEvent) : null
      const failure = d
        ? {
            raw: typeof d.message === 'string' ? d.message : '',
            ...(d.code === 'gpu_busy' && d.busy
              ? { kind: 'busy' as GenerationErrorType, busy: d.busy as BusyNote }
              : {}),
          }
        : null
      // An EventSource does not say why it was refused; the sign-in may have
      // ended (lib/signInLapse.ts).
      if (!failure) suspectSignIn()
      openInterceptions.delete(drop)
      feed?.stop()
      closeStationCard(card)
      reject(failure ? { failure } : new Error('interception failed'))
    }
  })
}

/**
 * Which model did which step. Both are named by the backend now (the Stage-2
 * stage_start event, the adaption's response) instead of guessed here: a
 * surface that claims to show what is happening must not invent the actor.
 * Empty while nothing has run.
 */
const interceptionModel = ref('')
const adaptionModel = ref('')
/**
 * The text was longer than the model reads and was shortened before the
 * adaption wrote from it. The figure is what the shortened text costs at that
 * model's encoder; null when nothing was taken away. Said in the run band, and
 * nothing is asked.
 */
const condensedTokens = ref<number | null>(null)
/** The run had to read material into words before it could transform them. */
const materialWasRead = ref(false)

/** Stage 3, first half: the stance text is being reformulated for the model. */
const adapting = ref(false)
const analyzing = ref(false)
/** The interception's run — generation continues it, so one action is one record. */
const interceptionRunId = ref<string | null>(null)

const currentSeed = ref<number | null>(null)
const previousPrompt = ref('')
const previousConfig = ref('')
/** The pictures the last run handed to an image model, as their server paths. */
const previousPictures = ref('')
// Kept with the board (`boardRecord`), with the chain's memory below: these
// four are how the automatic tells a repeated press from a new one. Forgotten
// on a reload, the first press after it would draw the page's first seed for a
// prompt it has already drawn it for.

// --- The same objects, unchanged: the chain is not asked again --------------
/**
 * What a press puts to the chain, as one string: the words and the pieces the
 * ring reads, and the perspectives on them in their order. Two presses with the
 * same string ask the chain the same question. What a run lays down falls
 * outside the ring, so the string stands after the run as it stood at the
 * press. A model or medium picked by hand is not in it: a pick changes what
 * the words are adapted FOR, which `ChainWritten.adapted.cfg` answers, and at
 * most how the ring is read, which `readingSig` answers.
 */
const ringSig = computed(() =>
  JSON.stringify({
    words: effTextItems.value.map((i) => [i.station || '', (i.text || '').trim()]),
    documents: effDocTexts.value,
    images: effImageItems.value.map((i) => [i.id, i.path || '']),
    audio: effAudioItems.value.map((i) => i.id),
    video: effVideoItems.value.map((i) => i.id),
    // The preset a perspective runs through, not the key it is kept under:
    // keeping one rewrites the key and nothing that reaches the model.
    chain: zoneChain.value.map((b) => [b.id, b.previewId || b.configId || '', b.context || '']),
  })
)
/**
 * How the ring is read, as one string: whether a picture goes to the model with
 * the words, and which pieces are read into words instead. Both follow the
 * route, and the route follows the medium, the pick and the count; the second
 * follows the ring's outline too. The route infers the medium from the
 * intercepted text as soon as there is one, so the string is taken once the
 * interception has written and compared under that same text: the next press
 * with the same ring reads it as the run left it.
 */
const readingSig = computed(() =>
  JSON.stringify({
    picture: route.value.maxImages > 0,
    read: [...readIntoWordsIds.value].sort(),
  })
)
/** What is picked by hand, as one string: the route follows it as it follows the ring. */
const pickSig = computed(() => (manualMedium.value ?? '') + '|' + (manualModel.value ?? ''))
/** What lies in the ring and what is picked, without the server paths taking a picture writes. */
const ringAtPress = () =>
  JSON.stringify([
    pickSig.value,
    effWrittenText.value,
    effDocTexts.value,
    [...effImageItems.value, ...effAudioItems.value, ...effVideoItems.value].map((i) => i.id),
    zoneChain.value.map((b) => b.id),
  ])
/**
 * What the last chain was asked, and what it wrote. The same objects, unchanged
 * in the ring, do not send the chain off again: a press goes on with the prompt
 * the chain wrote last time, straight to the check and the inference, and the
 * seed automatic draws a new seed for it — one new inference. A
 * model picked since asks the adaption again, for that model, and nothing
 * before it: the interception has nothing to do with the model. A change in
 * the ring, however small, asks the whole chain again.
 */
type ChainWritten = {
  ringSig: string
  /**
   * The runs that went on with this memory: the one that wrote it, and every
   * press since that took its text. Their boxes are its boxes on the table, and
   * a refusal of one of their prompts is a refusal of its text.
   */
  runs: number[]
  /**
   * `readingSig` as the route read the ring once the interception had written:
   * what is read into words, and whether a picture goes with the words. A pick
   * that changes either asks the chain again. Taken THEN, not at the press: a
   * run's own text moves the route, and a string taken before it would compare
   * a text against its own transformation and deny the reuse on every press
   * whose words and transformation the route reads differently.
   */
  reading: string
  /** The words that went into the interception, readings included. */
  inputText: string
  /** What the interception wrote, whole: what `interceptionResult` holds. */
  intercepted: string
  /** The adaption of that for one model, once it has answered. */
  adapted: {
    cfg: string
    /** The intercepted text as it went on, shortened where the model's window asked for it. */
    transformed: string
    finalPrompt: string
    halves: { clip: string; t5: string } | null
    seedKey: string
  } | null
}
const lastChain = ref<ChainWritten | null>(null)
// Kept with the board (`boardRecord`): a new build reloads every open window,
// and the first press after it would otherwise ask the chain again for a ring
// that has not changed. Leaving the page voids it from its last hook, before
// the board is kept for the last time.
/** A chain's memory as a kept board holds it, or null where it is not whole. */
function keptChain(raw: unknown): ChainWritten | null {
  if (!raw || typeof raw !== 'object') return null
  const c = raw as ChainWritten
  if (
    typeof c.ringSig !== 'string' ||
    typeof c.reading !== 'string' ||
    typeof c.inputText !== 'string' ||
    typeof c.intercepted !== 'string'
  )
    return null
  // An adaption short of a field is no adaption: gone on with, the press
  // would send a prompt that is not there. The interception stays.
  const a = c.adapted
  const whole =
    !!a &&
    typeof a.cfg === 'string' &&
    typeof a.transformed === 'string' &&
    typeof a.finalPrompt === 'string' &&
    typeof a.seedKey === 'string' &&
    (a.halves === null ||
      (!!a.halves && typeof a.halves.clip === 'string' && typeof a.halves.t5 === 'string'))
  const runs =
    Array.isArray(c.runs) && c.runs.every((n: unknown) => typeof n === 'number') ? c.runs : []
  return { ...c, adapted: whole && a ? a : null, runs }
}
/** The ring holds what the last chain was asked: a press goes on with what it wrote. */
const chainWritten = computed<ChainWritten | null>(() => {
  const last = lastChain.value
  return last !== null && last.ringSig === ringSig.value && last.reading === readingSig.value
    ? last
    : null
})
/**
 * The pieces the next press reads into words, for the mark on them. A press
 * that goes on with the memory reads nothing: what these pieces say is in the
 * text it goes on with.
 */
const readMarkIds = computed<Set<string>>(() =>
  chainWritten.value ? new Set<string>() : readIntoWordsIds.value
)
/**
 * A box the memory's own runs laid down is still being written. Cut off now,
 * it would show less than the memory holds, and a press going on from the
 * memory would go on from words nobody can see on the table. A box of another
 * run's is cut off without the memory losing its text.
 */
function memoryBoxCut(): boolean {
  const last = lastChain.value
  if (!last) return false
  for (const id of cardFeeds.keys()) {
    const it = items.value.find((i) => i.id === id)
    if (it && it.run !== undefined && last.runs.includes(it.run)) return true
  }
  return false
}
/** The chain has written for this model: the next press with the same ring goes on with it. */
function keepAdapted(
  cfg: string,
  transformed: string,
  finalPrompt: string,
  halves: { clip: string; t5: string } | null,
  seedKey: string
) {
  const last = lastChain.value
  if (last) last.adapted = { cfg, transformed, finalPrompt, halves, seedKey }
}
// Changed and changed back — or reloaded — the ring is again what the last
// transformation describes: the inference reads that text, as it did right
// after the run. The text is watched too: on a reload the watcher that voids
// the text on a changed chain runs in the same flush as this one, in either
// order; run second, it clears what this one restored, and this one runs once
// more on the cleared text.
watch(
  [ringSig, interceptionResult],
  ([sig, text]) => {
    const last = lastChain.value
    if (last && last.ringSig === sig && last.intercepted && !text)
      interceptionResult.value = last.intercepted
  },
  { immediate: true }
)

// --- The run's handoff from the adaption to the model, and the hold on the
// generate node that lets go of a running run ------------------------------
type ImageArgs = {
  input_image?: string
  /** input_image1, input_image2, ...: a multi-image run's pictures, in order. */
  [multiImage: `input_image${number}`]: string | undefined
}
/** The pictures of a multi-image run, under the numbers the backend reads. */
function multiImageArgs(paths: string[]): ImageArgs {
  return Object.fromEntries(paths.map((path, i) => [`input_image${i + 1}`, path]))
}
type RunHandoff = {
  /**
   * What the seed automatic compares this run against, where that differs from
   * the words that go. Empty means the words that go ARE the yardstick.
   */
  seedKey: string
  cfg: string
  imageArgs: ImageArgs
  inputText: string
  transformed: string
  plan: (typeof composition)['value']
  original: string
  /**
   * The frame this run is to be read in once its object exists, or null when
   * the run makes something and that is all. '' is a reading without a frame.
   */
  readFrame: string | null
  /** What was in the ring when this run was started (see finishRun). */
  born0: RunOrigin
}
let stopHoldFired = false

/**
 * The last run was stopped by its user. The word for it stands under the
 * triangle (runCaption) and is no message: a message holds the box in its info
 * face, and that face has no start sign on it. Until 2026-12-18 it was one, and
 * a stopped run left the box without its triangle.
 */
const genStopped = ref(false)

/**
 * A message judges the board as it was. Change the board and the judgement is
 * answered: keeping it would show an old state over the current one — and,
 * because any message keeps the box in its info face, it would take the start
 * control with it and leave nothing to press.
 *
 * The source is the BOARD, and nothing else. `busy` stood in it until
 * 2026-09-05, so that the clearing could be deferred until a run let the box
 * go — and the FALL of `busy` then swept away the judgement that same run had
 * just written. `runMusic` set `blocked` with its reason and its stage, its
 * `finally` lowered `directRunning` one line further down, and by the time the
 * call returned `safetyState` read `idle`, the reason was empty and the surface
 * showed none of it. `failRun` and the torn connection went the same way, and
 * `runCompose` has the same shape. The main path survived only by ORDER —
 * `isExecuting` falls inside `executeWithStreaming`, before `finishRun` writes
 * anything — which is a property of another file, not of this one.
 *
 * With `busy` out of the source no run state can clear a judgement on any path,
 * by design rather than by ordering. It stands until the board really changes,
 * or until the next run, which every entry point clears for itself (beginRun,
 * and the three run functions). Read in the BODY it still holds a run in flight
 * apart from a finished one: `safetyState` reads `running` and `passed` off the
 * stages as they pass, and those belong to the run rather than to the table.
 */
watch(
  () => [
    resolvedConfigId.value,
    readCount.value,
    effCombinedText.value.trim().length,
    zoneChain.value.length,
  ].join('|'),
  () => {
    if (busy.value) return
    generationErrorMessage.value = ''
    genStopped.value = false
    // A refused run judges the board too, and holds the box exactly as an error
    // does. Left standing it hides the reason the NEXT run cannot start.
    safetyState.value = 'idle'
    blockMessage.value = null
  }
)

function onGenClick() {
  // A hold that has just stopped a run ends in a click on this same box.
  if (stopHoldFired) {
    stopHoldFired = false
    return
  }
  void runGenerate()
}

/**
 * The one line under the triangle. The triangle is the start sign and needs no
 * caption; until 2026-11-22 a line here named the next step with its medium
 * ("start the sound generation") and read as a run that had halted. What the
 * box does that nothing on it shows is said instead: resting on it shows the
 * prompt the last run sent. After a stop the line says that the run was
 * stopped, until the board changes or the next run begins.
 */
const stoppedShown = computed(
  () => genStopped.value && !busy.value && genPhase.value === 'idle'
)
const runCaption = computed(() => {
  if (stoppedShown.value) return t('x2xFlow.stopped')
  return !busy.value && lastSubmittedPrompt.value && genPhase.value === 'idle'
    ? t('x2xFlow.hoverShowsPrompt')
    : ''
})

/**
 * Holding the box stops what the box started. The gesture used to START a run
 * held at the prompt; the halt is gone since 2026-09-03, which leaves the hold
 * for the one thing a running box has no room to offer.
 */
const HOLD_MS = 800
/** How far the pointer may travel before the hold counts as given up. */
const HOLD_SLIP = 12
const holdOn = ref(false)
const holdPct = ref(0)
const genStopping = ref(false)
let stopHoldTimer: ReturnType<typeof setTimeout> | null = null
let stopHoldRaf: number | null = null
let stopHoldStart = 0
let stopHoldX = 0
let stopHoldY = 0
/** The box the hold captured the pointer to, so the capture can be given back. */
let holdEl: Element | null = null
let holdPid = -1

const canAbortGen = computed(
  // Holding is the one gesture on this box that lets go of a run.
  () => busy.value && !genStopping.value
)

function startStopHold(e: PointerEvent) {
  // A gesture that ran its course may end nowhere near this box — it shrinks
  // back to its small shape the moment the run ends — so the click that would
  // have cleared the flag never arrives. The next press clears it instead.
  stopHoldFired = false
  // Only the primary button. A right press opens the context menu, which eats
  // the release, and the run would stop under the open menu.
  if (e.button !== 0 || !canAbortGen.value) return
  endStopHold()
  holdOn.value = true
  stopHoldX = e.clientX
  stopHoldY = e.clientY
  stopHoldStart = performance.now()
  // The box changes its own size while a run proceeds — it pulls itself open
  // over its neighbours and back again. Without capture it would slide out from
  // under a perfectly still finger and the hold would be dropped for nothing.
  holdEl = e.currentTarget as Element
  holdPid = e.pointerId
  try {
    holdEl.setPointerCapture(holdPid)
  } catch {
    holdEl = null
  }
  // The clock decides, not the frames: a window that has stopped painting
  // still counts down, so the gesture cannot stall halfway with the box held.
  stopHoldTimer = setTimeout(() => {
    endStopHold()
    // The gesture completed, whatever became of the run. The release that
    // follows belongs to it and must not start anything.
    stopHoldFired = true
    // Asked again here: a run that finished in between is not one to stop.
    if (canAbortGen.value) void abortGeneration()
  }, HOLD_MS)
  const step = (now: number) => {
    stopHoldRaf = null
    if (!holdOn.value) return
    holdPct.value = Math.min(1, (now - stopHoldStart) / HOLD_MS)
    if (holdPct.value < 1) stopHoldRaf = requestAnimationFrame(step)
  }
  stopHoldRaf = requestAnimationFrame(step)
}

function moveStopHold(e: PointerEvent) {
  if (!holdOn.value) return
  // Leaving is measured as travelled distance, not as a boundary crossing: the
  // box may move under a still pointer, and a still pointer has not let go.
  if (Math.hypot(e.clientX - stopHoldX, e.clientY - stopHoldY) > HOLD_SLIP) endStopHold()
}

function endStopHold() {
  if (holdEl) {
    try {
      if (holdEl.hasPointerCapture(holdPid)) holdEl.releasePointerCapture(holdPid)
    } catch {
      /* the pointer is already gone */
    }
    holdEl = null
  }
  if (stopHoldTimer !== null) {
    clearTimeout(stopHoldTimer)
    stopHoldTimer = null
  }
  if (stopHoldRaf !== null) {
    cancelAnimationFrame(stopHoldRaf)
    stopHoldRaf = null
  }
  holdOn.value = false
  holdPct.value = 0
}

/**
 * Which run is the current one. Four things on this page can be running — a
 * reading, a perspective chain into a generation, a composition, a song — and
 * every one of them is a chain of awaits that ends in a write to the panel or a
 * piece falling on the table. A stop moves this number on; each step checks it
 * again before it writes, finds itself let go of, and writes nothing.
 *
 * Without it a stopped run still finished: it said "Stopped." and then laid the
 * picture on the table anyway, and its last step cleared a flag that by then
 * belonged to the run after it.
 */
let genRun = 0
/** Is the run this number belongs to still the one the page is showing? */
const live = (token: number) => token === genRun
/** A run begins: the last one's word is cleared and the next number taken. */
function beginRun(): number {
  generationErrorMessage.value = ''
  genStopped.value = false
  readingRun.value = false
  runResume.value = null
  sourceSlot = 0
  return ++genRun
}
/** This run reads and makes nothing. Set by runAnalysisOnly, cleared above. */
const readingRun = ref(false)
/**
 * What that reading was, frozen when it began. Not createLabel: that one is a
 * live reading of the board, so pulling one of two pictures off the table after
 * a comparison would relabel the finished run a description.
 */
const readingLabel = ref('')
/** Which place below the ring the next source card takes. Per run, not per board. */
let sourceSlot = 0
/**
 * Everything this page was still holding for a run it has let go of. The box
 * goes back to its triangle, and the word that the run was stopped stands
 * under it (genStopped, runCaption).
 */
function stopRunHere() {
  interceptionActive.value = false
  analyzing.value = false
  adapting.value = false
  // A box of the memory's own is cut off mid-word by this stop, and a press
  // going on from the full text would go on from words nobody can see on the
  // table. The next press asks the chain again and writes the box whole.
  if (memoryBoxCut()) lastChain.value = null
  directRunning.value = false
  takingPictures.value = false
  splitting?.abort()
  safetyState.value = 'idle'
  // The perspective's own stream is not the generation stream and nothing else
  // closes it: left open it runs the whole chain to the end, one paid model call
  // per remaining perspective, and writes its result over the next run.
  for (const drop of [...openInterceptions]) drop()
  for (const feed of [...cardFeeds.values()]) feed.stop()
  resetStream()
  genStopping.value = false
  genStopped.value = true
}

/**
 * A generation can only be ASKED to stop, and the backend answers on the run's
 * own stream. It holds the run from the moment that stream opens, and it reads
 * the stop while the checks of stage 3 run and while stage 4 generates. Until
 * 2026-12-18 it read the stop only once the checks had returned, and the box
 * said "stopping" for as long as the translation took.
 *
 * A run that is still in this page's own steps (reading the material, the
 * perspective, the adaption) has no such stream yet: it is stopped here,
 * completely and at once.
 *
 * Past the picture, the picture exists: the run reports what became of it where
 * it resolves, and a finished piece is never thrown away for a late stop.
 */
async function abortGeneration() {
  if (genStopping.value) return
  genStopping.value = true
  const token = genRun
  const asked = await cancelGeneration(deviceId)
  // Taken, and it is this page's own stream that was taken: the run says what
  // became of it where it resolves, and clears the word "stopping" there.
  if (asked && live(token) && isExecuting.value) return
  // Not taken, and the run is already in the stream: the question arrived
  // before the backend had entered the run, or it did not arrive. Ask again
  // until it is taken. The box keeps saying it is stopping, because it is.
  if (!asked && live(token) && isExecuting.value) {
    while (live(token) && isExecuting.value && genStopping.value) {
      await new Promise((r) => setTimeout(r, 400))
      if (!live(token) || !isExecuting.value) break
      if (await cancelGeneration(deviceId)) return
    }
  }
  // Everything else is stopped here: a run that never reached the backend, and
  // one whose cancel took something the page is not watching. A run that ended
  // on its own in the meantime is not stopped — what it brought back stands.
  if (live(token) && busy.value) {
    genRun++
    stopRunHere()
  } else {
    genStopping.value = false
  }
}
/**
 * The run goes from the adaption to its model. Some models are spoken to in
 * two halves: a short caption both CLIP encoders read through their 77-token
 * window, and the long form for T5. With a caption, the two halves go as two
 * halves. Without one (the adaption wrote none for this text) the text goes on
 * its own. It must NOT be given a caption cut from its own opening: the backend
 * puts the caption in front of what T5 reads, so a text of its own first words
 * would arrive saying its beginning twice.
 *
 * Everything that stands after this, finishRun and the wordful reading that
 * makes its object first, hangs off here.
 */
async function sendRun(run: RunHandoff, text: string, caption: string) {
  const longForm = text.trim()
  genStopped.value = false
  generationErrorMessage.value = ''
  const token = ++genRun
  let sendPrompt = longForm || run.original
  if (caption && longForm) sendPrompt = JSON.stringify({ clip: caption, t5: longForm })
  const made = await finishRun(
    sendPrompt,
    run.cfg,
    run.imageArgs,
    run.inputText,
    run.transformed,
    run.plan,
    token,
    run.born0,
    run.seedKey
  )
  // A reading is still a reading: the object was made with these words, and
  // the frame it was asked for reads exactly it.
  if (run.readFrame !== null && made && live(token)) await readMade(made, run.readFrame, token)
}

/**
 * The halves as the BACKEND read them. It takes the adaption apart for its own
 * use and hands the result back beside the raw text; reading that raw text a
 * second time here, with a parser that knows less than the one that already
 * did the work, is how a page ends up showing braces where it promised a text.
 */
function readHalves(j: any): { clip: string; t5: string } | null {
  const tp = j?.triple_prompt
  const clip = typeof tp?.clip === 'string' ? tp.clip.trim() : ''
  const t5 = typeof tp?.t5 === 'string' ? tp.t5.trim() : ''
  return clip && t5 ? { clip, t5 } : null
}

/**
 * The caption for the text that is actually going. Asked of the same adaption
 * that wrote the first one, so it is made the same way — only from the edited
 * text this time. Empty when this text has no two-part form: then it goes on
 * its own, and the model reads it whole. Where the server refused the text or
 * withheld the caption, the block message comes back with it, and the run
 * stops on it.
 */
async function recaption(
  longForm: string,
  cfg: string
): Promise<{ clip: string; block?: SafetyBlock }> {
  try {
    // Streamed, not awaited in one silent POST: a cloud model writes this
    // caption, and where it answers per encoder a second call fits the long
    // half to the encoder window — while the edge in front of this server cuts
    // a request whose origin has sent nothing for about 100 seconds. Every
    // status resolves, because the caption below is taken out of the body
    // whatever the status was, which is how this call already read it.
    const res = await postStreamedRun('/api/schema/pipeline/optimize', {
      input_text: longForm,
      output_config: cfg,
    }, { validateStatus: () => true })
    const block = res.status === 403 ? safetyBlockOf(res.data) : null
    if (block) return { clip: '', block }
    return { clip: readHalves(res.data)?.clip || '' }
  } catch {
    return { clip: '' }
  }
}
/** Every consumed piece is analyzed by its modality model, labeled in table order. */
/**
 * One picture, read — through a frame when one is in force. The text is empty
 * when nothing came back. `block` is the block message where the platform's
 * checks refused the picture or what was read of it: that is no failure to
 * read, and the caller stops the run on it and says so. Both readings go
 * through here: the one over the ring, and the one over a picture the flow has
 * just made for itself.
 */
async function readOneImage(
  path: string,
  lang?: string,
  frame = ''
): Promise<{ text: string; block: SafetyBlock | null }> {
  try {
    // Streamed, not awaited in one silent POST: a vision model has to be loaded
    // before it can look and may stand in the card's queue first, and the edge
    // in front of this server cuts a request whose origin has sent nothing for
    // about 100 seconds. Every status resolves, because the reading below is
    // taken out of the body whatever the status was.
    const res = await postStreamedRun('/api/media/analyze/image', {
      image_path: path,
      ...(lang ? { lang } : {}),
      ...(frame ? { frame } : {}),
    }, { validateStatus: () => true })
    const j = res.data
    const block = res.status === 403 ? safetyBlockOf(j) : null
    if (block) return { text: '', block }
    return {
      text: j?.success && typeof j.analysis === 'string' ? j.analysis.trim() : '',
      block: null,
    }
  } catch {
    // Empty means "not read", and every caller already says that out loud. An
    // exception here would leave runGenerate through the back door instead.
    return { text: '', block: null }
  }
}

/**
 * The intercepted text is a stance, not yet a media prompt: the output config's
 * own adaption instruction reformulates it for the model, and without this step
 * the generation never carries the perspective. THE one place that asks for it.
 * Where the model's maker ships the model that writes the adaption, that one
 * reads the pictures as well, so they go along.
 *
 * What it wrote is thrown on the table as a box of its own, where it can be
 * read, changed and drawn back into the ring. From 2026-09-04 to 2026-11-22
 * no such box fell, while the run's own comment went on saying it did. A second
 * box falls where the text had to be SHORTENED to the model's window — there
 * something was taken away, and the box says in its bar what and how far.
 *
 * Returns null only when the run is no longer this page's; the caller stops
 * then. An adaption that failed comes back with an empty prompt, and the stance
 * text goes as it stands. One the server refused, at the intake or at the
 * result, comes back with its block message, and the run stops on it: going on
 * with the stance text would put another text in the place of the one withheld.
 */
async function adaptFor(
  text: string,
  cfg: string,
  token: number,
  // The picture this model will be handed. False where there is none to hand —
  // and false for the intermediate picture a 3d run makes for itself, which is
  // asked of a text-to-image model precisely because no picture exists yet.
  onPicture = false,
  images: ImageArgs = {}
): Promise<{
  prompt: string
  halves: { clip: string; t5: string } | null
  /** The intercepted text as it was shortened, where it had to be. */
  condensed: string
  /** The block message, where the server refused the adaption. */
  block?: SafetyBlock
  /** An adaption that reads the pictures gave no caption: the run ends here. */
  failure?: { raw: string; kind?: GenerationErrorType; busy?: BusyNote; imageGone?: boolean }
} | null> {
  adapting.value = true
  const readsPictures = Object.keys(images).length > 0
  // This adaption holds the card; Stop closes its stream, and the server ends
  // the prompt with its reader.
  const leave = new AbortController()
  const drop = () => leave.abort()
  openInterceptions.add(drop)
  try {
    // Streamed, for the reason recaption gives — and this one is asked for on
    // EVERY run, so the 100 seconds stood between every generation and its
    // answer.
    const res = await postStreamedRun('/api/schema/pipeline/optimize', {
      input_text: text,
      output_config: cfg,
      ...(onPicture ? { has_input_image: true } : {}),
      ...images,
    }, { validateStatus: () => true, signal: leave.signal })
    const j = res.data
    if (!live(token)) return null
    const block = res.status === 403 ? safetyBlockOf(j) : null
    if (block) return { prompt: '', halves: null, condensed: '', block }
    if (typeof j?.model === 'string') adaptionModel.value = j.model
    condensedTokens.value =
      j?.shortened_to_window === true && typeof j.condensed_tokens === 'number'
        ? j.condensed_tokens
        : null
    // The text was longer than this model reads and was shortened before the
    // adaption wrote from it. Words were taken away, so the shortened text goes
    // on the table under a bar that says exactly that, with the figure it can
    // be checked against.
    const condensed =
      j?.shortened_to_window === true && typeof j.condensed_text === 'string'
        ? j.condensed_text.trim()
        : ''
    if (condensed) {
      const box = fallText(
        '',
        'adaption',
        t('x2xFlow.runCondensed', { n: condensedTokens.value ?? 0 })
      )
      const feed = feedInto(box)
      feed.push(condensed)
      void feed.finish(condensed).then(() => closeStationCard(box))
    }
    if (j?.unchanged === true) {
      const plain =
        j?.success && typeof j.optimized_prompt === 'string' && j.optimized_prompt.trim()
          ? j.optimized_prompt.trim()
          : ''
      return { prompt: plain, halves: null, condensed }
    }
    const p =
      j?.success && typeof j.optimized_prompt === 'string' && j.optimized_prompt.trim()
        ? j.optimized_prompt.trim()
        : ''
    // No body at all: what answered stands in front of this server.
    const kind = j?.code === 'gpu_busy' ? 'busy' : j ? undefined : 'offline'
    const failure =
      readsPictures && !p
        ? {
            raw: typeof j?.error === 'string' ? j.error : `HTTP ${res.status}`,
            kind: kind as GenerationErrorType | undefined,
            busy: j?.code === 'gpu_busy' ? (j.busy as BusyNote) : undefined,
            ...(j?.code === 'image_gone' ? { imageGone: true } : {}),
          }
        : null
    const halves = readHalves(j)
    // The long form is the text this model is handed. Where the adaption
    // splits in two, the short half is a caption OF that text, made from it.
    const written = halves ? halves.t5 : p
    if (written) {
      const box = fallText('', 'adaption')
      const feed = feedInto(box)
      feed.push(written)
      void feed.finish(written).then(() => closeStationCard(box))
    }
    return { prompt: p, halves, condensed, ...(failure ? { failure } : {}) }
  } catch (e: any) {
    if (!live(token)) return null
    const failure = readsPictures ? { raw: e?.message || '' } : null
    return { prompt: '', halves: null, condensed: '', ...(failure ? { failure } : {}) }
  } finally {
    openInterceptions.delete(drop)
    if (live(token)) adapting.value = false
  }
}

/** The object exists; now it is read. */
async function readMade(path: string, frame: string, token: number) {
  analyzing.value = true
  try {
    const { text, block } = await readOneImage(path, undefined, frame)
    if (!live(token)) return
    if (block) {
      safetyState.value = 'blocked'
      blockMessage.value = block
      return
    }
    if (text) fallText(text)
    else generationErrorMessage.value = t('x2xFlow.errAnalyze')
  } finally {
    if (live(token)) analyzing.value = false
  }
}

async function analyzeEffectiveMedia(
  lang?: string,
  // The reading frame, empty for the plain reading. It reaches the image route
  // only: the frames are methods of image interpretation, and sound and video
  // have none, so those two are read as they always were.
  frame = '',
  // The pieces to read, when it is only some of them: a run that generates
  // reads exactly what its route leaves over (readIntoWordsItems). Left out,
  // everything effective in the ring is read.
  only?: { images: AsmItem[]; audio: AsmItem[]; video: AsmItem[] },
  // How many pictures the run hands to the model as input_image1..N. A picture
  // past that count is labelled as read into words (pictureReadingLabel), so
  // that the words of the run do not count it among the model's inputs (#174).
  references = 0
): Promise<{ parts: { label: string; text: string }[]; block: SafetyBlock | null }> {
  // A piece the platform's checks refused ends the reading there, with its
  // block message: the run stops on it rather than going on without it.
  const parts: { label: string; text: string }[] = []
  // Numbered by the picture's place in the material: a picture read here must
  // not carry the number of one that goes to the model as a reference.
  const all = effImageItems.value
  const toRead = (only ? only.images : all)
    .filter((it) => it.path)
    .map((it) => ({ path: it.path!, place: all.findIndex((i) => i.id === it.id) + 1 }))
  const token = genRun
  for (const { path, place } of toRead) {
    if (!live(token)) break
    const { text, block } = await readOneImage(path, lang, frame)
    if (block) return { parts, block }
    if (text) parts.push({ label: pictureReadingLabel(place, references), text })
  }
  const avKinds: ['audio' | 'video', AsmItem[]][] = [
    ['audio', only ? only.audio : effAudioItems.value],
    ['video', only ? only.video : effVideoItems.value],
  ]
  for (const [kind, list] of avKinds) {
    for (let i = 0; i < list.length; i++) {
      if (!live(token)) return { parts, block: null }
      const runId = list[i]?.runId
      if (!runId) continue
      // Streamed, for the reason readOneImage gives: the listening model is
      // loaded on first use and a clip is as long as it is.
      const res = await postStreamedRun('/api/media/analyze/av', {
        run_id: runId, kind, ...(lang ? { lang } : {}),
      }, { validateStatus: () => true })
      const j = res.data
      const block = res.status === 403 ? safetyBlockOf(j) : null
      if (block) return { parts, block }
      if (j?.success && typeof j.analysis === 'string' && j.analysis.trim()) {
        const cap = kind === 'audio' ? 'Audio' : 'Video'
        parts.push({ label: `${cap} ${i + 1}`, text: j.analysis.trim() })
      }
    }
  }
  return { parts, block: null }
}

function joinAnalyses(parts: { label: string; text: string }[]): string {
  return parts.length === 1
    ? parts[0]!.text
    : parts.map((p) => `${p.label}: ${p.text}`).join('\n\n')
}

/**
 * Text falls onto the table exactly as a finished picture, sound or sketch does
 * -- the same ejection (fallImage / fallMedia / fallCode), in text shape. Three
 * things come out this way: a reading, the reading a perspective made, and the
 * adaption made of that for the model. `station` is what the box then calls
 * itself in its bar; without one it is an ordinary prompt box.
 */
function fallText(text: string, station?: AsmItem['station'], title?: string): AsmItem {
  const p = station ? stationPoint(340, 240) : fallPoint(340, 240)
  const it = addText(p.x, p.y)
  it.text = text
  it.w = 340
  it.h = 240
  if (station) {
    it.station = station
    it.run = runOrdinal.value
    if (runStance) it.stance = runStance
  }
  if (title) it.title = title
  return it
}

/**
 * Which run this is on this board. Every box a run lays down is stamped with
 * it, so the reading a perspective made and the adaption made of it are legible
 * as one run's work — and as a different run's than the three boxes beside
 * them.
 */
const runOrdinal = ref(0)
/** What the running run was written under, where its ring holds a random perspective. */
let runStance: RunStance | null = null
// Kept with the board (`boardRecord`), with the boxes it stamps: they come
// back with their numbers, and the chain's memory names its runs by them.
// Counted from nought again, a new run would carry the number of an old box.

// --- The board as it is kept (useFlowBoardStore) ----------------------------
/**
 * Everything the board holds, as one record: the cards, the perspectives, the
 * adapter tiles, the zone, the document strips, the run count, the chain's
 * memory and the automatic's books. A place or an account keeps it on the
 * server, a session without one in the tab.
 */
interface FlowBoardRecord {
  v: 1
  items: AsmItem[]
  bubbles: BoardPerspective[]
  loras: BoardLora[]
  zone: { x: number; y: number; r: number } | null
  strips: SavedSceneStrip[]
  /** The library of the 3D window; absent in a board from before it. */
  scene3dThings?: OwnThing[]
  /** Its build list; absent in a board from before 2026-12-18. */
  scene3dList?: KeptEntry[]
  runOrdinal: number
  lastChain: ChainWritten | null
  /** `pictures` is absent in a board from before 2026-12-18. */
  seed: { seed: number | null; prompt: string; cfg: string; pictures?: string } | null
}

function boardRecord(): FlowBoardRecord {
  return {
    v: 1,
    // Only images that survived the upload are kept: their `src` is a short
    // served URL. An in-flight image still carries its base64 preview; it is
    // restored by re-adding, not by the record. An image laid without its
    // picture stays, marked (`applyBoardRecord`).
    items: items.value.filter(
      (i) => i.kind !== 'image' || (!i.src?.startsWith('data:') && (!!i.path || i.failed === true))
    ),
    bubbles: bubbles.value,
    loras: loraTiles.value,
    zone: { x: Math.round(zone.x), y: Math.round(zone.y), r: Math.round(zone.r) },
    strips: [
      ...sceneStrips.value.map((s) => ({
        docId: s.doc.docId,
        title: s.doc.title,
        job: s.job,
        journalId: s.journalId || deviceId,
        x: s.x,
        y: s.y,
        w: s.w,
        h: s.h,
      })),
      ...unreadStrips,
    ],
    scene3dThings: scene3dThings.value,
    scene3dList: scene3dList.value,
    runOrdinal: runOrdinal.value,
    lastChain: lastChain.value,
    seed: {
      seed: currentSeed.value,
      prompt: previousPrompt.value,
      cfg: previousConfig.value,
      pictures: previousPictures.value,
    },
  }
}

/** The zone as a kept board holds it, or null where it holds none. */
function keptZone(raw: unknown): { x: number; y: number; r: number | null } | null {
  if (!raw || typeof raw !== 'object') return null
  const z = raw as { x?: unknown; y?: unknown; r?: unknown }
  if (!Number.isFinite(z.x) || !Number.isFinite(z.y)) return null
  return { x: z.x as number, y: z.y as number, r: Number.isFinite(z.r) ? (z.r as number) : null }
}

/**
 * Put a kept board on the page, in place of what stands there. A board written
 * by an older or a newer build takes nothing with it that this one cannot draw
 * or run.
 */
async function applyBoardRecord(rec: FlowBoardRecord) {
  const cards = (Array.isArray(rec.items) ? rec.items : []).filter(
    (i) => !!i && typeof i === 'object' && typeof i.id === 'string'
  )
  // An image restored without a server path can never reach a pipeline (it
  // predates the upload, or its upload is gone from the server as well). Show
  // it, mark it, and let the run refuse — do not drop it behind the user's back.
  cards.forEach((i) => {
    if (i.kind === 'image' && !i.path) i.failed = true
  })
  // A board written by a newer build can hold a kind this one cannot render.
  // Dropping it is the only honest handling: shown, it would be an empty box
  // that still counts as something.
  setItems(cards.filter((i) => KNOWN_KINDS.has(i.kind)))
  bubbles.value = (Array.isArray(rec.bubbles) ? rec.bubbles : []).filter(
    (b) => !!b && typeof b === 'object' && typeof b.id === 'string'
  )
  // Before 2026-12-22 a random perspective was drawn at the pick and lay on the
  // table with that text. Its next run draws; until then the disc holds the
  // text as what was drawn last, where it can be read and kept.
  for (const b of bubbles.value) {
    if (b.draws || !INTERCEPTION_PRESETS[b.configId as InterceptionPreset]?.draws) continue
    b.drawn = drawnFrom({ name: null, context: b.context }) ?? undefined
    b.context = ''
    b.draws = true
  }
  bseq = bubbles.value.reduce((m, b) => {
    const n = parseInt(b.id.replace(/^p/, ''), 10)
    return Number.isFinite(n) && n > m ? n : m
  }, 0)
  // The tiles on their own: a tile that does not read back takes nothing of
  // the other kind with it.
  loraTiles.value = (Array.isArray(rec.loras) ? rec.loras : []).filter(
    (l) => !!l && typeof l === 'object' && typeof l.file === 'string' && typeof l.id === 'string'
  )
  lseq = loraTiles.value.reduce((m, l) => {
    const n = parseInt(l.id.replace(/^l/, ''), 10)
    return Number.isFinite(n) && n > m ? n : m
  }, 0)
  zseq = [...bubbles.value, ...loraTiles.value].reduce((m, x) => Math.max(m, x.zoneSeq ?? 0), 0)
  const z = keptZone(rec.zone)
  if (z) {
    zone.x = z.x
    zone.y = z.y
    if (z.r !== null) zone.r = Math.min(ZONE_R_MAX, Math.max(ZONE_R_MIN, z.r))
  }
  scene3dThings.value = (Array.isArray(rec.scene3dThings) ? rec.scene3dThings : []).filter(
    (o) => !!o && typeof o === 'object' && typeof o.id === 'string' && typeof o.src === 'string'
  )
  scene3dList.value = Array.isArray(rec.scene3dList) ? rec.scene3dList : []
  runOrdinal.value = Number.isInteger(rec.runOrdinal) && rec.runOrdinal > 0 ? rec.runOrdinal : 0
  lastChain.value = keptChain(rec.lastChain)
  const books = rec.seed
  if (books && typeof books.prompt === 'string' && typeof books.cfg === 'string') {
    currentSeed.value = typeof books.seed === 'number' ? books.seed : null
    previousPrompt.value = books.prompt
    previousConfig.value = books.cfg
    previousPictures.value = typeof books.pictures === 'string' ? books.pictures : ''
  } else {
    currentSeed.value = null
    previousPrompt.value = ''
    previousConfig.value = ''
    previousPictures.value = ''
  }
  sceneStrips.value = []
  await restoreSceneStrips(
    (Array.isArray(rec.strips) ? rec.strips : []).filter((s) => !!s && typeof s === 'object')
  )
}

/** What a tab kept before 2026-12-08, key by key. */
const LEGACY_BOARD_KEYS = [
  't2i_assemblage',
  't2i_perspectives2',
  't2i_perspectives',
  't2i_loras',
  't2i_zone',
  't2i_scene_strips',
  't2i_last_chain',
  't2i_seed',
  't2i_run_ordinal',
]
function legacyBoardRecord(): FlowBoardRecord | null {
  const read = (key: string): unknown => {
    try {
      return JSON.parse(sessionStorage.getItem(key) || 'null')
    } catch {
      return null
    }
  }
  if (!LEGACY_BOARD_KEYS.some((k) => sessionStorage.getItem(k) !== null)) return null
  return {
    v: 1,
    items: read('t2i_assemblage') as AsmItem[],
    bubbles: read('t2i_perspectives2') as BoardPerspective[],
    loras: read('t2i_loras') as BoardLora[],
    zone: read('t2i_zone') as FlowBoardRecord['zone'],
    strips: read('t2i_scene_strips') as SavedSceneStrip[],
    runOrdinal: Number(read('t2i_run_ordinal')) || 0,
    lastChain: read('t2i_last_chain') as ChainWritten | null,
    seed: read('t2i_seed') as FlowBoardRecord['seed'],
  }
}

/**
 * Another owner's board, or an empty one, in place of the board standing
 * there: a change of course in the header, a board removed on the server
 * (useFlowBoardStore). An empty one gets its prompt box, as on a first visit,
 * and what described the board before goes with it, as when the canvas is
 * cleared.
 */
async function resetBoard(rec: FlowBoardRecord | null) {
  await applyBoardRecord(
    rec ?? { v: 1, items: [], bubbles: [], loras: [], zone: null, strips: [], runOrdinal: 0, lastChain: null, seed: null }
  )
  if (sceneDisposed) return
  perspEdit.value = null
  loraEdit.value = null
  interceptionResult.value = ''
  runResume.value = null
  standRestCard('')
  if (restCard) void nextTick().then(reHome)
}

const flowBoard = useFlowBoardStore<FlowBoardRecord>({
  snapshot: boardRecord,
  apply: applyBoardRecord,
  reset: resetBoard,
  legacy: legacyBoardRecord,
  clearLegacy: () => LEGACY_BOARD_KEYS.forEach((k) => sessionStorage.removeItem(k)),
})
watch(
  [items, bubbles, loraTiles, sceneStrips, scene3dThings, scene3dList, zone, runOrdinal, lastChain, currentSeed, previousPrompt, previousConfig, previousPictures],
  () => flowBoard.changed(),
  { deep: true }
)

/**
 * Material alone in the circle, wordless, without a perspective: the run
 * reads instead of making. One piece is described by its modality model; two
 * are read comparatively (the Compare-Mode gesture) -- per-piece analyses,
 * then one text reads them side by side. The reading falls beside the zone
 * as editable text: material for the next run once it is put into the zone.
 */
async function runAnalysisOnly() {
  const token = beginRun()
  readingRun.value = true
  // The comparison runs at exactly two pieces (see below). Three are read one
  // after another, and calling that a comparison would name something the run
  // does not do.
  readingLabel.value = t(readCount.value === 2 ? 'x2xFlow.readsTwo' : 'x2xFlow.readsOne')
  blockMessage.value = null
  safetyState.value = 'idle'
  analyzing.value = true
  try {
    const single =
      effImageItems.value.length +
        effAudioItems.value.length +
        effVideoItems.value.length ===
      1
    // The reading is for the table: it appears in the system language. The
    // generation path keeps the English original (mediaOnly passes no lang).
    const frame = readingFrame.value
    // `lang: 'system'` asks the backend to translate the reading into the
    // instance language. A framed prompt already writes in it, so asking again
    // would send the text through a model a second time, for nothing, and let
    // it change on the way.
    const { parts, block } = await analyzeEffectiveMedia(
      single && !frame ? 'system' : undefined,
      frame
    )
    if (!live(token)) return
    if (block) {
      safetyState.value = 'blocked'
      blockMessage.value = block
      return
    }
    if (!parts.length) {
      generationErrorMessage.value = t('x2xFlow.errAnalyze')
      return
    }
    let text = joinAnalyses(parts)
    if (parts.length === 2) {
      // A failed comparison still leaves both readings on the table. A refused
      // one stops the run, as every refusal does, and nothing falls.
      let refused: SafetyBlock | null = null
      try {
        // Streamed, for the reason readOneImage gives: one model call with
        // two whole readings in the prompt, and a translation after it.
        const res = await postStreamedRun('/api/media/analyze/compare', {
          parts, lang: 'system', ...(frame ? { frame } : {}),
        }, { validateStatus: () => true })
        const j = res.data
        refused = res.status === 403 ? safetyBlockOf(j) : null
        if (!refused && j?.success && typeof j.comparison === 'string' && j.comparison.trim()) {
          text = j.comparison.trim()
        }
      } catch {
        /* keep the joined analyses */
      }
      if (!live(token)) return
      if (refused) {
        safetyState.value = 'blocked'
        blockMessage.value = refused
        return
      }
    }
    fallText(text)
  } finally {
    // Only this run's own flag: cleared blindly, it would clear the flag of the
    // run that started after this one was let go of.
    if (live(token)) analyzing.value = false
  }
}

/**
 * While the language steps run, the middle box is the one thing happening, and
 * it takes the room of all three: it pulls itself open over its neighbours and
 * shows the run station by station. When the denoising starts it lets go again,
 * because from there on the picture belongs in the box on the right.
 */
const GEN_WIDE: FlowRect = {
  x: RMAP.create.x,
  y: RMAP.gen.y,
  w: RMAP.output.x + RMAP.output.w - RMAP.create.x,
  // Taller than a node: six stations with three lines each do not fit into a
  // node's height. The stage clips at its world box, so .fl-map is opened for
  // this page — the pulled box reaches a little way over the canvas and takes
  // that room back when it retracts.
  h: 170,
}
const genExpanded = computed(
  () =>
    takingPictures.value ||
    analyzing.value ||
    interceptionActive.value ||
    adapting.value ||
    currentStage.value === 'stage3' ||
    (currentStage.value === 'stage4' && generationProgress.value === 0)
)

/**
 * The last two moments, named where they happen: the steps push the noise
 * toward the words, then the decoder turns the numbers into pixels. The
 * diffusers backend and the samplers of a ComfyUI run report steps; a backend
 * that reports none leaves this line empty.
 */
const outPhase = computed(() => {
  if (runPhase.value === 'decode') return t('x2xFlow.outDecode', { medium: mediumLabel(activeMedium.value) })
  if (runPhase.value === 'denoise' && genStep.value > 0 && genTotalSteps.value > 0) {
    return t('x2xFlow.outStep', { k: genStep.value, n: genTotalSteps.value })
  }
  return ''
})
const genRect = computed<FlowRect>(() => (genExpanded.value ? GEN_WIDE : RMAP.gen))
/**
 * The numbers this generation runs with, as the run's sheet carries them
 * (devserver/my_app/services/model_meta.py): the seed, the guidance scale and
 * the step count, one entry each so a narrow box wraps between them. Shown
 * while the generation runs and after it, until the next run begins its
 * language steps; a reading generates nothing and has none. A backend that
 * takes no seed sends none (model_meta.takes_no_seed).
 */
const runParams = computed<string[]>(() => {
  const mm = modelMeta.value as Record<string, any> | null
  if (!mm || readingRun.value) return []
  const stage = currentStage.value
  if (stage !== 'stage4' && stage !== 'complete') return []
  if (analyzing.value || interceptionActive.value || adapting.value) return []
  const parts: string[] = []
  if (mm.seed !== undefined && mm.seed !== null) parts.push(t('x2xFlow.runSeed', { n: String(mm.seed) }))
  if (typeof mm.cfg === 'number') {
    parts.push(t('x2xFlow.runCfg', { n: new Intl.NumberFormat(locale.value).format(mm.cfg) }))
  }
  if (runStepsText.value) parts.push(runStepsText.value)
  return parts
})
const runStepsText = computed(() => {
  const n = (modelMeta.value as Record<string, any> | null)?.steps
  return typeof n === 'number' ? t('x2xFlow.runSteps', { n }) : ''
})
/**
 * The same numbers on the small box, without the step count: the box holds
 * five lines, and with the stamp for a translated prompt a line for the steps
 * cut the phase line off while the run went and took the prompt's last line
 * after it. The phase line counts the steps while the sampler runs; the run
 * panel names them.
 */
const cardParams = computed(() => runParams.value.filter((p) => p !== runStepsText.value))
/**
 * Where in the generation the card is. A ComfyUI run names it by the node
 * executing, 'other' while none is named. The diffusers backend names nothing
 * until it is done, and there the step count tells two phases apart: steps
 * under way are the sampling, the last step reached is the VAE. Before the
 * first step it loads, encodes and applies LoRAs at once, and no line names
 * one of them.
 */
const runPhase = computed(() => {
  if (currentStage.value !== 'stage4') return ''
  if (genPhaseName.value) return genPhaseName.value
  if (genTotalSteps.value <= 0 || genStep.value <= 0) return ''
  return genStep.value >= genTotalSteps.value ? 'decode' : 'denoise'
})
const runPhaseLine = computed(() => {
  switch (runPhase.value) {
    case 'load':
      return t('x2xFlow.phaseLoad')
    case 'encode':
      return t('x2xFlow.phaseEncode')
    case 'encode_images':
      return t('x2xFlow.phaseEncodeImages')
    case 'encode_image':
      return t('x2xFlow.phaseEncodeImage')
    case 'denoise':
      return genStep.value > 0 && genTotalSteps.value > 0
        ? t('x2xFlow.phaseDenoiseStep', { k: genStep.value, n: genTotalSteps.value })
        : t('x2xFlow.phaseDenoise')
    case 'decode':
      return t('x2xFlow.phaseDecode')
    case 'save':
      return t('x2xFlow.phaseSave')
    default:
      return ''
  }
})

/**
 * Which model ran a step, and where it ran. The reading itself is the
 * platform's and stands in lib/modelPlace.ts: the Latent Lab's bar says the
 * same sentence over its own runs, and a second copy of it here is the parallel
 * structure docs/ELEMENT_STRUCTURE_REGISTRY.md forbids. Only `t` is added,
 * which this page has and that module deliberately does not.
 */
function modelLine(m: string): string {
  return sharedModelLine(m, t)
}

const materialLine = computed(() => {
  const parts: string[] = []
  const add = (key: string, n: number) => {
    if (n > 0) parts.push(`${t(key)} ${n}`)
  }
  const docs = docsPassedOver.value || readingRun.value ? 0 : effDocTexts.value.length
  add('x2xFlow.runKindText', effTextItems.value.length + docs)
  add('x2xFlow.runKindImage', effImageItems.value.length)
  add('x2xFlow.runKindSound', effAudioItems.value.length)
  add('x2xFlow.runKindVideo', effVideoItems.value.length)
  return parts.join(' \u00b7 ') || t('x2xFlow.runNothing')
})

/**
 * What the three text encoders actually took in. CLIP's window closes after 77
 * pieces, T5 reads on to 512 — so on a long prompt the tail reaches T5 and
 * never reaches CLIP. The numbers come from the GPU service, which tokenizes
 * the prompt with the model's own tokenizers; nothing here is estimated.
 */
interface EncoderStat {
  line: string
  cut: number
  max: number
}
const encoderStat = computed<EncoderStat | null>(() => {
  const e = encodingInfo.value
  if (!e) return null
  const parts: string[] = []
  let cut = 0
  let max = 0
  for (const [key, label] of [
    ['clip_l', 'CLIP-L'],
    ['clip_g', 'CLIP-G'],
    ['t5', 'T5'],
  ] as const) {
    const d = e[key]
    if (!d || typeof d.count !== 'number') continue
    const total = typeof d.total_count === 'number' ? d.total_count : d.count
    parts.push(`${label} ${d.count}/${total}`)
    if (d.truncated) {
      cut = Math.max(cut, total - d.count)
      max = Math.max(max, typeof d.max === 'number' ? d.max : 0)
    }
  }
  return parts.length ? { line: parts.join(' \u00b7 '), cut, max } : null
})

interface RunStation {
  id: string
  label: string
  detail: string
  note: string
  state: 'todo' | 'live' | 'done'
  /** One figure, held to the foot of the box and set in tabular numbers. */
  time?: string
  /** Carries more figures than a station's equal share can hold. */
  wide?: boolean
}

/**
 * The station that is working before the model is reached, and for how long.
 * An adaption or a check can take a minute and reports no steps: its box stood
 * lit and empty for that minute, and a lit empty box reads as a run that hangs.
 * The seconds count where the making station later shows its percentage.
 */
const waitingStation = computed(() =>
  takingPictures.value
    ? 'read'
  : analyzing.value
    ? 'analyse'
    : interceptionActive.value
      ? 'interception'
      : adapting.value
        ? 'adaption'
        : currentStage.value === 'stage3'
          ? 'check'
          : ''
)
const stationSeconds = ref(0)
let stationClock: ReturnType<typeof setInterval> | null = null
watch(waitingStation, (id) => {
  if (stationClock) clearInterval(stationClock)
  stationClock = null
  stationSeconds.value = 0
  if (!id) return
  const since = Date.now()
  stationClock = setInterval(() => {
    stationSeconds.value = Math.floor((Date.now() - since) / 1000)
  }, 1000)
})
onBeforeUnmount(() => {
  if (stationClock) clearInterval(stationClock)
})
const stationTime = (id: string) =>
  waitingStation.value === id && stationSeconds.value > 0 ? `${stationSeconds.value} s` : ''

/** The run, station by station, each saying as precisely as it can what it is. */
const runStations = computed<RunStation[]>(() => {
  const out: RunStation[] = []
  const s3 = currentStage.value === 'stage3'
  const s4 = currentStage.value === 'stage4'
  const perspectives = chainLabel.value || t('x2xFlow.runPerspectiveNone')
  out.push({
    id: 'read',
    label: t('x2xFlow.runRead'),
    detail: materialLine.value,
    note: perspectives,
    time: stationTime('read'),
    state: takingPictures.value ? 'live' : 'done',
  })
  // What follows still stands as the run before left it.
  if (takingPictures.value) return out
  if (materialWasRead.value || readingRun.value) {
    out.push({
      id: 'analyse',
      label: t('x2xFlow.runAnalyse'),
      detail: materialLine.value,
      note: '',
      time: stationTime('analyse'),
      state: analyzing.value ? 'live' : 'done',
    })
  }
  // A reading makes no medium: no perspective is applied, nothing is adapted
  // for a model, no check runs and no model is reached. Naming those stations
  // would announce four steps of a run that is already over.
  if (readingRun.value) return out
  if ((runningConfigId.value || runConfigId.value) === SCENE3D) {
    out.push(
      {
        id: 'interception',
        label: t('x2xFlow.runInterception'),
        detail: perspectives,
        note: modelLine(interceptionModel.value),
        time: stationTime('interception'),
        state: interceptionActive.value ? 'live' : interceptionResult.value ? 'done' : 'todo',
      },
      {
        id: 'make',
        label: t('x2xFlow.scene3d.wanted'),
        detail: '',
        note: modelLine(configuredModel('coding')),
        state: directRunning.value ? 'live' : 'todo',
      }
    )
    return out
  }
  // An adaption from an earlier run lies in the ring: this run intercepts
  // nothing and adapts nothing — both were done before it began, and naming
  // the two stations would announce steps this run never walks. An
  // interception in the ring keeps both: the station stands there done,
  // because it is, and the adaption is exactly what this run is for.
  if (runResume.value !== 'adaption') {
    out.push({
      id: 'interception',
      label: t('x2xFlow.runInterception'),
      detail: perspectives,
      note: modelLine(interceptionModel.value),
      time: stationTime('interception'),
      state: interceptionActive.value ? 'live' : interceptionResult.value ? 'done' : 'todo',
    })
    out.push({
      id: 'adaption',
      label: t('x2xFlow.runAdaption'),
      // A shortening took words away, so it is said here too.
      detail: condensedTokens.value
        ? t('x2xFlow.runCondensed', { n: condensedTokens.value })
        : adapting.value
          ? t('x2xFlow.adapting')
          : '',
      // The model DOING this step, as at every other station on this band. The
      // model the text is adapted FOR belongs to the making and stands there.
      note: modelLine(adaptionModel.value),
      time: stationTime('adaption'),
      state: adapting.value ? 'live' : lastSubmittedPrompt.value ? 'done' : 'todo',
    })
  }
  out.push({
    id: 'check',
    label: t('x2xFlow.runCheck'),
    detail: safetyChecks.value.length
      ? safetyChecks.value.join(' \u00b7 ')
      : s3
        ? t('x2xFlow.safetyRunning')
        : '',
    note: modelLine(stage3Model.value),
    time: stationTime('check'),
    state: s3 ? 'live' : s4 || safetyState.value === 'passed' ? 'done' : 'todo',
  })
  const es = encoderStat.value
  if (es) {
    out.push({
      id: 'encode',
      label: t('x2xFlow.runEncode'),
      detail: es.line,
      note: es.cut ? t('x2xFlow.runEncodeCut', { n: es.cut }) : '',
      state: s4 && genStep.value === 0 ? 'live' : s4 ? 'done' : 'todo',
      wide: true,
    })
  }
  const mm = modelMeta.value
  const made: string[] = [resolveModelName(mm, runningConfigId.value || undefined)]
  made.push(...runParams.value)
  out.push({
    id: 'make',
    label: t('x2xFlow.runMake'),
    // While the run waits in the queue, the wait is what this station is:
    // the position takes the main line and the model moves to the note. In
    // the note the position stood in the smallest type of the box and was
    // overlooked. Position only: with the time on the same
    // line it is 45 characters in a 96px card. The time stays on the panel's
    // own figure line below, which is set in tabular numbers.
    detail:
      queuePosition.value > 0
        ? t('x2xFlow.queuePos', { n: queuePosition.value })
        : made.join(' \u00b7 '),
    note:
      queuePosition.value > 0
        ? made.join(' \u00b7 ')
        : s4
          ? `${generationProgress.value}%`
          : '',
    // The wait belongs where the waiting is watched. The band underneath is
    // only drawn once the picture is being made — by then the queue is behind
    // this run and there is nothing left to announce.
    time: queuePosition.value > 0 ? queueWaitShort.value : '',
    state: s4 ? 'live' : 'todo',
  })
  return out
})

/**
 * Reading as a chosen gesture, not one inferred from the constellation. Some
 * constellations read by themselves (a lone picture, two pieces with nothing
 * else); others now make something instead — a picture and a sound compose.
 * The mark on the circle reads whatever lies there, either way.
 */
const readableInZone = computed(
  () => effImageItems.value.length + effAudioItems.value.length + effVideoItems.value.length > 0
)
async function runReading() {
  if (busy.value) return
  if (!(await takeMeshPictures())) return
  await runAnalysisOnly()
}

/**
 * What a press clears before its first station lights up: the result, the
 * verdict and the figures of the run before it. runGenerate and runMusic both
 * start a run here.
 */
function clearLastRun() {
  blockMessage.value = null
  mediaUrl.value = ''
  mediaType.value = ''
  meshThumb.value = ''
  meshOpen.value = false
  codeOpen.value = false
  outputCode.value = ''
  codeKind.value = ''
  safetyState.value = 'idle'
  // A new run tells its own story: the panel keeps nothing from the last one.
  interceptionModel.value = ''
  adaptionModel.value = ''
  condensedTokens.value = null
  // Including what stage 4 reported last time. It is cleared when the stream
  // starts — but until then the card names the model, the steps and the seed of
  // the run BEFORE this one, right next to a stage that is plainly still ahead.
  modelMeta.value = null
  lastSubmittedPrompt.value = ''
}

/**
 * A generating run: the material is read where the route leaves pieces over,
 * the Prompt Interception writes the stance, the adaption writes it for the
 * model that will read it, and the run goes to that model (sendRun). Nothing
 * stops in between. The stations drop their boxes on the table as they go;
 * a box drawn back into the ring lets the next press take the chain up from
 * that station (zoneStation), so a prompt is changed on the table and run
 * again rather than confirmed mid-run.
 *
 * Three runs leave before this point: a reading (runAnalysisOnly) and a
 * composition of what already lies there (runCompose), because neither has an
 * intercepted prompt, and a song from lyrics and style (runMusic), which goes
 * from its interception to the model on its own path.
 */
async function runGenerate() {
  if (busy.value || effUploadsPending.value) return
  // A 3D model read as a picture gets that picture first. What is read below
  // stands after it.
  if (!(await takeMeshPictures())) return
  // The figures of the previous run are not this run's: clear them before the
  // first station lights up, not only when stage 4 starts.
  genStopped.value = false
  encodingInfo.value = null
  genStep.value = 0
  genTotalSteps.value = 0
  let prompt = effCombinedText.value.trim()
  const plan = composition.value
  if (busy.value || effUploadsPending.value) return
  // The 3D studio with nothing to split and nothing to read: the press opens it
  // with what lies in the ring, and with the list the table still keeps.
  if (toStudio.value && !prompt && !readIntoWordsIds.value.size) {
    beginRun()
    clearLastRun()
    if (ringThings.value.length || scene3dList.value.length) openScene3d(ringThings.value)
    return
  }
  // A video and a sound are enough on their own: nothing has to be written.
  // Wordless material runs too when a perspective lies in the zone, OR when the
  // chosen model needs words but cannot take the material (readMaterialAsPrompt):
  // the material is made to speak — image, sound or video are analyzed, the
  // words go through the chain; a perspective's i-path additionally keeps the
  // images as i2i input, while the mismatch path passes none (route.maxImages 0).
  const mediaOnly =
    !prompt &&
    !plan &&
    (zoneChain.value.length > 0 || readMaterialAsPrompt.value) &&
    (effImageItems.value.length > 0 ||
      effAudioItems.value.length > 0 ||
      effVideoItems.value.length > 0)
  if (!prompt && !plan && !mediaOnly && !analysisReady.value) return
  if (effUploadsFailed.value) {
    generationErrorMessage.value = t('x2xFlow.errImageFailed')
    return
  }
  // Material alone, wordless, without a perspective: read, don't make.
  if (analysisReady.value) {
    await runAnalysisOnly()
    return
  }
  // The model this run would go to is not answering. Struck through in the
  // list is only half of it: without this, pressing start still sends the run
  // to exactly the model the surface just called unreachable.
  if (routeUnavailable.value) {
    generationErrorMessage.value = missingText(runConfigId.value)
    return
  }

  // Nothing to make, only to lay together.
  if (plan && plan.generate === null) {
    await runCompose(plan.op, plan.ready)
    return
  }

  // A song from lyrics + style: the interception reads the lyrics, and both
  // texts go to HeartMuLa (runMusic).
  if (route.value.outputConfigId === HEARTMULA) {
    await runMusic(musicRoles.value ?? { lyrics: prompt, style: '' })
    return
  }

  // What the box names at this press is where the run goes, and nothing after
  // the press changes it (2026-11-22). The route, the model, the reading
  // frame and the pictures the route takes are fixed here. A pick, a moved disc
  // or a model that stops answering while the chain writes changes the next
  // press, never this one.
  const pressRoute = route.value
  const pressCfg = runConfigId.value
  const pressFrame = manualMedium.value === 'text' ? readingFrame.value : null
  const pressImages = effImageItems.value.slice(0, pressRoute.maxImages)
  const pressThings = ringThings.value

  // Wordless, the material IS the prompt. With words written, the material the
  // route leaves over is read as well: either way this run reads something.
  const leftover = readIntoWordsItems.value
  const readsLeftover =
    !mediaOnly && leftover.images.length + leftover.audio.length + leftover.video.length > 0
  const token = beginRun()
  // A station box in the ring lets a run pick up where the last one stopped.
  // A fresh reading makes that impossible: the words going forward are no
  // longer the ones the box is evidence of, and new words go through the whole
  // chain, checks included, rather than around it.
  const resume = readsLeftover ? null : zoneResume.value
  // The same objects, unchanged, since the chain last wrote: the chain is not
  // asked again. The interception holds, and the adaption holds where it was
  // written for the model this press goes to (see ChainWritten).
  const again = chainWritten.value
  const sig = ringSig.value
  const picked = pickSig.value
  if (again && again.intercepted) interceptionResult.value = again.intercepted
  const ad = again && again.adapted && again.adapted.cfg === pressCfg ? again.adapted : null
  runResume.value = again ? (ad ? 'adaption' : (resume ?? 'interception')) : resume
  runOrdinal.value += 1
  if (again && !again.runs.includes(runOrdinal.value)) again.runs.push(runOrdinal.value)
  // Taken here and nowhere later: what follows, the reading, the interception
  // and the adaption, is exactly the span in which the table changes under a
  // run that is already on its way.
  const born0 = originNow()
  runStance = null
  if (born0.draws && resume) {
    runStance = stanceTakenUp(resume)
    Object.assign(born0, runStance)
  }
  clearLastRun()
  // The model this run goes to is the one the box names at the press: the
  // medium follows the material and the picks, never the interception's text.
  runningConfigId.value = pressCfg
  materialWasRead.value = again === null && (mediaOnly || readsLeftover)

  if (again === null && (mediaOnly || readsLeftover)) {
    analyzing.value = true
    try {
      // Wordless, the whole reading becomes the prompt. With words written, the
      // reading covers exactly the pieces the route leaves over, and its words
      // go in front of the written ones, so what lies in the ring takes part in
      // the run. A piece that stays unread stops the run rather than falling
      // out of it: the marker on it promised a reading. A refused piece stops
      // it with its block message.
      const { parts, block } = await analyzeEffectiveMedia(
        undefined,
        '',
        readsLeftover || pressCfg === SCENE3D ? leftover : undefined,
        pressImages.length
      )
      if (!live(token)) return
      if (block) {
        safetyState.value = 'blocked'
        blockMessage.value = block
        return
      }
      if (!parts.length) {
        generationErrorMessage.value = t('x2xFlow.errAnalyze')
        return
      }
      prompt = mediaOnly
        ? joinAnalyses(parts)
        : [joinAnalyses(parts), prompt].filter((p) => p.trim()).join('\n\n')
    } finally {
      if (live(token)) analyzing.value = false
    }
  }
  if (!live(token)) return

  let transformed = ''
  // Asked exactly this before: the words that went in and what came out hold.
  // Resumed: the words in the ring already went through the station whose box
  // lies there, and going through it again would undo the very step the box is
  // evidence of.
  if (again) {
    prompt = again.inputText
    transformed = again.intercepted
  } else if (resume === 'interception') {
    interceptionResult.value = transformed = prompt
  } else if (resume !== 'adaption') {
    try {
      interceptionActive.value = true
      transformed = await runInterception(prompt, token, pressRoute.maxImages > 0, born0)
      if (!live(token)) return
      interceptionResult.value = transformed
    } catch (e: any) {
      // A run let go of reports nothing — least of all a failure, where the
      // user was just told it stopped.
      if (!live(token)) return
      interceptionActive.value = false
      if (e && e.blocked) {
        safetyState.value = 'blocked'
        blockMessage.value = e.block ?? null
      } else if (e?.failure) {
        failRun(e.failure.raw, e.failure.kind, e.failure.busy)
      } else {
        generationErrorMessage.value = t('x2xFlow.errNoMedia')
      }
      return
    }
  }
  interceptionActive.value = false
  // The reading and the interception take seconds each, and the chain reads
  // its perspectives as it goes: a perspective swapped or rewritten in that
  // span, or a model picked in it, makes a prompt that belongs to no ring. It
  // goes, but it is not remembered.
  const moved = ringSig.value !== sig || pickSig.value !== picked
  // What the chain was asked and what it wrote, for the next press with the
  // same ring. The adaption is added below, once it has answered. A run that
  // leaves nothing to go on with leaves the memory as it stands: an
  // interception that came back empty is not a text, a ring that moved under
  // the run has no prompt that belongs to it, and what stood before may be the
  // text of a ring the table returns to. An adaption box in the ring has no
  // interception to come back with and is remembered all the same. A ring with
  // a random perspective in it is not remembered: the next press draws again.
  if (!again && !moved && !born0.draws && (transformed.trim() || resume === 'adaption'))
    lastChain.value = {
      ringSig: sig,
      runs: [runOrdinal.value],
      reading: readingSig.value,
      inputText: prompt,
      intercepted: transformed,
      adapted: null,
    }

  // Single objects in place of one model's answer: no adaption writes the words
  // for a model, the list is made from them as they are.
  if (pressCfg === SCENE3D) {
    await runScene3d(transformed.trim() ? transformed : prompt, pressThings, token)
    return
  }

  // The route the box named at the press (pressRoute, taken above).
  const r = pressRoute
  // A frame is a way of READING, never an output config. With the text medium
  // the run makes its object with the medium's own image model and reads that
  // — so the model that will really run is the one the adaption is asked for.
  // And the object that is
  // going to be read is not laid together with anything: a composition belongs
  // to a piece that is made to stay.
  const readFrame = pressFrame
  const cfg = pressCfg
  const runPlan = readFrame === null ? plan : null

  // Server paths, never the base64 preview: a data URL in the SSE GET query
  // string never reaches the backend. An image the route means to consume but
  // that has no path yet is an error, not something to drop quietly.
  const consumed = pressImages
  const imgs = consumed.map((i) => i.path).filter(Boolean) as string[]
  if (imgs.length !== consumed.length) {
    generationErrorMessage.value = t('x2xFlow.errImageFailed')
    return
  }
  const imageArgs: ImageArgs = {}
  if (r.imageParam === 'single' && imgs[0]) {
    imageArgs.input_image = imgs[0]
  } else if (r.imageParam === 'multi') {
    Object.assign(imageArgs, multiImageArgs(imgs))
  }

  let finalPrompt = transformed || prompt
  let halves: { clip: string; t5: string } | null = null
  // Whether the chain has written for the model this press goes to; then the
  // next press with the same ring goes on with that.
  let adapted = ad !== null
  // Written for this very model already: the prompt goes as it went, with the
  // caption half the adaption wrote for it, and no model is asked.
  // An adaption already stands in the ring: the chain goes on with the check
  // and the translation, and the words go as they lie. The caption half is
  // asked of the same adaption that would have written it, so a two-part model
  // still hears two parts.
  if (ad) {
    transformed = ad.transformed
    finalPrompt = ad.finalPrompt
    halves = ad.halves
  } else if (resume === 'adaption') {
    adapting.value = true
    const { clip: cap, block: refused } = await recaption(finalPrompt, cfg)
    adapting.value = false
    if (!live(token)) return
    if (refused) {
      safetyState.value = 'blocked'
      blockMessage.value = refused
      return
    }
    if (!moved && !born0.draws)
      keepAdapted(cfg, '', finalPrompt, cap ? { clip: cap, t5: finalPrompt } : null, finalPrompt)
    await sendRun(
      {
        cfg,
        imageArgs,
        inputText: prompt,
        transformed: '',
        plan: runPlan,
        original: finalPrompt,
        seedKey: finalPrompt,
        born0,
        readFrame,
      },
      finalPrompt,
      cap
    )
    return
  } else if (transformed.trim() || imageInputRoute(cfg)?.adaptionReadsPictures) {
    const a = await adaptFor(
      transformed.trim() ? transformed : prompt,
      cfg,
      token,
      r.maxImages > 0,
      imageInputRoute(cfg)?.adaptionReadsPictures ? imageArgs : {}
    )
    if (!live(token)) return
    if (a?.block) {
      safetyState.value = 'blocked'
      blockMessage.value = a.block
      return
    }
    if (a?.failure?.imageGone) {
      generationErrorMessage.value = t('x2xFlow.errImageFailed')
      return
    }
    if (a?.failure) {
      failRun(a.failure.raw, a.failure.kind, a.failure.busy)
      return
    }
    if (a) {
      if (a.prompt) {
        finalPrompt = a.prompt
        adapted = true
      }
      halves = a.halves
      // Shortened, THAT is the text the model is to read: it is what the
      // adaption wrote its caption from, and what goes on as the run's
      // intercepted text.
      if (a.condensed) transformed = a.condensed
    }
  }
  // What the adaption wrote lies on the table, where it can be read, changed
  // and drawn back into the ring. A shortening is told in the run band; nothing
  // is asked. The prompt is carried here rather than read back off that box,
  // because the box goes on writing itself out while the run goes.
  //
  // Resumed at an interception, the yardstick for the seed is the text that
  // was PUT there, never the adaption written from it: the adaption answers
  // a little differently every time, so the same box would count as changed
  // on every press and never draw a fresh seed. Gone on with, the yardstick is
  // the one the run that wrote the prompt had — the same prompt again.
  const seedKey = ad ? ad.seedKey : resume === 'interception' ? transformed : ''
  // An interception that came back empty wrote no memory of this ring, so what
  // stands there is another ring's and takes no adaption of this one; nor did
  // a ring with a random perspective in it.
  if (adapted && !ad && !moved && !born0.draws && transformed.trim())
    keepAdapted(cfg, transformed, finalPrompt, halves, seedKey)
  await sendRun(
    {
      seedKey,
      cfg,
      imageArgs,
      inputText: prompt,
      transformed,
      plan: runPlan,
      original: finalPrompt,
      born0,
      readFrame,
    },
    halves ? halves.t5 : finalPrompt,
    halves ? halves.clip : ''
  )
}

/**
 * The stream reports its checks by internal name — `86a_filter`,
 * `llm_safety_check`, `llm_safety_check_escalation_override`. Those belong in
 * the run folder, not on a card somebody looks at in a workshop: one of them is
 * a German penal-code reference and one says an escalation was overruled. The
 * back says what was looked at. `translation` is dropped — it happened, but it
 * is not a check, and it is already named on the front while the run goes.
 */
const CHECK_KEY: Record<string, string> = {
  '86a_filter': 'x2xFlow.checkSymbols',
  llm_safety_check: 'x2xFlow.checkContent',
  llm_safety_check_escalation_override: 'x2xFlow.checkContent',
}
function namedChecks(raw: string[]): string[] | undefined {
  const out: string[] = []
  for (const c of raw) {
    const key = CHECK_KEY[c]
    if (key && !out.includes(t(key))) out.push(t(key))
  }
  return out.length ? out : undefined
}

/** The perspectives a run went through, as its card names them. */
interface RunStance {
  preset?: string
  presetId: string
  context: string
}
/** What a run was started with. Taken once, at the press, and carried through. */
interface RunOrigin {
  preset?: string
  presetId: string
  context: string
  /**
   * The LoRA tiles in the zone at the press, copied. Which of them the run
   * loads is decided against the model the run EXECUTES, and that model is
   * known only once the interception has said what medium the words ask for
   * — so the tiles go along, and `runLoras` reads them when the model is there.
   */
  tiles: BoardLora[]
  /** What the model chip was set to at the press, and for which model. */
  params: { cfg: string; sent: SentChoices }
  /** A random perspective lay in the ring: runInterception writes in what ran. */
  draws: boolean
}
function originNow(): RunOrigin {
  return {
    // A random perspective goes in by its own name; the stance the last run
    // drew is not this run's. runInterception writes in what this one draws.
    preset: zoneChain.value.map(ownName).filter(Boolean).join(' → ') || undefined,
    presetId: activePreset.value?.configId || 'user_defined',
    context: activeContext.value,
    tiles: zoneLoras.value.map((l) => ({ ...l })),
    params: { cfg: namedModel.value, sent: sentOf(paramRows.value) },
    draws: zoneDraws.value,
  }
}
/**
 * A run taken up from a station box asks no perspective, so nothing is drawn
 * for it. With a random one in the ring it goes under the stance the box was
 * written under, or, for a box that says none, the one the disc shows.
 */
function stanceTakenUp(station: 'interception' | 'adaption'): RunStance {
  const box = effTextItems.value.find((i) => i.station === station && i.stance)
  if (box?.stance) return { ...box.stance }
  const last = zoneChain.value[zoneChain.value.length - 1]
  return {
    preset: zoneChain.value.map(discName).filter(Boolean).join(' → ') || undefined,
    presetId: last?.configId || 'user_defined',
    context: (last?.draws ? last.drawn?.context : last?.context) ?? '',
  }
}

/** Stage 3/4: seed logic, the stream, and the fall of the finished piece. */
async function finishRun(
  finalPrompt: string,
  cfg: string,
  imageArgs: ImageArgs,
  prompt: string,
  transformed: string,
  plan: (typeof composition)['value'],
  token: number,
  /**
   * What was in the ring when the run was STARTED. Everything the card's back
   * shows is otherwise a live computed over the zone: read when the picture
   * returns, it reports the table as it looks then. The interception alone runs
   * for seconds; pull the perspective out in that time and the finished piece
   * would come back claiming it never had one.
   */
  born0: RunOrigin,
  /**
   * What a repeated press is measured against, where that differs from the
   * words that go: the same yardstick means a variation and draws a new seed,
   * a changed one keeps the seed so the change is what is seen. Empty falls
   * back to the words themselves.
   */
  seedKey = '',
  /**
   * This run makes nothing of its own: it provides the picture ANOTHER run
   * needs. It therefore keeps no books — it inherits the seed the run it serves
   * has just drawn. Kept its own, it would write the intermediate config into
   * `previousConfig`, the next press would no longer find its own choice in the
   * record, neither call would re-roll, and every further press would hand back
   * the identical piece.
   */
  provides = false,
  /**
   * The second text of a model that reads two: the style tags of a song
   * beside its lyrics. The server checks both as they were written and hands
   * neither to the model translated (`secondary_text`, /pipeline/generation).
   */
  secondaryText?: string
): Promise<string> {
  // The LoRAs go with the model this run executes: read from the tiles the
  // press found in the zone, against the model that is known only now. A run
  // that only provides for another carries none (see `provides`).
  const loras = provides ? [] : runLoras(born0.tiles, cfg)
  // So do the values of the model chip.
  const params = !provides && born0.params.cfg === cfg ? born0.params.sent : {}
  // The seed BEFORE anything is made, so a repeated press is a variation of the
  // whole chain and not of its last link only.
  if (!provides) {
    lastSubmittedPrompt.value = finalPrompt
    // The adapters and their strengths are part of the yardstick: a LoRA laid
    // in, taken out or turned down is a change, and a change keeps the seed
    // so that the change is what is seen. The values of the model chip are too.
    const key =
      (seedKey || finalPrompt) +
      loras.map((l) => `\n${l.name}@${l.strength}`).join('') +
      Object.values(params).map((value) => `\n${value}`).join('')
    // A picture an image model is handed for the first time draws a new seed
    // too. Made here, it was made with the seed standing in these books, and
    // from that seed the model draws the same picture again and changes next to
    // nothing of it (2026-12-18: a garden by day stayed day under a prompt for
    // night, and became night at another seed). Further changes to the prompt
    // keep the seed as everywhere, since the picture stays the same.
    const pictures =
      imageInputRoute(cfg)?.medium === 'image' ? Object.values(imageArgs).filter(Boolean).join('\n') : ''
    const repeated = key === previousPrompt.value && cfg === previousConfig.value
    if (repeated || (pictures && pictures !== previousPictures.value)) {
      currentSeed.value = drawSeed()
    } else if (currentSeed.value === null) {
      currentSeed.value = STANDARD_SEED
    }
    previousPrompt.value = key
    previousConfig.value = cfg
    previousPictures.value = pictures
  }

  // 3d is the one route that can arrive here short of pictures: it has no text
  // path, so the pick did not give way (resolveRoute) and the run makes what it
  // reads. The same words go to the medium's own image model first, the picture
  // falls on the table like every other artifact — visible, with its own
  // provenance — and then the mesh is made from it. One level only: the model
  // that makes a picture needs none, so this cannot recurse further.
  const need = imageInputRoute(cfg)?.minImages ?? 0
  if (need > 0) {
    const madeIn = Object.values(imageArgs).filter(Boolean) as string[]
    const had = madeIn.length
    if (had < need) {
      provisioning.value = true
      const imgCfg = defaultConfigFor('image')
      const outerCfg = runningConfigId.value
      runningConfigId.value = imgCfg
      try {
        // The words that were adapted for the CHOSEN model do not ask for a
        // picture: the 3D config's own instruction says in so many words that
        // nothing is to be adapted ("No text optimization needed — the image IS
        // the input"), which is no way to ask for a picture from nothing. So the
        // stance goes through the adaption a second time, for the model that
        // really makes it.
        let seedPrompt = finalPrompt
        if (transformed.trim()) {
          const a = await adaptFor(transformed, imgCfg, token)
          if (!live(token)) return ''
          if (a?.block) {
            safetyState.value = 'blocked'
            blockMessage.value = a.block
            return ''
          }
          if (a?.prompt) seedPrompt = a.prompt
        }
        for (let i = had; i < need; i++) {
          // No plan goes down: a composition belongs to the piece this run is
          // FOR. Handed on, the provided picture would be laid together with
          // the sound and come back empty, and the chosen model never run.
          const p = await finishRun(
            seedPrompt,
            imgCfg,
            {},
            prompt,
            transformed,
            null,
            token,
            born0,
            '',
            true
          )
          if (!live(token)) return ''
          // No path to hand on: nothing was made (the box says so), or it was
          // made and could not be taken over — then it lies on the table with
          // its own "!" — or it came back as something other than a picture.
          // The run stops here; sending the chosen model off without its
          // picture would only fail a second time.
          if (!p) return ''
          madeIn.push(p)
        }
      } finally {
        provisioning.value = false
        if (live(token)) runningConfigId.value = outerCfg
      }
      imageArgs = { ...imageArgs }
      if (imageInputRoute(cfg)?.imageParam === 'multi') {
        Object.assign(imageArgs, multiImageArgs(madeIn))
      } else if (madeIn[0]) {
        imageArgs.input_image = madeIn[0]
      }
    }
  }

  // The server path of the picture this run made, empty for every other
  // outcome. It is what lets the reading read what this very run made, instead
  // of asking the board what lies there now.
  let made = ''
  resetStream()
  try {
    const result = await executeWithStreaming({
      prompt: finalPrompt,
      output_config: cfg,
      seed: currentSeed.value,
      run_id: interceptionRunId.value || currentRunId.value || undefined,
      input_text: prompt,
      // The run's own perspective, not the table's current one — the record the
      // backend keeps must name what was actually applied.
      context_prompt: born0.context,
      interception_result: transformed,
      interception_config: born0.presetId,
      // The tiles the press found in the ring, read against this run's model.
      // A picture this run only PROVIDES for another (3d) carries none: a
      // providing run executes the medium's image default.
      loras: loras.length ? loras : undefined,
      ...params,
      // The course whose adapters the register may load for this session.
      course_id: auth.activeCourseId,
      ...imageArgs,
      device_id: deviceId,
      source_view: 'x2x_flow',
      force_translation: true,
      secondary_text: secondaryText,
    })
    // Stopped while this was in flight: the page has already let go of this run,
    // and nothing it brings back may reach the board or the panel.
    if (!live(token)) return ''

    // The words as the model received them: the register puts the trigger
    // tags of the adapters it applied in front, in the form the captions were
    // written in (`trigger, prompt`), and the hover field and the card's back
    // read that form.
    const triggers = result.lora_triggers || []
    const triggered = triggers.length ? `${triggers.join(', ')}, ${finalPrompt}` : finalPrompt
    if (!provides && triggers.length) lastSubmittedPrompt.value = triggered
    if (result.status === 'success' && result.media_output) {
      safetyState.value = 'idle'
      const runId = result.media_output.run_id || result.run_id
      if (runId) currentRunId.value = runId
      // The generated artifact may be only half the piece: a plan that asked for
      // it now lays the sound under it.
      if (plan && plan.generate && runId) {
        await runCompose(plan.op, { ...plan.ready, [plan.generate]: runId }, token)
        return ''
      }
      mediaType.value = result.media_output.media_type || 'image'
      if (mediaType.value === 'code') {
        outputCode.value = result.media_output.code || ''
        // The run's own config, not the table's current one: move the
        // material while the code is on its way and a finished sketch would be
        // neither shown nor laid down.
        codeKind.value =
          cfg === 'tonejs_code' ? 'tonejs' : cfg === 'p5js_code' ? 'p5js' : ''
      }
      if (mediaType.value === '3d') {
        // The 3d chunk hands back a ready URL (and a thumbnail); the media route
        // is /api/media/3d/<run_id> with no index segment.
        mediaUrl.value = result.media_output.mesh_url || result.media_output.url || ''
        meshThumb.value = result.media_output.thumbnail_url || ''
      } else {
        const idx = result.media_output.index ?? 0
        mediaUrl.value = `/api/media/${mediaType.value}/${runId}/${idx}`
      }
      // The finished piece falls onto the table next to the zone, carrying
      // what made it — the back side reads exactly this.
      if (runId && mediaUrl.value) {
        settling.value = true
        const born: AsmItem['meta'] = {
          prompt: triggered,
          // The three stages of the words, each only where it differs from the
          // one before: the back shows them apart. The same rule gives a card
          // that comes back from the favourites its stages (`wordStages`).
          ...wordStages(prompt, transformed, finalPrompt),
          config: resolveModelName(modelMeta.value, cfg),
          preset: born0.preset,
          // What the register APPLIED, the perspective's own adapters included
          // — never the table's current reading.
          loras: provides ? undefined : loraLabelOf(result.loras || []) || undefined,
          mediaType: mediaType.value,
          // Which checks this run actually passed. They stood in the run panel
          // and were gone the moment it closed; on the back they stay with the
          // piece they belong to.
          safety: namedChecks(safetyChecks.value),
        }
        runRecords.set(runId, born)
        // Was in der Ausgabebox steht, ist das Werk, über das gesprochen wird:
        // die Begleitung bekommt diesen Lauf, nicht den davor.
        updateSession(runId, { mediaType: mediaType.value, configName: cfg })
        if (mediaType.value === 'code' && outputCode.value && codeKind.value)
          fallCode(outputCode.value, codeKind.value, runId, born)
        // Awaited, not fired off: a run waiting on this picture needs the server
        // path the fall uploads, and the caller is the only one who can wait.
        else if (mediaType.value === 'image') made = await fallImage(runId, mediaUrl.value, born)
        else if (mediaType.value === 'video') fallMedia('video', mediaUrl.value, runId, born)
        else if (mediaType.value === '3d') fallMesh(mediaUrl.value, meshThumb.value, runId, born)
        else if (mediaType.value === 'audio' || mediaType.value === 'sound' || mediaType.value === 'music')
          fallMedia('audio', mediaUrl.value, runId, born)
      }
    } else if (result.status === 'blocked') {
      safetyState.value = 'blocked'
      blockMessage.value = result.safety_block ?? null
      // Refused, these words are not a prompt the next press goes on with: it
      // asks the chain again, as every press did before the memory existed. A
      // memory this run did not go on with is another ring's, and stands.
      if (lastChain.value && lastChain.value.runs.includes(runOrdinal.value)) lastChain.value = null
    } else if (result.status === 'cancelled') {
      // The run really did stop, and only now does the box go back to its
      // triangle and say so beneath it. The stage is taken off it: left at
      // `running` or `passed` it keeps the box in its info face, which has no
      // start sign on it.
      safetyState.value = 'idle'
      genStopped.value = true
    } else if (result.status === 'error') {
      failRun(result.error || '', result.errorType, result.busy)
    }
  } catch (e: any) {
    if (!live(token)) return ''
    failRun(e?.message || '')
  } finally {
    // Not under `live(token)`: a run that was let go of has to put this down
    // too, or the box stays busy for the rest of the session.
    settling.value = false
    if (live(token)) genStopping.value = false
  }
  return made
}

/**
 * A 3D scene out of single objects (2026-12-18): the words are split into the
 * objects they name, and the 3D window opens with them as a list, beside what
 * lay in the ring at the press. What is made of it, and how, is decided there. The run ends with the window open; its scene
 * comes back as a 3D card when it closes (keepScene3dModel).
 *
 * Words are split once: a scene in the ring that was made from them, or the
 * list the table keeps of them, opens as it was left.
 */
async function runScene3d(words: string, cards: AsmItem[], token: number) {
  const split = cards.flatMap((it) => it.splitFrom ?? [])
  if (split.length ? split.includes(words) : scene3dList.value.some((one) => one.text === words)) {
    openScene3d(cards)
    return
  }
  directRunning.value = true
  splitting = new AbortController()
  try {
    const { objects }: { objects: ListedObject[] } = await apiPost('/api/flow/scene3d/split', { text: words }, { signal: splitting.signal })
    if (!live(token)) return
    if (!objects.length && !cards.length) return failRun(t('x2xFlow.scene3d.namesNone'))
    openScene3d(cards, { objects, text: words })
  } catch (e) {
    if (!live(token) || isAbortError(e)) return
    const block = safetyBlockOf((e as { response?: { data?: unknown } }).response?.data)
    if (block) {
      safetyState.value = 'blocked'
      blockMessage.value = block
      safetyStore.reportBlock(block)
    } else failRun(serverSentence(e) ?? (e instanceof Error ? e.message : String(e)))
  } finally {
    if (live(token)) directRunning.value = false
  }
}
let splitting: AbortController | null = null

/**
 * HeartMuLa: lyrics (TEXT_1) + style tags (TEXT_2), on the generation stream
 * every run of this page that generates goes on (finishRun), with the style
 * tags as its second text. From 2026-07-10 (af517455) to 2026-10-06 the song went over a
 * POST of its own beside that stream, and the box showed neither its place in
 * the queue nor its own checks.
 *
 * The perspective still applies, but only to the words: the lyrics are the
 * material, the style tags are an instruction, like the context prompt. With no
 * preset and an empty free prompt, `user_defined` passes the lyrics through
 * verbatim, so a song is not rewritten unless the learner asks for it.
 */
async function runMusic(roles: { lyrics: string; style: string }) {
  const token = beginRun()
  // What the ring held at the press, as every run takes it.
  const born0 = originNow()
  runStance = null
  // A press of the same button as every other run, and a run of its own:
  // finishRun reads this number when a refusal decides whose memory it ends.
  runOrdinal.value += 1
  clearLastRun()
  // Known at the press: the stations name this model from the first one on.
  runningConfigId.value = HEARTMULA
  // A song reads no material.
  materialWasRead.value = false
  interceptionActive.value = true

  let lyrics = roles.lyrics
  try {
    lyrics = (await runInterception(roles.lyrics, token, undefined, born0)) || roles.lyrics
    if (!live(token)) return
    interceptionResult.value = lyrics
  } catch (e: any) {
    if (!live(token)) return
    interceptionActive.value = false
    if (e && e.blocked) {
      safetyState.value = 'blocked'
      blockMessage.value = e.block ?? null
    } else if (e?.failure) {
      failRun(e.failure.raw, e.failure.kind, e.failure.busy)
    } else {
      generationErrorMessage.value = t('x2xFlow.errNoMedia')
    }
    return
  }
  if (!live(token)) return
  interceptionActive.value = false
  // The seed's yardstick is both texts: a style changed is a change, and
  // keeps the seed so that the change is what is heard.
  await finishRun(
    lyrics,
    HEARTMULA,
    {},
    roles.lyrics,
    lyrics,
    null,
    token,
    born0,
    `${lyrics}\n${roles.style}`,
    false,
    roles.style
  )
}

/**
 * Post-production: artifact(s) -> artifact. The inputs are runs the platform
 * already produced and already checked, so this adds no prompt and no model
 * output — and runs no further safety check. The result is an mp4 of its own
 * kind (entity type output_composition), served at /api/media/composition/<id>.
 */
async function runCompose(
  op: ComposeOp,
  inputs: Partial<Record<ComposeRole, string>>,
  // Laying a generated piece under a sound is the same run going on, so it
  // keeps that run's number; asked for on its own, it is a run of its own.
  token: number = beginRun()
) {
  blockMessage.value = null
  // Cleared at the START, the way the two other run functions clear it, and not
  // only where this one succeeds. A judgement stands until the next run or the
  // next change to the board answers it (the watch above `onGenClick`), so a
  // refusal left by the run before this one would otherwise keep the box saying
  // `blocked` through a composition that ran no check at all.
  safetyState.value = 'idle'
  mediaUrl.value = ''
  mediaType.value = ''
  meshThumb.value = ''
  meshOpen.value = false
  codeOpen.value = false
  outputCode.value = ''
  codeKind.value = ''
  directRunning.value = true
  try {
    const res = await fetch('/api/media/compose', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ operation: op, inputs, device_id: deviceId }),
    })
    const data = await res.json()
    if (!live(token)) return
    if (!res.ok || !data.success) throw new Error(data.error || t('x2xFlow.errNoMedia'))
    safetyState.value = 'idle'
    currentRunId.value = data.run_id
    mediaType.value = 'video' // a composition is delivered as mp4
    mediaUrl.value = data.url
    if (data.run_id && data.url)
      // The CARD is a film; what the RUN holds is a composition, recorded as
      // `output_composition` and served from its own route. Kept as a video the
      // star was refused and sprang back, the same way a sketch kept as a
      // picture was (2026-09-01).
      fallMedia('video', data.url, data.run_id, {
        config: op.replace('_plus_', ' + '),
        mediaType: 'composition',
      })
  } catch (e: any) {
    if (!live(token)) return
    failRun(e?.message || '')
  } finally {
    if (live(token)) directRunning.value = false
  }
}

onBeforeUnmount(endStopHold)
</script>

<style scoped>
/* Fills .app-content, not the window: the app header sits above us, so 100vh
   would push the canvas — and the zoom controls in its corner — off-screen. */
.flow-view { position: relative; display: flex; flex-direction: column; height: 100%; min-height: 0; overflow: hidden; background: var(--bg-base); color: #e8e8e8; }

/* The map is a transparent overlay on a full-height canvas: only the three
   boxes and the reserved rectangle around them take pointer events, so the rest
   of the top band is reachable material space — not a locked full-width row.
   Its long-press bubbles may spill onto the canvas below.
   The words in the band are the boxes' own labels and react to nothing: a
   press on the reserved rectangle that moved on selected them. */
.map-wrap { position: absolute; top: 10px; left: 50%; transform: translateX(-50%); z-index: 3; width: min(var(--flow-map-w), calc(100% - 32px)); pointer-events: none; user-select: none; }
/* The reserved rectangle: transparent, but it takes pointer events so canvas
   gestures never reach behind the boxes. Width flexes with the box span. */
.lock-rect { position: absolute; pointer-events: auto; background: transparent; }
.fl-map { background: transparent; overflow: visible; }
.edges { position: absolute; left: 0; top: 0; pointer-events: none; }
.edges line { stroke: #5a5a5a; stroke-width: 1; stroke-dasharray: 3 6; animation: dashf 3.2s linear infinite; }
.edges line.on { stroke: #7fb2ff; animation-duration: 0.7s; }
@keyframes dashf { to { stroke-dashoffset: -18; } }

.nd { position: absolute; box-sizing: border-box; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; min-width: 0; padding: 4px; border-radius: 10px; border: 1px solid #4a4270; overflow: hidden; transition: border-color 0.2s; pointer-events: auto; }
.nd.mix { background: #2b2450; border-color: #7f77dd; border-width: 1.5px; gap: 8px; }
/* The pull: the box takes the room of all three and gives it back. Left/width
   are animated, not a transform — the text inside must keep its --flow-fs-*
   size at every step of the movement. The small overshoot is the tug. */
.nd.op { background: #1d2f45; border-color: #3f6a9c; cursor: pointer; }
.nd.op.anim { transition: border-color 0.2s, left 0.42s cubic-bezier(0.34, 1.28, 0.64, 1),
    width 0.42s cubic-bezier(0.34, 1.28, 0.64, 1), height 0.42s cubic-bezier(0.34, 1.28, 0.64, 1); }
.nd.op.wide { z-index: 2; cursor: default; }
.nd.out { background: #4a2b2f; border-color: #7a4046; }
.nd:hover { border-color: #b8c2d8; }
/* A node at work keeps a lit border and holds still: the pulsing border was
   read as decoration. The frame carries no ring of its own: opened, the run
   panel shows the waiting station with the turning ring beside its name and
   counts its seconds (components/FlowRunPanel.vue). */
.nd.live { border-color: #7fb2ff; }

.lbl { font-size: var(--flow-fs-label); font-weight: 400; color: #e8e8e8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.nd.compact .lbl { display: none; }

/* creation — the medium glyphs are the medium/model indicator */
.cr-media { display: flex; align-items: center; gap: 0.34em; font-size: var(--flow-glyph-medium); color: #5a5470; }
.cr-media .g { cursor: pointer; transition: color 0.25s; }
.sign-head { font-size: 0.8rem; line-height: 1.35; color: rgba(255, 255, 255, 0.95); }
.sign-text { font-size: 0.74rem; line-height: 1.45; color: rgba(255, 255, 255, 0.6); }
.cr-media .g.lit { color: #b6afea; }
.cr-media .g.primary { color: #e9e6fb; }
/* A held pick must be visible as a pick, not just as the brightest glyph. */
.cr-media .g.manual { position: relative; }
.cr-media .g.manual::after { content: ''; position: absolute; left: 50%; bottom: -0.16em; width: 0.16em; height: 0.16em; border-radius: 50%; background: #cfe0ff; transform: translateX(-50%); }
.cr-model { display: flex; align-items: center; font-size: var(--flow-fs-sub); color: #cfe0ff; font-weight: 400; white-space: nowrap; max-width: 100%; }
.cr-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.cr-model.held .cr-name { text-decoration: underline; text-underline-offset: 3px; text-decoration-color: #7f77dd; }
.cr-chip { display: flex; align-items: center; gap: 6px; min-width: 0; height: 22px; padding: 0 9px; border: 1px solid rgba(207, 224, 255, 0.3); border-radius: 11px; background: rgb(var(--bg-base-rgb) / 0.24); color: inherit; font: inherit; line-height: 1.5; cursor: pointer; }
.cr-chip svg { flex: none; }
/* A box too low for a chip (a phone) keeps the name and its arrow. */
.nd.mix.low { gap: 1px; padding-block: 0; }
.nd.mix.low .cr-chip { height: auto; padding: 0 4px; border-color: transparent; background: none; line-height: 1.2; }
.cr-chip:hover, .cr-chip[aria-expanded='true'], .cr-chip:focus-visible { border-color: #7fb2ff; outline: none; }

/* generation — a triangle, then the run's own card */

/* Transparency, not a warning: quiet, two lines at most, and it disappears the
   moment the material carries the choice again. */
.run-note {
  max-width: 100%;
  font-size: var(--flow-fs-hint);
  line-height: 1.2;
  text-align: center;
  color: rgba(255, 255, 255, 0.38);
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

/* The caption under the triangle: what the next press does. Same slot and same
   two-line clamp as the note above it -- it names an act, so it is legible
   rather than held back. */
.run-cap {
  flex-shrink: 0;
  max-width: 100%;
  font-size: var(--flow-fs-hint);
  line-height: 1.2;
  text-align: center;
  color: #9fc0f0;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
/* That the last run was stopped names no act: the grey of the box's notes. */
.run-cap.run-cap-note {
  color: #9a9a9a;
}

/* The hold, drawn where the hold is happening: a line grows along the foot of
   the box being held, under the words that say what the hold does. */
.nd.op.holding {
  background-image: linear-gradient(
    to right,
    #e08a8a 0 calc(var(--hold, 0) * 100%),
    transparent 0
  );
  background-repeat: no-repeat;
  background-size: 100% 2px;
  background-position: left bottom;
}
.gr-stop { flex: 0 0 auto; white-space: nowrap; font-size: var(--flow-fs-hint); color: rgba(255, 255, 255, 0.35); transition: color 0.2s; }
.gr-stop.armed { color: #e08a8a; }

/* The triangle itself is drawn in assets/flow-stage.css, which this page
   imports; here stand only the two states the NODE gives it - this band's
   control is the node, not the glyph. */
.nd.op.ready:hover .play { opacity: 1; }
.play.off { opacity: 0.18; }
.nd.op:not(.ready) { cursor: default; }

.gi { position: relative; display: flex; flex-direction: column; align-items: stretch; gap: 1px; width: 100%; flex: 1 1 auto; min-height: 0; padding: 5px 7px 7px; box-sizing: border-box; text-align: start; }
.gi-model { flex-shrink: 0; font-size: var(--flow-fs-sub); font-weight: 700; color: rgba(255, 255, 255, 0.95); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.gi-state { flex-shrink: 0; display: flex; flex-wrap: wrap; gap: 0 6px; font-size: var(--flow-fs-sub); line-height: 1.35; }
.gi-run { color: #7fb2ff; }
.gi-ok { color: #7fd39a; }
.gi-err { color: #e0568a; }
/* The instruction after a failure is NOT the coloured line — the cause above it
   is. It reads in the same grey as the box's other notes. */
.gi-act { color: #9a9a9a; }
.gi-note { color: #9a9a9a; }
/* One line, always: the box counts on it (cardParams). */
.gi-phase { max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.gi-body { flex: 1; min-height: 0; margin-top: 2px; font-size: var(--flow-fs-sub); line-height: 1.35; color: rgba(255, 255, 255, 0.62); overflow: hidden; display: -webkit-box; -webkit-line-clamp: var(--gi-lines, 3); -webkit-box-orient: vertical; }
/* .gi-body stands last and sets a colour of its own, and one class weighs as
   much as another: a body that is an error was drawn in the ordinary text
   colour, so a refusal read like a sentence the model had written. */
.gi-body.gi-err { color: #e0568a; }
/* The cause. Its own red, one step lighter than the refusal's — the tone
   StatusBadge carries for `unavailable`: on the box blue #e0568a reads at
   3.8:1, this at 5.4:1. A refusal and a breakdown are not the same answer.
   One line, and it neither grows nor shrinks: the instruction underneath keeps
   its room, and a translation that runs long ends in an ellipsis instead of
   pushing the instruction out of the box. */
.gi-body.gi-fail { color: #ff7b72; flex: 0 0 auto; -webkit-line-clamp: 1; }
/* generation — the paused prompt: a real panel below the node (not stuffed into
   the box). Palette shared with the generation node (blue); room reserved for
   options, and a clearly-drawn send button. */
/* Leaving, it is still drawn for a moment — but a control that is fading out
   must not still answer: the × was taking clicks for a run already on its way. */
/* The panel is FlowRunPanel's. What stays here is what goes INTO its foot:
   this page's live energy figures, which are slot content and therefore this
   page's scope. */

.gi-bar { height: 3px; border-radius: 2px; background: rgba(255, 255, 255, 0.08); overflow: hidden; }
.gi-fill { height: 100%; background: #4a9eff; border-radius: 2px; transition: width 0.2s; }

/* output — the denoising preview, then the media */
.out-media { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.out-audio { width: 92%; }
/* The course's sign takes a line of its own above the player (AiSign, `above`). */
.out-audio:has(~ .ai-sign) { margin-top: 22px; }
.out-phase { position: absolute; left: 0; right: 0; bottom: 0; padding: 3px 6px; font-size: var(--flow-fs-hint);
  color: #f4dee1; background: rgba(0, 0, 0, 0.52); text-align: center; }
.out-link { font-size: var(--flow-fs-sub); color: #7fb2ff; text-decoration: none; text-align: center; padding: 0 6px; }

/* Only where they hang. What they look like is components/flow-float.css,
   FlowBubbles.vue and FlowParams.vue. */
.bubbles-float { position: absolute; pointer-events: auto; }
.bubbles-float.params { transform: translateX(-50%); }
/* An open choice of models reaches down to the signs on the surface (.addg,
   .persp, .lorag: 6), which took the presses meant for it. */
.map-wrap:has(.bubbles-float) { z-index: 7; }

/* The submitted-prompt hover card below the generation node: read-only, so
   it takes no pointer events itself (it would otherwise flicker the hover). */
.gen-prompt { position: absolute; box-sizing: border-box; max-width: min(560px, 60vw); max-height: 40vh; overflow: auto; background: var(--bg-base); border: 1px solid var(--surface-3); border-radius: 10px; padding: 8px 10px; pointer-events: none; white-space: pre-wrap; overflow-wrap: anywhere; }
.gen-prompt-head { font-size: var(--flow-fs-hint); color: #aaa; margin-bottom: 4px; }
.gen-prompt-body { font-size: var(--flow-fs-sub); color: #cfc9f2; line-height: 1.4; }

/* The canvas: the rest of the viewport. Nothing frames the material. */
.canvas { position: relative; z-index: 1; flex: 1; min-height: 0; overflow: hidden; background: var(--bg-base); cursor: grab; touch-action: none; }
.canvas:active { cursor: grabbing; }
.world { position: absolute; left: 0; top: 0; transform-origin: 0 0; }

/* Placement only. The box itself — background, border, radius — is FlowCard's,
   and stating it a second time here is exactly what this change removed. */
.asm-item { position: absolute; }
.asm-item.image { background: var(--bg-base); }
.asm-ta { display: block; width: 100%; box-sizing: border-box; background: transparent; border: none; outline: none; resize: none; overflow-y: auto; scrollbar-width: thin; scrollbar-color: #4a4270 transparent; color: #e6e2f2; padding: 9px 11px; font-size: var(--flow-fs-body); font-family: var(--font-sans); line-height: 1.5; }
.asm-img { display: block; width: 100%; height: auto; cursor: zoom-in; }
.asm-mesh { display: block; width: 100%; height: auto; aspect-ratio: 1; background: var(--bg-base); cursor: zoom-in; }
.asm-item.busy { opacity: 0.5; }
/* Corner handle: sets the card's world width, so zoom and size stay independent. */
/* A source card: the logo says where it comes from, the term says what was
   asked. Everything else is on the other side, like every other card here. */
/* The sketch card: a plate carrying one still picture, or the runtime's name
   until there is one. Surface token, not a literal — Rule #7. */
.asm-code { display: flex; align-items: center; justify-content: center; width: 100%; min-height: 56px; background: var(--surface-1); border-radius: 4px; cursor: zoom-in; overflow: hidden; }
.asm-code-shot { display: block; width: 100%; height: auto; }
.asm-code-name { padding: 24px 0; color: rgba(255, 255, 255, 0.55); font-size: var(--flow-fs-sub); letter-spacing: 0.05em; }
.asm-src { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 7px; padding: 12px 10px 14px; cursor: pointer; }
/* The mark is shown as it is — not greyed, not tinted. */
.asm-src-logo { width: 30px; height: 30px; }
.asm-src-term { color: #cfc9f2; font-size: var(--flow-fs-sub); text-align: center; line-height: 1.3; overflow-wrap: anywhere; }
/* A card is as tall as its front. FlowCard lets the taller face set the
   height and leaves the size to the page, and this page sets only the width:
   since 3612dd11 put the record of a run and the looked-up article on the
   back, the back stretched a card of about 200 px to many times its width.
   Placed absolutely, the back fills the card and its body scrolls, the way
   MediaGridCell holds it in a cell. */
.canvas :deep(.asm-item.two > .face.back) { position: absolute; inset: 0; }
/* Surplus material the route cannot consume — honest, not silently dropped. */
.asm-surplus { display: inline-flex; align-items: center; justify-content: center; width: 15px; height: 15px; margin-right: 4px; border-radius: 50%; background: #3a2e12; color: #e0b24a; border: 1px solid #6a531c; font-size: 11px; line-height: 1; cursor: help; flex-shrink: 0; }
.asm-surplus.err { background: #3a1620; color: #e0568a; border-color: #6a2036; }
.asm-surplus.words { font-size: 9px; letter-spacing: 0.4px; }

/* The action zone: a soft field, not a frame. It brightens while material is
   in hand, and keeps a faint edge while it holds material. */
.zone { position: absolute; border-radius: 50%; pointer-events: none; box-sizing: border-box; --zfr: 0.055;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.045) 0%, rgba(255, 255, 255, 0.02) 58%, rgba(255, 255, 255, 0) 70%);
  transition: background 0.25s; }
/* The rim is no drawn line: two soft blobs, slowly counter-rotating, whose
   inset glow makes the edge flow irregularly. Transform-only — compositor
   work, no repaint per frame. */
.zone::before, .zone::after { content: ''; position: absolute; inset: -1.5%;
  border-radius: 48% 52% 51% 49% / 52% 47% 53% 48%;
  box-shadow: inset 0 0 26px rgb(255 255 255 / var(--zfr));
  animation: zfringe 26s linear infinite; }
.zone::after { inset: -0.5%; border-radius: 51% 49% 47% 53% / 49% 53% 48% 52%; animation-duration: 19s; animation-direction: reverse; }
@keyframes zfringe { to { transform: rotate(1turn); } }
.zone.holds { --zfr: 0.1; }
.zone.glow { --zfr: 0.2;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.09) 0%, rgba(255, 255, 255, 0.04) 58%, rgba(255, 255, 255, 0) 72%); }
.zone-grip { position: absolute; width: 14px; height: 14px; margin: -7px 0 0 -7px; border-radius: 50%;
  background: rgba(255, 255, 255, 0.18); border: 1px solid rgba(255, 255, 255, 0.28); cursor: grab; touch-action: none; }
.zone-grip:hover { background: rgba(255, 255, 255, 0.34); }
.zone-grip:active { cursor: grabbing; }
.zone-size { position: absolute; width: 14px; height: 14px; margin: -7px 0 0 -7px; border-radius: 50%;
  background: rgba(255, 255, 255, 0.12); border: 1px solid rgba(255, 255, 255, 0.22); cursor: ew-resize; touch-action: none; }
.zone-size:hover { background: rgba(255, 255, 255, 0.3); }
.zone-read { position: absolute; display: flex; align-items: center; justify-content: center;
  width: 18px; height: 18px; margin: -9px 0 0 -9px; padding: 0; border-radius: 50%;
  background: rgba(255, 255, 255, 0.12); border: 1px solid rgba(255, 255, 255, 0.22);
  color: rgba(255, 255, 255, 0.55); cursor: pointer; }
.zone-read:hover { background: rgba(255, 255, 255, 0.3); color: #fff; }
.zone-read svg { width: 11px; height: 11px; }
/* Material the zone holds is visibly the material being read. */
.asm-item.inzone,
.doc-card.inzone { outline: 1px solid rgba(255, 255, 255, 0.18); outline-offset: 2px; }

/* The perspective picker: boxless, pulsing, movable. */
.persp { position: absolute; z-index: 6; display: flex; padding: 0; border: none; background: transparent; color: #FFB300; cursor: pointer; filter: drop-shadow(0 0 4px rgba(255, 179, 0, 0.6)); animation: preset-pulse 3.2s ease-in-out infinite; touch-action: none; }
.persp svg { width: var(--flow-glyph-fixture); height: var(--flow-glyph-fixture); }
.persp:hover { filter: drop-shadow(0 0 6px rgba(255, 179, 0, 0.9)); }

/* The plus: the second free fixture — same size step, same drag and the
   same faint breath as the perspective. Open, it turns to a x. */
.addg { position: absolute; z-index: 6; display: flex; padding: 0; border: none; background: transparent; color: #3ecf8e; cursor: pointer; animation: preset-pulse 3.2s ease-in-out infinite; touch-action: none; }
.addg svg { width: var(--flow-glyph-plus); height: var(--flow-glyph-plus); transition: transform 0.18s ease; }
.addg:hover { color: #5fe0a6; }
.addg.open svg { transform: rotate(45deg); }
/* The arc: a box the size of the plus, laid over it, so the options can be
   placed from ITS center. It catches nothing itself — the plus stays clickable. */
.addopt { position: absolute; z-index: 25; width: var(--flow-glyph-plus); height: var(--flow-glyph-plus); pointer-events: none; --ao-r: calc(var(--flow-glyph-fixture) * 1.7); }
.ao { position: absolute; left: 50%; top: 50%; display: flex; flex-direction: column; align-items: center; gap: 3px; padding: 0; border: none; background: transparent; color: #3ecf8e; cursor: pointer; pointer-events: auto; }
.ao svg { width: calc(var(--flow-glyph-fixture) * 0.5); height: calc(var(--flow-glyph-fixture) * 0.5); }
.ao-l { font-size: var(--flow-fs-hint); color: #9a97a8; white-space: nowrap; }
.ao:hover { color: #5fe0a6; }
.ao:hover .ao-l { color: #e9e6fb; }
.ao svg, .ao-l { animation: ao-in 0.18s ease-out both; animation-delay: var(--ao-d, 0ms); }
@keyframes ao-in { from { opacity: 0; transform: scale(0.6); } to { opacity: 1; transform: none; } }
/* Faint, and slow: an invitation, not a signal. Both free fixtures breathe
   in this one rhythm — they mount together, so they stay in phase. */
@keyframes preset-pulse { 0%, 100% { opacity: 0.82; } 50% { opacity: 1; } }

.pb { position: absolute; width: 144px; height: 144px; cursor: grab; touch-action: none; }
.pb:active { cursor: grabbing; }
/* The die of a random perspective, in the yellow of the chooser's centre, where it hangs. */
.pb.draws { --pbub-glyph: #FFC107; }
/* What the run drew is read off this disc, so its name is light on the dark
   ground of the sign, with a halo of that ground. */
.pb.draws :deep(.circle-title__text) {
  color: #fff;
  text-shadow:
    0 0 0.38em #16121f,
    0 0 0.2em #16121f,
    0 0 0.11em #16121f;
}
.pb-surplus { position: absolute; left: -3px; top: -3px; margin: 0; }
/* A LoRA the next run does not load: the disc and its strength greyed. The
   "?" and the way to remove it keep their colour. */
.lora-tile.unused > :not(.asm-surplus):not(.pb-del) { filter: grayscale(1); opacity: 0.45; }
.pb-ord { position: absolute; left: -4px; top: -4px; width: 26px; height: 26px; display: flex; align-items: center; justify-content: center; border: 1px solid #FFB300; border-radius: 50%; background: #16121f; color: #FFB300; font-size: 14px; }
.pb-del { position: absolute; right: -4px; top: -4px; width: 24px; height: 24px; padding: 0; border: 1px solid #3a3358; border-radius: 50%; background: #16121f; color: #8a84a8; font-size: 14px; line-height: 1; cursor: pointer; }
.pb-del:hover { color: #e9e6fb; border-color: #7f77dd; }
/* The LoRA sign, the third free fixture: the violet of the sign, the pulse of the pair. */
.lorag { position: absolute; z-index: 6; display: flex; padding: 0; border: none; background: transparent; color: #a78bfa; cursor: pointer; filter: drop-shadow(0 0 4px rgba(167, 139, 250, 0.55)); animation: preset-pulse 3.2s ease-in-out infinite; touch-action: none; }
.lorag svg { width: var(--flow-glyph-fixture); height: var(--flow-glyph-fixture); }
.lorag:hover { filter: drop-shadow(0 0 6px rgba(167, 139, 250, 0.9)); }
/* The gear: the other corner, lifted clear of the zoom cluster that sits in it,
   at the same resting place it has on Together. */
.fixture-gear {
  position: fixed; z-index: 62; pointer-events: auto;
  right: clamp(0.75rem, 2vw, 1.5rem);
  bottom: calc(var(--flow-footer-clear, 54px) + 2.4rem);
}
/* A LoRA tile: the strength where it is not the trained one, and the net a perspective wears when it brings an adapter — both at the lower left, where no other mark stands. */
.pb-pct { position: absolute; left: -4px; bottom: -4px; height: 22px; padding: 0 7px; display: flex; align-items: center; border: 1px solid #a78bfa; border-radius: 11px; background: #16121f; color: #a78bfa; font-size: 12px; white-space: nowrap; }
.pb-net { position: absolute; left: -4px; bottom: -4px; width: 26px; height: 26px; display: flex; align-items: center; justify-content: center; border: 1px solid #a78bfa; border-radius: 50%; background: #16121f; color: #a78bfa; }
.pb-net svg { width: 17px; height: 17px; }
.pb-net-q { position: absolute; left: -3px; bottom: -3px; margin: 0; }
/* The net beside the model in the create box: a LoRA goes with this run. */
.cr-lora { display: inline-flex; flex: none; margin-inline-start: 6px; color: #a78bfa; }
.cr-lora svg { width: 15px; height: 15px; }
/* The strength half. */
.lora-edit .le-row { display: flex; align-items: baseline; gap: 10px; margin-top: 6px; font-size: 13px; }
.lora-edit .le-axis { align-items: center; }
.lora-edit .le-k { flex: 0 0 64px; color: #8a84a8; }
.lora-edit .le-v { color: #e9e6fb; overflow-wrap: anywhere; }
.lora-edit .le-slider { flex: 1 1 auto; min-width: 0; --ms-thumb-color: #a78bfa; }

/* The free interception prompt — the self-written half of the perspective. */
.persp-edit { position: absolute; z-index: 30; box-sizing: border-box; background: #0b0a12; border: 1px solid #241f38; border-radius: 12px; padding: 10px 12px; box-shadow: 0 12px 32px rgba(0, 0, 0, 0.5); }
.persp-edit:focus-within { border-color: #7f77dd; }
.pe-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
.pe-name { color: #8a84a8; font-size: var(--flow-fs-label); }
.pe-close { padding: 0 2px; border: none; background: none; color: #8a84a8; font-size: 16px; line-height: 1; cursor: pointer; }
.pe-close:hover { color: #e9e6fb; }
.pe-name-input { flex: 1; min-width: 0; margin-right: 8px; padding: 0; background: transparent; border: none; border-bottom: 1px solid transparent; outline: none; color: #8a84a8; font-size: var(--flow-fs-label); font-family: inherit; }
.pe-name-input:hover { border-bottom-color: #241f38; }
.pe-name-input:focus { border-bottom-color: #7f77dd; color: #cfc9f2; }
.pe-name-input::placeholder { color: #55506e; }

/* Which run laid this box down. Set in tabular numbers so a column of boxes
   lines up, and a shade brighter than the name beside it: the name says what
   the box is, the number says which run it belongs to. */
.asm-run {
  flex: 0 0 auto;
  margin-right: 6px;
  font-size: var(--flow-fs-hint);
  line-height: 1;
  font-variant-numeric: tabular-nums;
  color: #9b93c4;
  user-select: none;
}

/* The card's kind, at the head of its bar. It reads as a name, so it stays
   quieter than anything in the card and never competes with the text. */
.asm-type {
  flex: 0 0 auto;
  margin-right: 6px;
  font-size: var(--flow-fs-hint);
  line-height: 1;
  letter-spacing: 0.08em;
  color: #6f6a8a;
  user-select: none;
}
/* The words of the media stand in small letters at the glyphs, and beside
   PROMPT in capitals. */
.asm-type.medium { text-transform: uppercase; }
.pe-keep { display: flex; align-items: center; justify-content: flex-end; gap: 10px; margin-top: 6px; }
.pe-keep-note { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #8a84a8; font-size: var(--flow-fs-label); }
.pe-keep-btn { padding: 3px 10px; border: 1px solid #241f38; border-radius: 999px; background: transparent; color: #8a84a8; font-size: var(--flow-fs-label); font-family: inherit; cursor: pointer; }
.pe-keep-btn:hover:not(:disabled) { border-color: #7f77dd; color: #e9e6fb; }
.pe-keep-btn:disabled { opacity: 0.4; cursor: default; }
.pe-text { display: block; width: 100%; height: 150px; box-sizing: border-box; background: transparent; border: none; outline: none; resize: none; color: #cfc9f2; font-size: var(--flow-fs-body); font-family: var(--font-sans); line-height: 1.5; }

/* The cross of the mesh and the sketch overlays below. The inspect layer that
   once stood here left on 2026-09-22 for the platform's MediaFullscreen. */
.inspect-x { position: absolute; right: 18px; top: 18px; width: 32px; height: 32px; padding: 0; border: 1px solid var(--surface-3); border-radius: 50%; background: transparent; color: #b0b0b0; font-size: 18px; line-height: 1; cursor: pointer; }
.inspect-x:hover { background: var(--surface-2); border-color: var(--surface-4); color: #e8e8e8; }

.view-tools { position: absolute; right: 16px; bottom: var(--flow-footer-clear); display: flex; align-items: center; gap: 4px; }
.view-tools button { display: flex; align-items: center; justify-content: center; min-width: 30px; height: 30px; padding: 0 7px; border: 1px solid var(--surface-3); border-radius: 8px; background: transparent; color: #b0b0b0; cursor: pointer; font-size: var(--flow-fs-body); }
.view-tools button:hover { background: var(--surface-2); border-color: var(--surface-4); }

.fade-enter-active, .fade-leave-active { transition: opacity 0.18s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.sketch-ov { position: fixed; inset: 0; background: rgba(0,0,0,.88); z-index: 60; display: grid; place-items: center; }
.code-box {
  position: relative;
  width: min(1200px, 92vw);
  height: min(760px, 82vh);
}
/* The cross stands above the canvas toolbar: at the box's own corner it lay
   on the toolbar's Done, and a click on Done closed the sketch unsent. */
.sketch-box { position: relative; max-width: min(92vw, 900px); max-height: 88vh; overflow: auto; padding-top: 44px; }
.sketch-box > .inspect-x { top: 0; right: 0; }
.mesh-view { width: min(90vw, 860px); height: min(80vh, 620px); background: var(--bg-base); }
/* The front of a sound card: the player on top, the start of the prompt under
   it, and the hint that holding turns the card at the foot. */
.asm-sound { display: flex; flex-direction: column; gap: 8px; box-sizing: border-box; padding: 10px 0 8px; }
.asm-audio { width: 100%; display: block; flex: 0 0 auto; }
.asm-sound > .ai-sign { margin: 0 10px 0 auto; }
.asm-sound-prompt {
  margin: 0;
  padding: 0 10px;
  color: #cfc9f2;
  font-size: var(--flow-fs-sub);
  line-height: 1.4;
  overflow-wrap: anywhere;
  overflow: hidden;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  line-clamp: 3;
}
.asm-sound-more { margin: auto 0 0; padding: 0 10px; color: #8a84a8; font-size: var(--flow-fs-hint); }
.asm-video { width: 100%; display: block; border-radius: 4px; background: #000; }
</style>
