<template>
  <!-- Root-level guards: a drag released over an overlay island must not trigger
       the browser's default file-drop navigation. -->
  <div class="resona-page" @dragover.prevent @drop.prevent>
    <!-- Canonical three-column workshop stage (assets/compare-stage.css, Rule 13):
         Left:   Eigenes Regal (section.cmp-column, rotatable miniature FlowCard entities + immediate top keep slot on drag)
         Center: Mittelsäule (section.cmp-column: compact show-size .stage-shell / click-to-hold .held-card above + 68ch reading sheet & anchored foot write line below)
         Right:  Agent-Regal · Verlauf (section.cmp-column, direct multi-line expandable literature/scenarios + unkept prior-turn items by type) -->
    <div class="cmp-page together-page">
      <div
        class="cmp-stage together-stage stage"
        :class="{ 'left-folded': userShelfFolded, 'right-folded': agentShelfFolded }"
        @click="onCenterColumnClick"
      >
        <!-- 1. LEFT COLUMN: Eigenes Regal (kept active miniature FlowCard entities) -->
        <section
          ref="userShelfEl"
          class="cmp-column user-shelf col-fold-host"
          :class="{ folded: userShelfFolded }"
        >
          <span class="cmp-name shelf-label">{{ t('resona.userShelfLabel') }}</span>
          <ColumnFold v-model:folded="userShelfFolded" />

          <div class="user-entities">
            <div
              v-if="showUserKeepSlot"
              class="keep-drop-slot"
              :class="{ 'is-over': activeDrag?.hoverZone === 'user' }"
            >
              <span>{{ t('resona.keepInShelf') }}</span>
            </div>

            <template v-for="entry in userShelfEntries" :key="entry.id">
              <!-- Kept MediaBox -->
              <FlowCard
                v-if="entry.kind === 'media'"
                class="shelf-card"
                :class="{ 'just-kept': justKeptId === entry.id, 'origin-placeholder': activeDrag?.id === entry.id }"
                bar
                closable
                scroll
                :close-title="t('resona.removeMemo')"
                :hold-title="t('resonaMediaCard.flipToBack')"
                @grip-down="startTeleportDrag($event, entry.id, 'user')"
                @close="removeAnyItem(entry.id)"
              >
                <template #bar-lead>
                  <span class="bar-lead img">{{ entry.item.brought ? t('resona.broughtLabel') : entry.item.mediaType }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-move"
                    :title="t('resona.placeOnTable')"
                    :aria-label="t('resona.placeOnTable')"
                    @pointerdown.stop
                    @click.stop="placeFromUserShelfToCenter(entry.id)"
                  >→</button>
                </template>
                <MediaCardFront
                  :output-url="entry.item.outputUrl"
                  :media-type="entry.item.mediaType"
                  :run-id="entry.item.runId"
                  :error="entry.item.error"
                  :is-executing="entry.item.stream?.isExecuting.value ?? false"
                  :progress="entry.item.stream?.generationProgress.value ?? 0"
                  :preview-image="entry.item.stream?.previewImage.value ?? null"
                  :model-meta="entry.item.stream?.modelMeta.value ?? null"
                  :stage4-duration-ms="entry.item.stream?.stage4DurationMs.value ?? null"
                  :is-favorited="starOf(entry.item)"
                  @image-click="showBox(entry.item)"
                />
                <template #back="{ flipped }">
                  <MediaCardBack
                    v-bind="backOf(entry.item)"
                    :active="flipped"
                    @toggle-favorite="toggleFavorite(entry.item)"
                    @download="downloadBoxMedia(entry.item)"
                  />
                </template>
              </FlowCard>

              <!-- Kept GraphRunBox -->
              <FlowCard
                v-else-if="entry.kind === 'graph'"
                class="shelf-card is-interactive"
                :class="{ 'just-kept': justKeptId === entry.id, 'is-focused': heldItemId === entry.id, 'origin-placeholder': activeDrag?.id === entry.id }"
                bar
                closable
                scroll
                :close-title="t('resona.removeMemo')"
                :hold-title="t('resonaGraphCard.flipToBack')"
                @grip-down="startTeleportDrag($event, entry.id, 'user')"
                @close="removeAnyItem(entry.id)"
                @click="onCardFocusClick(entry.id, $event, true)"
              >
                <template #bar-lead>
                  <span class="bar-lead wf">{{ t('resonaEntityCard.apparatus') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-move"
                    :title="t('resona.placeOnTable')"
                    :aria-label="t('resona.placeOnTable')"
                    @pointerdown.stop
                    @click.stop="placeFromUserShelfToCenter(entry.id)"
                  >→</button>
                </template>
                <ResonaGraphCard :box="entry.item" @image-click="fullscreenImage = $event" />
                <template #back>
                  <ResonaGraphCardBack :box="entry.item" />
                </template>
              </FlowCard>

              <!-- Kept CompositionBox -->
              <FlowCard
                v-else-if="entry.kind === 'composition'"
                class="shelf-card is-interactive"
                :class="{ 'just-kept': justKeptId === entry.id, 'is-focused': heldItemId === entry.id, 'origin-placeholder': activeDrag?.id === entry.id }"
                bar
                closable
                scroll
                :close-title="t('resona.removeMemo')"
                :hold-title="t('resonaCompositionCard.flipToBack')"
                @grip-down="startTeleportDrag($event, entry.id, 'user')"
                @close="removeAnyItem(entry.id)"
                @click="onCardFocusClick(entry.id, $event, true)"
              >
                <template #bar-lead>
                  <span class="bar-lead img">{{ entry.item.operation }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-move"
                    :title="t('resona.placeOnTable')"
                    :aria-label="t('resona.placeOnTable')"
                    @pointerdown.stop
                    @click.stop="placeFromUserShelfToCenter(entry.id)"
                  >→</button>
                </template>
                <ResonaCompositionCard
                  :url="entry.item.url"
                  :run-id="entry.item.runId"
                  :operation="entry.item.operation"
                  :composed-from="entry.item.composedFrom"
                />
                <template #back>
                  <ResonaCompositionCardBack
                    :operation="entry.item.operation"
                    :motivation="entry.item.motivation"
                    :composed-from="entry.item.composedFrom"
                    :created-at="entry.item.createdAt"
                  />
                </template>
              </FlowCard>

              <!-- Kept PlanCard -->
              <FlowCard
                v-else-if="entry.kind === 'plan'"
                class="shelf-card plan-shelf-card is-interactive"
                :class="{ 'just-kept': justKeptId === entry.id, 'is-focused': heldItemId === entry.id, 'origin-placeholder': activeDrag?.id === entry.id }"
                bar
                closable
                scroll
                :close-title="t('resona.removeMemo')"
                :hold-title="t('resonaMemoCard.flipToBack')"
                @grip-down="startTeleportDrag($event, entry.id, 'user')"
                @close="dismissPlan(entry.id)"
                @click="onCardFocusClick(entry.id, $event, true)"
              >
                <template #bar-lead>
                  <span class="bar-lead plan">{{ t('resona.planLabel') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-move"
                    :title="t('resona.placeOnTable')"
                    :aria-label="t('resona.placeOnTable')"
                    @pointerdown.stop
                    @click.stop="placeFromUserShelfToCenter(entry.id)"
                  >→</button>
                </template>
                <div class="plan-object compact">
                  <div class="plan-card-header">
                    <span v-if="entry.item.title" class="plan-card-title">{{ entry.item.title }}</span>
                    <div class="plan-actions">
                      <button class="plan-copy-btn" @click.stop="copyPlan(entry.item, entry.item.id)">
                        {{ copiedPlanKey === entry.item.id ? t('resona.planCopied') : t('resona.planCopy') }}
                      </button>
                    </div>
                  </div>
                  <p v-if="entry.item.purpose" class="plan-purpose">{{ entry.item.purpose }}</p>
                  <ol v-if="entry.item.steps.length" class="plan-steps">
                    <li v-for="(sx, i) in entry.item.steps" :key="i">{{ sx }}</li>
                  </ol>
                </div>
                <template #back>
                  <ResonaMemoCardBack source="resona" :created-at="entry.item.createdAt" />
                </template>
              </FlowCard>

              <!-- Kept InquiryCard (Forschungsentwurf) -->
              <FlowCard
                v-else-if="entry.kind === 'inquiry'"
                class="shelf-card inquiry-shelf-card is-interactive"
                :class="{ 'just-kept': justKeptId === entry.id, 'is-focused': heldItemId === entry.id, 'origin-placeholder': activeDrag?.id === entry.id }"
                bar
                closable
                scroll
                :close-title="t('resona.removeMemo')"
                :hold-title="t('resonaMemoCard.flipToBack')"
                @grip-down="startTeleportDrag($event, entry.id, 'user')"
                @close="dismissInquiry(entry.id)"
                @click="onCardFocusClick(entry.id, $event, true)"
              >
                <template #bar-lead>
                  <span class="bar-lead inquiry">{{ t('resona.inquiryLabel') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-move"
                    :title="t('resona.placeOnTable')"
                    :aria-label="t('resona.placeOnTable')"
                    @pointerdown.stop
                    @click.stop="placeFromUserShelfToCenter(entry.id)"
                  >→</button>
                </template>
                <div class="inquiry-object compact">
                  <div class="plan-card-header">
                    <span v-if="entry.item.title" class="plan-card-title">{{ entry.item.title }}</span>
                    <div class="plan-actions">
                      <button class="plan-copy-btn" @click.stop="copyInquiry(entry.item, entry.item.id)">
                        {{ copiedPlanKey === entry.item.id ? t('resona.planCopied') : t('resona.inquiryCopy') }}
                      </button>
                    </div>
                  </div>
                  <dl class="inquiry-fields compact-fields">
                    <div v-if="entry.item.observation" class="inquiry-field">
                      <dt>{{ t('resona.inquiryObservationLabel') }}</dt>
                      <dd>{{ entry.item.observation }}</dd>
                    </div>
                    <div v-if="entry.item.question" class="inquiry-field">
                      <dt>{{ t('resona.inquiryQuestionLabel') }}</dt>
                      <dd>{{ entry.item.question }}</dd>
                    </div>
                    <div v-if="entry.item.design" class="inquiry-field">
                      <dt>{{ t('resona.inquiryDesignLabel') }}</dt>
                      <dd>{{ entry.item.design }}</dd>
                    </div>
                    <div v-if="entry.item.format" class="inquiry-field">
                      <dt>{{ t('resona.inquiryFormatLabel') }}</dt>
                      <dd>{{ entry.item.format }}</dd>
                    </div>
                  </dl>
                </div>
                <template #back>
                  <ResonaMemoCardBack source="resona" :created-at="entry.item.createdAt" />
                </template>
              </FlowCard>

              <!-- Kept EntityCard (rotatable paper / scenario / page / note / apparatus) -->
              <FlowCard
                v-else-if="entry.kind === 'entity'"
                class="shelf-card is-interactive"
                :class="{ 'just-kept': justKeptId === entry.id, 'is-focused': heldItemId === entry.id, 'origin-placeholder': activeDrag?.id === entry.id }"
                bar
                closable
                scroll
                :close-title="t('resonaEntityCard.remove')"
                :hold-title="t('resonaEntityCard.flipToBack')"
                @grip-down="startTeleportDrag($event, entry.id, 'user')"
                @close="removeEntity(entry.id)"
                @click="onCardFocusClick(entry.id, $event, true)"
              >
                <template #bar-lead>
                  <span class="bar-lead">{{ entityKindLabel(entry.item.kind) }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-move"
                    :title="t('resona.placeOnTable')"
                    :aria-label="t('resona.placeOnTable')"
                    @pointerdown.stop
                    @click.stop="placeFromUserShelfToCenter(entry.id)"
                  >→</button>
                </template>
                <ResonaEntityCard
                  :kind="entry.item.kind"
                  :name="entry.item.name"
                  :note-kind="entityNoteKind(entry.item)"
                  :cite="entityCite(entry.item)"
                  :excerpt="entry.item.detail"
                  :link="entry.item.link"
                  compact
                  hide-kind
                />
                <template #back>
                  <ResonaEntityCardBack
                    :kind="entry.item.kind"
                    :detail="entry.item.detail"
                    :facts="entry.item.facts"
                    :source="entry.item.source"
                  />
                </template>
              </FlowCard>

              <!-- Kept MemoCard -->
              <FlowCard
                v-else-if="entry.kind === 'memo'"
                class="shelf-card memo-shelf-card"
                :class="{
                  'just-kept': justKeptId === entry.id,
                  collapsed: entry.item.collapsed,
                  'is-interactive': entry.item.source !== 'mine' && !entry.item.collapsed,
                  'is-focused': heldItemId === entry.id,
                  'origin-placeholder': activeDrag?.id === entry.id,
                }"
                bar
                closable
                scroll
                :close-title="t('resona.removeMemo')"
                :hold-title="entry.item.collapsed ? undefined : t('resonaMemoCard.flipToBack')"
                @grip-down="startTeleportDrag($event, entry.id, 'user')"
                @close="dismissMemo(entry.id)"
                @click="entry.item.source !== 'mine' && !entry.item.collapsed ? onCardFocusClick(entry.id, $event, true) : undefined"
              >
                <template #bar-lead>
                  <span class="bar-lead amber">{{ t('resonaEntityCard.note') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-move"
                    :title="t('resona.placeOnTable')"
                    :aria-label="t('resona.placeOnTable')"
                    @pointerdown.stop
                    @click.stop="placeFromUserShelfToCenter(entry.id)"
                  >→</button>
                  <button
                    class="memo-fold"
                    @pointerdown.stop
                    @click.stop="toggleMemoFold(entry.item)"
                    :title="entry.item.collapsed ? t('resona.unfoldMemo') : t('resona.foldMemo')"
                    :aria-label="entry.item.collapsed ? t('resona.unfoldMemo') : t('resona.foldMemo')"
                  >{{ entry.item.collapsed ? '+' : '–' }}</button>
                </template>
                <span v-if="entry.item.collapsed" class="memo-title">{{ entry.item.title }}</span>
                <div v-else class="memo-body compact">
                  <textarea
                    v-if="entry.item.source === 'mine'"
                    class="memo-text memo-write"
                    spellcheck="false"
                    :data-note="entry.item.id"
                    :value="entry.item.text"
                    @input="onNoteInput(entry.item, $event)"
                  ></textarea>
                  <p v-else class="memo-text">{{ entry.item.text }}</p>
                  <span v-if="entry.item.source !== 'mine'" class="memo-attr">
                    {{ entry.item.source === 'brought' ? t('resona.broughtAttr') : t('resona.resonaAttr') }}
                  </span>
                </div>
                <template v-if="!entry.item.collapsed" #back>
                  <ResonaMemoCardBack :source="entry.item.source" :created-at="entry.item.createdAt" />
                </template>
              </FlowCard>
            </template>
          </div>
        </section>

        <!-- 2. CENTER COLUMN: Frameless corners when empty, compact show-size stage ("Zeigen, nicht Auslegen") + click-to-hold full-text sheet + 68ch reading sheet & anchored foot write line -->
        <section
          ref="centerColumnEl"
          class="cmp-column center-column"
          :class="{ 'is-drop-over': (isStageEmpty && !showStageDropSlot) && (activeDrag?.hoverZone === 'center' || externalDragOverCenter) }"
          @dragover.prevent="onCenterExternalDragOver"
          @dragleave="onCenterExternalDragLeave"
          @drop.prevent="onBoardDrop"
          @click="onCenterColumnClick"
        >
          <!-- Empty stage: 0 framed box, + and gear sit framelessly in the top corners -->
          <div
            v-if="isStageEmpty && !showStageDropSlot && !heldItem"
            class="empty-stage-corners"
          >
            <IntakePlus
              class="fixture fixture-plus"
              :disabled="isLoading || isUploading"
              :offers="INTAKE_OFFERS"
              @pick="onIntake"
            />

            <SurfaceGear
              class="fixture-gear"
              :title="t('resona.surfaceSettings')"
              :model-key="activeModel || configuredModel('together')"
              :role-id="placeRoleId('together')"
            >
              <div v-if="canSwitchTogetherMode" class="together-mode-switch" role="group" :aria-label="t('resona.modeSwitchLabel')">
                <span class="together-mode-label">{{ t('resona.modeSwitchLabel') }}</span>
                <div class="together-mode-pills">
                  <button
                    type="button"
                    class="journal-toggle-btn together-mode-btn"
                    :class="{ active: courseTogetherMode === 'workshop' }"
                    :aria-pressed="courseTogetherMode === 'workshop'"
                    data-test="together-mode-workshop"
                    @click="setCourseTogetherMode('workshop')"
                  >{{ t('resona.modeWorkshop') }}</button>
                  <button
                    type="button"
                    class="journal-toggle-btn together-mode-btn"
                    :class="{ active: courseTogetherMode === 'inquiry' }"
                    :aria-pressed="courseTogetherMode === 'inquiry'"
                    data-test="together-mode-inquiry"
                    @click="setCourseTogetherMode('inquiry')"
                  >{{ t('resona.modeInquiry') }}</button>
                </div>
              </div>
              <div v-else-if="isFixedInquiryCourse" class="journal-notice-row together-mode-fixed" data-test="together-mode-fixed">
                <span class="journal-notice-text">{{ t('resona.modeInquiryFixedNotice') }}</span>
              </div>
              <div class="journal-notice-row">
                <span class="journal-notice-text">
                  {{ journalPaused ? t('resona.journalPaused') : t('resona.journalNotice') }}
                </span>
              </div>
              <button class="journal-toggle-btn" @click="toggleJournalPause">
                {{ journalPaused ? t('resona.journalResume') : t('resona.journalPause') }}
              </button>
              <button class="journal-toggle-btn" @click="pendingAction = 'clear_surface'">
                {{ t('resona.surfaceClear') }}
              </button>
              <button
                class="journal-toggle-btn journal-delete-btn"
                :disabled="isLoading"
                @click="pendingAction = 'delete_conversation'"
              >
                {{ t('resona.journalNewDialog') }}
              </button>
            </SurfaceGear>
          </div>

          <!-- Occupied stage: compact show size ("Zeigen, nicht Auslegen"), 0 splitter -->
          <div
            v-else-if="!heldItem"
            ref="stageShellEl"
            class="together-table stage-shell"
            :class="{
              'is-drop-over': activeDrag?.hoverZone === 'center' || externalDragOverCenter,
            }"
          >
            <div class="stage-topbar">
              <IntakePlus
                class="fixture fixture-plus"
                :disabled="isLoading || isUploading"
                :offers="INTAKE_OFFERS"
                @pick="onIntake"
              />

              <SurfaceGear
                class="fixture-gear"
                :title="t('resona.surfaceSettings')"
                :model-key="activeModel || configuredModel('together')"
                :role-id="placeRoleId('together')"
              >
                <div v-if="canSwitchTogetherMode" class="together-mode-switch" role="group" :aria-label="t('resona.modeSwitchLabel')">
                  <span class="together-mode-label">{{ t('resona.modeSwitchLabel') }}</span>
                  <div class="together-mode-pills">
                    <button
                      type="button"
                      class="journal-toggle-btn together-mode-btn"
                      :class="{ active: courseTogetherMode === 'workshop' }"
                      :aria-pressed="courseTogetherMode === 'workshop'"
                      data-test="together-mode-workshop"
                      @click="setCourseTogetherMode('workshop')"
                    >{{ t('resona.modeWorkshop') }}</button>
                    <button
                      type="button"
                      class="journal-toggle-btn together-mode-btn"
                      :class="{ active: courseTogetherMode === 'inquiry' }"
                      :aria-pressed="courseTogetherMode === 'inquiry'"
                      data-test="together-mode-inquiry"
                      @click="setCourseTogetherMode('inquiry')"
                    >{{ t('resona.modeInquiry') }}</button>
                  </div>
                </div>
                <div v-else-if="isFixedInquiryCourse" class="journal-notice-row together-mode-fixed" data-test="together-mode-fixed">
                  <span class="journal-notice-text">{{ t('resona.modeInquiryFixedNotice') }}</span>
                </div>
                <div class="journal-notice-row">
                  <span class="journal-notice-text">
                    {{ journalPaused ? t('resona.journalPaused') : t('resona.journalNotice') }}
                  </span>
                </div>
                <button class="journal-toggle-btn" @click="toggleJournalPause">
                  {{ journalPaused ? t('resona.journalResume') : t('resona.journalPause') }}
                </button>
                <button class="journal-toggle-btn" @click="pendingAction = 'clear_surface'">
                  {{ t('resona.surfaceClear') }}
                </button>
                <button
                  class="journal-toggle-btn journal-delete-btn"
                  :disabled="isLoading"
                  @click="pendingAction = 'delete_conversation'"
                >
                  {{ t('resona.journalNewDialog') }}
                </button>
              </SurfaceGear>
            </div>

            <div
              ref="stageDeckEl"
              class="stage-deck"
              :class="stageDeckClass"
            >
              <div
                v-if="showStageDropSlot"
                class="stage-drop-slot"
                :class="{ 'is-over': activeDrag?.hoverZone === 'center' }"
              >
                <span>{{ t('resona.placeOnTable') }}</span>
              </div>

              <!-- Media: user-placed material or provocations Resona generates in this turn -->
              <FlowCard
                v-for="box in centerMediaBoxes"
                :key="box.id"
                class="stage-card board-node media-node"
                :class="{ 'user-obj': box.brought, 'origin-placeholder': activeDrag?.id === box.id, busy: broughtIntakePending.has(box.id) }"
                bar
                closable
                scroll
                :close-title="box.brought ? t('resona.removeMemo') : t('resona.returnToAgentShelf')"
                :hold-title="t('resonaMediaCard.flipToBack')"
                @grip-down="startTeleportDrag($event, box.id, 'center')"
                @close="closeCenterCard(box.id)"
              >
                <template #bar-lead>
                  <span class="bar-lead img">{{ box.brought ? t('resona.broughtLabel') : box.mediaType }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-keep"
                    :title="t('resona.keepInShelf')"
                    :aria-label="t('resona.keepInShelf')"
                    @pointerdown.stop
                    @click.stop="keepToUserShelf(box.id)"
                  >←</button>
                </template>
                <MediaCardFront
                  :output-url="box.outputUrl"
                  :media-type="box.mediaType"
                  :run-id="box.runId"
                  :error="box.error"
                  :is-executing="box.stream?.isExecuting.value ?? false"
                  :progress="box.stream?.generationProgress.value ?? 0"
                  :preview-image="box.stream?.previewImage.value ?? null"
                  :model-meta="box.stream?.modelMeta.value ?? null"
                  :stage4-duration-ms="box.stream?.stage4DurationMs.value ?? null"
                  :is-favorited="starOf(box)"
                  @image-click="showBox(box)"
                />
                <template #back="{ flipped }">
                  <MediaCardBack
                    v-bind="backOf(box)"
                    :active="flipped"
                    @toggle-favorite="toggleFavorite(box)"
                    @download="downloadBoxMedia(box)"
                  />
                </template>
              </FlowCard>

              <!-- Memos standing on the center stage (room's own notes or brought texts) -->
              <FlowCard
                v-for="m in centerMemoCards"
                :key="m.id"
                class="stage-card board-node memo-node"
                :class="{ collapsed: m.collapsed, 'is-interactive': m.source !== 'mine' && !m.collapsed, 'origin-placeholder': activeDrag?.id === m.id }"
                bar
                closable
                scroll
                :close-title="t('resona.removeMemo')"
                :hold-title="m.collapsed ? undefined : t('resonaMemoCard.flipToBack')"
                @grip-down="startTeleportDrag($event, m.id, 'center')"
                @close="closeCenterCard(m.id)"
                @click="m.source !== 'mine' && !m.collapsed ? onCardFocusClick(m.id, $event) : undefined"
              >
                <template #bar-lead>
                  <span class="bar-lead amber">{{ t('resonaEntityCard.note') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-keep"
                    :title="t('resona.keepInShelf')"
                    :aria-label="t('resona.keepInShelf')"
                    @pointerdown.stop
                    @click.stop="keepToUserShelf(m.id)"
                  >←</button>
                  <button
                    class="memo-fold"
                    @pointerdown.stop
                    @click.stop="toggleMemoFold(m)"
                    :title="m.collapsed ? t('resona.unfoldMemo') : t('resona.foldMemo')"
                    :aria-label="m.collapsed ? t('resona.unfoldMemo') : t('resona.foldMemo')"
                  >{{ m.collapsed ? '+' : '–' }}</button>
                </template>
                <span v-if="m.collapsed" class="memo-title">{{ m.title }}</span>
                <div v-else class="memo-body stage-show">
                  <textarea
                    v-if="m.source === 'mine'"
                    class="memo-text memo-write"
                    spellcheck="false"
                    :data-note="m.id"
                    :value="m.text"
                    @input="onNoteInput(m, $event)"
                  ></textarea>
                  <p v-else class="memo-text show-clamp">{{ m.text }}</p>
                  <span v-if="m.source !== 'mine'" class="memo-attr">
                    {{ m.source === 'brought' ? t('resona.broughtAttr') : t('resona.resonaAttr') }}
                  </span>
                </div>
                <template v-if="!m.collapsed" #back>
                  <ResonaMemoCardBack :source="m.source" :created-at="m.createdAt" />
                </template>
              </FlowCard>

              <!-- Post-production: Bild+Ton / Video+Ton compositions -->
              <FlowCard
                v-for="box in centerCompositionBoxes"
                :key="box.id"
                class="stage-card board-node comp-node is-interactive"
                :class="{ 'origin-placeholder': activeDrag?.id === box.id }"
                bar
                closable
                scroll
                :close-title="t('resona.returnToAgentShelf')"
                :hold-title="t('resonaCompositionCard.flipToBack')"
                @grip-down="startTeleportDrag($event, box.id, 'center')"
                @close="closeCenterCard(box.id)"
                @click="onCardFocusClick(box.id, $event)"
              >
                <template #bar-lead>
                  <span class="bar-lead img">{{ box.operation }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-keep"
                    :title="t('resona.keepInShelf')"
                    :aria-label="t('resona.keepInShelf')"
                    @pointerdown.stop
                    @click.stop="keepToUserShelf(box.id)"
                  >←</button>
                </template>
                <ResonaCompositionCard
                  :url="box.url"
                  :run-id="box.runId"
                  :operation="box.operation"
                  :composed-from="box.composedFrom"
                />
                <template #back>
                  <ResonaCompositionCardBack
                    :operation="box.operation"
                    :motivation="box.motivation"
                    :composed-from="box.composedFrom"
                    :created-at="box.createdAt"
                  />
                </template>
              </FlowCard>

              <!-- Entities recalled onto the stage or saved apparatus anchors -->
              <FlowCard
                v-for="c in centerEntityCards"
                :key="c.id"
                class="stage-card board-node entity-node is-interactive"
                :class="{ 'origin-placeholder': activeDrag?.id === c.id }"
                bar
                closable
                scroll
                :close-title="t('resona.returnToAgentShelf')"
                :hold-title="t('resonaEntityCard.flipToBack')"
                @grip-down="startTeleportDrag($event, c.id, 'center')"
                @close="closeCenterCard(c.id)"
                @click="onCardFocusClick(c.id, $event)"
              >
                <template #bar-lead>
                  <span class="bar-lead">{{ entityKindLabel(c.kind) }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-keep"
                    :title="t('resona.keepInShelf')"
                    :aria-label="t('resona.keepInShelf')"
                    @pointerdown.stop
                    @click.stop="keepToUserShelf(c.id)"
                  >←</button>
                </template>
                <ResonaEntityCard
                  :kind="c.kind"
                  :name="c.name"
                  :note-kind="entityNoteKind(c)"
                  :cite="entityCite(c)"
                  :excerpt="c.detail"
                  :link="c.link"
                  compact
                  hide-kind
                />
                <template #back>
                  <ResonaEntityCardBack :kind="c.kind" :detail="c.detail" :facts="c.facts" :source="c.source" />
                </template>
              </FlowCard>

              <!-- Apparatus runs: Canvas graphs Resona authored in this turn -->
              <FlowCard
                v-for="box in centerGraphBoxes"
                :key="box.id"
                class="stage-card board-node graph-node is-interactive"
                :class="{ 'origin-placeholder': activeDrag?.id === box.id }"
                bar
                closable
                scroll
                :close-title="t('resona.returnToAgentShelf')"
                :hold-title="t('resonaGraphCard.flipToBack')"
                @grip-down="startTeleportDrag($event, box.id, 'center')"
                @close="closeCenterCard(box.id)"
                @click="onCardFocusClick(box.id, $event)"
              >
                <template #bar-lead>
                  <span class="bar-lead wf">{{ t('resonaEntityCard.apparatus') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-keep"
                    :title="t('resona.keepInShelf')"
                    :aria-label="t('resona.keepInShelf')"
                    @pointerdown.stop
                    @click.stop="keepToUserShelf(box.id)"
                  >←</button>
                </template>
                <ResonaGraphCard :box="box" @image-click="fullscreenImage = $event" />
                <template #back>
                  <ResonaGraphCardBack :box="box" />
                </template>
              </FlowCard>

              <!-- Plans in compact show size ("Zeigen, nicht Auslegen"): title, 1-line purpose, all phase heads; click takes in hand -->
              <FlowCard
                v-for="p in centerPlanCards"
                :key="p.id"
                class="stage-card board-node plan-node is-interactive"
                :class="{ 'origin-placeholder': activeDrag?.id === p.id }"
                bar
                closable
                :close-title="t('resona.returnToAgentShelf')"
                :hold-title="t('resonaMemoCard.flipToBack')"
                @grip-down="startTeleportDrag($event, p.id, 'center')"
                @close="closeCenterCard(p.id)"
                @click="onCardFocusClick(p.id, $event)"
              >
                <template #bar-lead>
                  <span class="bar-lead plan">{{ t('resona.planLabel') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-keep"
                    :title="t('resona.keepInShelf')"
                    :aria-label="t('resona.keepInShelf')"
                    @pointerdown.stop
                    @click.stop="keepToUserShelf(p.id)"
                  >←</button>
                </template>
                <div class="plan-object stage-show">
                  <div class="plan-card-header show-head">
                    <span v-if="p.title" class="plan-card-title">{{ p.title }}</span>
                  </div>
                  <p v-if="p.purpose" class="plan-purpose show-line">{{ t('resona.planPurposeLabel') }}: {{ p.purpose }}</p>
                  <ol v-if="p.steps.length" class="plan-steps show-only">
                    <li v-for="(sx, i) in p.steps" :key="i">
                      <span class="step-num">{{ i + 1 }}.</span>
                      <span class="step-head">{{ stepShowLabel(sx) }}</span>
                    </li>
                  </ol>
                </div>
                <template #back>
                  <ResonaMemoCardBack source="resona" :created-at="p.createdAt" />
                </template>
              </FlowCard>

              <!-- Research designs ([[INQUIRY: ...]]) in compact show size ("Zeigen, nicht Auslegen"): title + 4 structured fields -->
              <FlowCard
                v-for="q in centerInquiryCards"
                :key="q.id"
                class="stage-card board-node inquiry-node is-interactive"
                :class="{ 'origin-placeholder': activeDrag?.id === q.id }"
                bar
                closable
                :close-title="t('resona.returnToAgentShelf')"
                :hold-title="t('resonaMemoCard.flipToBack')"
                @grip-down="startTeleportDrag($event, q.id, 'center')"
                @close="closeCenterCard(q.id)"
                @click="onCardFocusClick(q.id, $event)"
              >
                <template #bar-lead>
                  <span class="bar-lead inquiry">{{ t('resona.inquiryLabel') }}</span>
                </template>
                <template #bar>
                  <button
                    type="button"
                    class="bar-keep"
                    :title="t('resona.keepInShelf')"
                    :aria-label="t('resona.keepInShelf')"
                    @pointerdown.stop
                    @click.stop="keepToUserShelf(q.id)"
                  >←</button>
                </template>
                <div class="inquiry-object stage-show">
                  <div class="plan-card-header show-head">
                    <span v-if="q.title" class="plan-card-title">{{ q.title }}</span>
                  </div>
                  <dl class="inquiry-fields stage-fields">
                    <div v-if="q.observation" class="inquiry-field">
                      <dt>{{ t('resona.inquiryObservationLabel') }}</dt>
                      <dd>{{ q.observation }}</dd>
                    </div>
                    <div v-if="q.question" class="inquiry-field">
                      <dt>{{ t('resona.inquiryQuestionLabel') }}</dt>
                      <dd>{{ q.question }}</dd>
                    </div>
                    <div v-if="q.design" class="inquiry-field">
                      <dt>{{ t('resona.inquiryDesignLabel') }}</dt>
                      <dd>{{ q.design }}</dd>
                    </div>
                    <div v-if="q.format" class="inquiry-field">
                      <dt>{{ t('resona.inquiryFormatLabel') }}</dt>
                      <dd>{{ q.format }}</dd>
                    </div>
                  </dl>
                </div>
                <template #back>
                  <ResonaMemoCardBack source="resona" :created-at="q.createdAt" />
                </template>
              </FlowCard>
            </div>
          </div>

          <!-- Card focus ("In die Hand nehmen" from stage, Eigenes Regal, or Agent-Regal): unclipped summary & structured plan view -->
          <div
            v-if="heldItem"
            class="held-stage-backdrop"
          >
            <FlowCard
              v-if="heldItem.kind === 'plan'"
              class="held-card plan-node"
              bar
              closable
              scroll
              :close-title="t('resona.closeFocus')"
              :hold-title="t('resonaMemoCard.flipToBack')"
              @grip-down="startTeleportDrag($event, heldItem.id, heldItem.zone)"
              @close="closeHeldFocus()"
            >
              <template #bar-lead>
                <span class="bar-lead plan">{{ t('resona.planLabel') }}</span>
              </template>
              <template #bar>
                <button
                  v-if="heldItem.zone !== 'user'"
                  type="button"
                  class="bar-keep"
                  :title="t('resona.keepInShelf')"
                  :aria-label="t('resona.keepInShelf')"
                  @pointerdown.stop
                  @click.stop="keepHeldToUserShelf(heldItem.id)"
                >←</button>
                <button
                  v-if="heldItem.zone !== 'center'"
                  type="button"
                  class="bar-move"
                  :title="t('resona.placeOnTable')"
                  :aria-label="t('resona.placeOnTable')"
                  @pointerdown.stop
                  @click.stop="placeHeldOnCenterStage(heldItem.id)"
                >→</button>
              </template>
              <div class="plan-object held-full" :dir="heldCourtesyActive ? courtesyProseDir : undefined">
                <div class="plan-card-header">
                  <span v-if="heldDisplayedPlan?.title" class="plan-card-title">{{ heldDisplayedPlan.title }}</span>
                  <div class="plan-actions" dir="ltr">
                    <span v-if="heldCourtesyActive" class="courtesy-inline-badge">
                      {{ t('resona.courtesyTranslationBadge', { lang: courtesyLangLabel }) }}
                    </span>
                    <button
                      v-if="heldCanCourtesyTranslate || heldCourtesyActive || heldCourtesyTranslating"
                      type="button"
                      class="plan-copy-btn courtesy"
                      :class="{ active: heldCourtesyActive }"
                      :disabled="heldCourtesyTranslating"
                      @pointerdown.stop
                      @click.stop="toggleHeldCourtesyTranslation()"
                    >
                      <span v-if="heldCourtesyTranslating" class="wait-ring courtesy-btn-ring"></span>
                      <span>
                        {{
                          heldCourtesyTranslating
                            ? t('resona.courtesyTranslating', { lang: courtesyLangLabel })
                            : heldCourtesyActive
                              ? t('resona.showOriginal')
                              : t('resona.courtesyTranslate', { lang: courtesyLangLabel })
                        }}
                      </span>
                    </button>
                    <button class="plan-copy-btn" @click.stop="copyPlan(heldDisplayedPlan!, heldItem.item.id)">
                      {{ copiedPlanKey === heldItem.item.id ? t('resona.planCopied') : t('resona.planCopy') }}
                    </button>
                    <button class="plan-copy-btn amber" @click.stop="liftPlan(heldDisplayedPlan!)">{{ t('resona.notePlan') }}</button>
                  </div>
                </div>
                <div v-if="heldCourtesyError" class="courtesy-inline-err" role="alert">{{ heldCourtesyError }}</div>
                <div v-if="heldDisplayedPlan?.purpose" class="plan-purpose">
                  <span class="plan-purpose-tag">{{ t('resona.planPurposeLabel') }}</span>
                  <span class="plan-purpose-text"><EmphasisText :text="heldDisplayedPlan.purpose" /></span>
                </div>
                <ol v-if="heldDisplayedPlan?.steps.length" class="plan-steps">
                  <li v-for="(sx, i) in heldDisplayedPlan.steps" :key="i" class="plan-phase-item">
                    <span class="phase-index">{{ i + 1 }}.</span>
                    <div class="phase-content">
                      <template v-if="splitStepLead(sx)">
                        <strong class="phase-head">{{ splitStepLead(sx)!.head }}</strong>
                        <span class="phase-tail"><EmphasisText :text="splitStepLead(sx)!.tail" /></span>
                      </template>
                      <span v-else class="phase-single"><EmphasisText :text="sx" /></span>
                    </div>
                  </li>
                </ol>
                <p v-for="(x, i) in (heldDisplayedPlan?.extra || [])" :key="'x' + i" class="plan-extra"><EmphasisText :text="x" /></p>
              </div>
              <template #back>
                <ResonaMemoCardBack source="resona" :created-at="heldItem.item.createdAt" />
              </template>
            </FlowCard>

            <FlowCard
              v-else-if="heldItem.kind === 'inquiry'"
              class="held-card inquiry-node"
              bar
              closable
              scroll
              :close-title="t('resona.closeFocus')"
              :hold-title="t('resonaMemoCard.flipToBack')"
              @grip-down="startTeleportDrag($event, heldItem.id, heldItem.zone)"
              @close="closeHeldFocus()"
            >
              <template #bar-lead>
                <span class="bar-lead inquiry">{{ t('resona.inquiryLabel') }}</span>
              </template>
              <template #bar>
                <button
                  v-if="heldItem.zone !== 'user'"
                  type="button"
                  class="bar-keep"
                  :title="t('resona.keepInShelf')"
                  :aria-label="t('resona.keepInShelf')"
                  @pointerdown.stop
                  @click.stop="keepHeldToUserShelf(heldItem.id)"
                >←</button>
                <button
                  v-if="heldItem.zone !== 'center'"
                  type="button"
                  class="bar-move"
                  :title="t('resona.placeOnTable')"
                  :aria-label="t('resona.placeOnTable')"
                  @pointerdown.stop
                  @click.stop="placeHeldOnCenterStage(heldItem.id)"
                >→</button>
              </template>
              <div class="inquiry-object held-full">
                <div class="plan-card-header">
                  <span v-if="heldItem.item.title" class="plan-card-title">{{ heldItem.item.title }}</span>
                  <div class="plan-actions">
                    <button class="plan-copy-btn" @click.stop="copyInquiry(heldItem.item, heldItem.item.id)">
                      {{ copiedPlanKey === heldItem.item.id ? t('resona.planCopied') : t('resona.inquiryCopy') }}
                    </button>
                    <button class="plan-copy-btn amber" @click.stop="liftInquiry(heldItem.item)">{{ t('resona.noteInquiry') }}</button>
                  </div>
                </div>
                <dl class="inquiry-fields held-fields">
                  <div v-if="heldItem.item.observation" class="inquiry-field-card">
                    <dt class="inquiry-field-tag">{{ t('resona.inquiryObservationLabel') }}</dt>
                    <dd class="inquiry-field-val"><EmphasisText :text="heldItem.item.observation" /></dd>
                  </div>
                  <div v-if="heldItem.item.question" class="inquiry-field-card">
                    <dt class="inquiry-field-tag">{{ t('resona.inquiryQuestionLabel') }}</dt>
                    <dd class="inquiry-field-val"><EmphasisText :text="heldItem.item.question" /></dd>
                  </div>
                  <div v-if="heldItem.item.design" class="inquiry-field-card">
                    <dt class="inquiry-field-tag">{{ t('resona.inquiryDesignLabel') }}</dt>
                    <dd class="inquiry-field-val"><EmphasisText :text="heldItem.item.design" /></dd>
                  </div>
                  <div v-if="heldItem.item.format" class="inquiry-field-card">
                    <dt class="inquiry-field-tag">{{ t('resona.inquiryFormatLabel') }}</dt>
                    <dd class="inquiry-field-val"><EmphasisText :text="heldItem.item.format" /></dd>
                  </div>
                </dl>
                <p v-for="(x, i) in heldItem.item.extra" :key="'qx' + i" class="plan-extra"><EmphasisText :text="x" /></p>
              </div>
              <template #back>
                <ResonaMemoCardBack source="resona" :created-at="heldItem.item.createdAt" />
              </template>
            </FlowCard>

            <FlowCard
              v-else-if="heldItem.kind === 'entity'"
              class="held-card entity-node"
              bar
              closable
              scroll
              :close-title="t('resona.closeFocus')"
              :hold-title="t('resonaEntityCard.flipToBack')"
              @grip-down="startTeleportDrag($event, heldItem.id, heldItem.zone)"
              @close="closeHeldFocus()"
            >
              <template #bar-lead>
                <span class="bar-lead">{{ entityKindLabel(heldItem.item.kind) }}</span>
              </template>
              <template #bar>
                <button
                  v-if="heldItem.zone !== 'user'"
                  type="button"
                  class="bar-keep"
                  :title="t('resona.keepInShelf')"
                  :aria-label="t('resona.keepInShelf')"
                  @pointerdown.stop
                  @click.stop="keepHeldToUserShelf(heldItem.id)"
                >←</button>
                <button
                  v-if="heldItem.zone !== 'center'"
                  type="button"
                  class="bar-move"
                  :title="t('resona.placeOnTable')"
                  :aria-label="t('resona.placeOnTable')"
                  @pointerdown.stop
                  @click.stop="placeHeldOnCenterStage(heldItem.id)"
                >→</button>
              </template>
              <ResonaEntityCard
                :kind="heldItem.item.kind"
                :name="heldItem.item.name"
                :note-kind="entityNoteKind(heldItem.item)"
                :cite="entityCite(heldItem.item)"
                :excerpt="heldItem.item.detail"
                :profile="heldItem.item.profile"
                :facts="heldItem.item.facts"
                :link="heldItem.item.link"
                :source="heldItem.item.source"
                :dossier="heldEntityDossier"
                :loading-dossier="heldEntityLoadingDossier"
                :can-courtesy-translate="heldCanCourtesyTranslate"
                :courtesy-lang-label="courtesyLangLabel"
                :courtesy-translation-active="heldCourtesyActive"
                :courtesy-translating="heldCourtesyTranslating"
                :courtesy-translation-error="heldCourtesyError"
                :courtesy-dossier-translation="heldCourtesyDossierTranslation"
                :courtesy-text-translation="heldCourtesyEntityTextTranslation"
                :prose-dir="courtesyProseDir"
                focused
                hide-kind
                @toggle-courtesy-translation="toggleHeldCourtesyTranslation()"
              />
              <template #back>
                <ResonaEntityCardBack
                  :kind="heldItem.item.kind"
                  :detail="heldEntityBackDetail"
                  :facts="heldEntityBackFacts"
                  :source="heldItem.item.source"
                  :can-courtesy-translate="heldCanCourtesyTranslate && !!heldEntityBackDetail"
                  :courtesy-lang-label="courtesyLangLabel"
                  :courtesy-translation-active="heldCourtesyActive"
                  :courtesy-translating="heldCourtesyTranslating"
                  :courtesy-translation-error="heldCourtesyError"
                  :translated-detail="heldEntityTranslatedBackDetail"
                  :prose-dir="courtesyProseDir"
                  focused
                  @toggle-courtesy-translation="toggleHeldCourtesyTranslation()"
                />
              </template>
            </FlowCard>

            <FlowCard
              v-else-if="heldItem.kind === 'memo'"
              class="held-card memo-node"
              bar
              closable
              scroll
              :close-title="t('resona.closeFocus')"
              :hold-title="t('resonaMemoCard.flipToBack')"
              @grip-down="startTeleportDrag($event, heldItem.id, heldItem.zone)"
              @close="closeHeldFocus()"
            >
              <template #bar-lead>
                <span class="bar-lead amber">{{ t('resonaEntityCard.note') }}</span>
              </template>
              <template #bar>
                <button
                  v-if="heldItem.zone !== 'user'"
                  type="button"
                  class="bar-keep"
                  :title="t('resona.keepInShelf')"
                  :aria-label="t('resona.keepInShelf')"
                  @pointerdown.stop
                  @click.stop="keepHeldToUserShelf(heldItem.id)"
                >←</button>
                <button
                  v-if="heldItem.zone !== 'center'"
                  type="button"
                  class="bar-move"
                  :title="t('resona.placeOnTable')"
                  :aria-label="t('resona.placeOnTable')"
                  @pointerdown.stop
                  @click.stop="placeHeldOnCenterStage(heldItem.id)"
                >→</button>
              </template>
              <div class="memo-body held-memo" :dir="heldCourtesyActive ? courtesyProseDir : undefined">
                <div
                  v-if="heldCanCourtesyTranslate || heldCourtesyActive || heldCourtesyTranslating"
                  class="held-memo-courtesy"
                  dir="ltr"
                >
                  <span v-if="heldCourtesyActive" class="courtesy-inline-badge">
                    {{ t('resona.courtesyTranslationBadge', { lang: courtesyLangLabel }) }}
                  </span>
                  <button
                    type="button"
                    class="plan-copy-btn courtesy"
                    :class="{ active: heldCourtesyActive }"
                    :disabled="heldCourtesyTranslating"
                    @pointerdown.stop
                    @click.stop="toggleHeldCourtesyTranslation()"
                  >
                    <span v-if="heldCourtesyTranslating" class="wait-ring courtesy-btn-ring"></span>
                    <span>
                      {{
                        heldCourtesyTranslating
                          ? t('resona.courtesyTranslating', { lang: courtesyLangLabel })
                          : heldCourtesyActive
                            ? t('resona.showOriginal')
                            : t('resona.courtesyTranslate', { lang: courtesyLangLabel })
                      }}
                    </span>
                  </button>
                </div>
                <div v-if="heldCourtesyError" class="courtesy-inline-err" role="alert">{{ heldCourtesyError }}</div>
                <p class="memo-text"><EmphasisText :text="heldDisplayedMemoText" /></p>
                <span v-if="heldItem.item.source !== 'mine'" class="memo-attr">
                  {{ heldItem.item.source === 'brought' ? t('resona.broughtAttr') : t('resona.resonaAttr') }}
                </span>
              </div>
              <template #back>
                <ResonaMemoCardBack :source="heldItem.item.source" :created-at="heldItem.item.createdAt" />
              </template>
            </FlowCard>

            <FlowCard
              v-else-if="heldItem.kind === 'graph'"
              class="held-card graph-node"
              bar
              closable
              scroll
              :close-title="t('resona.closeFocus')"
              :hold-title="t('resonaGraphCard.flipToBack')"
              @grip-down="startTeleportDrag($event, heldItem.id, heldItem.zone)"
              @close="closeHeldFocus()"
            >
              <template #bar-lead>
                <span class="bar-lead wf">{{ t('resonaEntityCard.apparatus') }}</span>
              </template>
              <template #bar>
                <button
                  v-if="heldItem.zone !== 'user'"
                  type="button"
                  class="bar-keep"
                  :title="t('resona.keepInShelf')"
                  :aria-label="t('resona.keepInShelf')"
                  @pointerdown.stop
                  @click.stop="keepHeldToUserShelf(heldItem.id)"
                >←</button>
                <button
                  v-if="heldItem.zone !== 'center'"
                  type="button"
                  class="bar-move"
                  :title="t('resona.placeOnTable')"
                  :aria-label="t('resona.placeOnTable')"
                  @pointerdown.stop
                  @click.stop="placeHeldOnCenterStage(heldItem.id)"
                >→</button>
              </template>
              <ResonaGraphCard :box="heldItem.item" @image-click="fullscreenImage = $event" />
              <template #back>
                <ResonaGraphCardBack :box="heldItem.item" />
              </template>
            </FlowCard>

            <FlowCard
              v-else-if="heldItem.kind === 'composition'"
              class="held-card comp-node"
              bar
              closable
              scroll
              :close-title="t('resona.closeFocus')"
              :hold-title="t('resonaCompositionCard.flipToBack')"
              @grip-down="startTeleportDrag($event, heldItem.id, heldItem.zone)"
              @close="closeHeldFocus()"
            >
              <template #bar-lead>
                <span class="bar-lead img">{{ heldItem.item.operation }}</span>
              </template>
              <template #bar>
                <button
                  v-if="heldItem.zone !== 'user'"
                  type="button"
                  class="bar-keep"
                  :title="t('resona.keepInShelf')"
                  :aria-label="t('resona.keepInShelf')"
                  @pointerdown.stop
                  @click.stop="keepHeldToUserShelf(heldItem.id)"
                >←</button>
                <button
                  v-if="heldItem.zone !== 'center'"
                  type="button"
                  class="bar-move"
                  :title="t('resona.placeOnTable')"
                  :aria-label="t('resona.placeOnTable')"
                  @pointerdown.stop
                  @click.stop="placeHeldOnCenterStage(heldItem.id)"
                >→</button>
              </template>
              <ResonaCompositionCard
                :url="heldItem.item.url"
                :run-id="heldItem.item.runId"
                :operation="heldItem.item.operation"
                :composed-from="heldItem.item.composedFrom"
              />
              <template #back>
                <ResonaCompositionCardBack
                  :operation="heldItem.item.operation"
                  :motivation="heldItem.item.motivation"
                  :composed-from="heldItem.item.composedFrom"
                  :created-at="heldItem.item.createdAt"
                />
              </template>
            </FlowCard>
          </div>

          <SurfaceConfirm
            v-if="pendingAction"
            :text="confirmText"
            :yes="confirmYes"
            :cancel="t('resona.cancel')"
            :danger="pendingAction === 'delete_conversation'"
            :disabled="pendingAction === 'delete_conversation' && isLoading"
            @confirm="runPendingAction()"
            @cancel="pendingAction = null"
          />

          <!-- Lower zone of Mittelsäule: centered 68ch frameless reading sheet + permanently anchored foot write line -->
          <div
            class="speech-zone dialogue-region"
            :class="{
              'solo-turn': isStageEmpty && !showStageDropSlot && !heldItem,
              'is-sheet-hidden': !!heldItem,
            }"
          >
            <ResonaVoice
              flow
              :sheet-hidden="!!heldItem"
              :trail="voiceTrail"
              :streaming-id="streamingIdx ?? undefined"
              :speak="speakState"
              :lift-label="t('resona.noteReply')"
              :sounding="isSounding"
              :preparing="isPreparing"
              :blocked="isBlocked"
              :tap-label="t('resona.tapToHear')"
              :can-replay="speechAvailable"
              :replay-label="t('resona.hearAgain')"
              :coupling="voiceCoupling"
              :line-empty="!userInput && !isLoading"
              :status-note="waitingForTablePictures ? (promptPhaseText || t('llmStatus.phaseCheckingImage')) : promptPhaseText"
              :pre-turn-waiting="waitingForTablePictures"
              :error-note="draftRestoredNotice"
              @lift="onVoiceLift"
              @replay="onVoiceReplay"
              @reveal-done="onRevealDone"
            >
              <template #speakline>
                <div class="speak-col">
                  <div v-if="attachedImagePreview" class="attachment-row">
                    <div class="attachment-thumb">
                      <img :src="attachedImagePreview" alt="" />
                      <button class="attachment-remove" :title="t('resona.removeImage')" @click="removeAttachment">&times;</button>
                    </div>
                  </div>

                  <!-- The open line: white, left-aligned, frameless, Enter sends. -->
                  <textarea
                    ref="pageInputRef"
                    v-model="userInput"
                    class="write-line"
                    spellcheck="false"
                    rows="1"
                    :disabled="isLoading"
                    @keydown.enter.exact.prevent="sendMessage"
                  ></textarea>
                  <input ref="fileInputRef" type="file" accept="image/*" class="hidden-file-input" @change="onFileSelected" />
                </div>
              </template>
            </ResonaVoice>
          </div>
        </section>

        <!-- 3. RIGHT COLUMN: Agent-Regal · Verlauf (direct literature/scenarios + unkept prior-turn items by type) -->
        <section
          ref="agentShelfEl"
          class="cmp-column agent-shelf col-fold-host"
          :class="{ folded: agentShelfFolded }"
        >
          <ColumnFold v-model:folded="agentShelfFolded" />
          <span class="cmp-name shelf-label">{{ t('resona.agentShelfLabel') }}</span>

          <div class="agent-shelf-body">
            <div v-if="!agentShelfGroups.length" class="quiet-empty">
              {{ t('resona.agentShelfEmpty') }}
            </div>
            <div v-for="group in agentShelfGroups" :key="group.key" class="hist-group ag-group">
              <div class="hist-group-head ag-group-hd">
                <span>{{ group.label }}</span>
                <span class="ag-group-cnt">{{ group.rows.length }}</span>
              </div>
              <div
                v-for="row in group.rows"
                :key="row.id"
                class="hist-row ag-item"
                :class="{
                  'current-turn': row.isCurrentTurn,
                  'is-focused': heldItemId === row.id,
                  returned: returnedShelfId === row.id,
                  'origin-placeholder': activeDrag?.id === row.id,
                }"
                tabindex="0"
                role="button"
                :aria-expanded="heldItemId === row.id"
                :title="row.tooltip"
                @pointerdown="onAgentItemPointerDown($event, row.id)"
                @keydown.enter.self.prevent="activateAgentRowFocus(row.id)"
              >
                <div class="ag-row">
                  <div class="ag-main">
                    <div class="ag-meta-line" :class="{ older: !row.isCurrentTurn }">
                      <span class="hist-turn">#{{ row.turn }}</span>
                      <span v-if="row.cite" class="ag-cite">· {{ row.cite }}</span>
                    </div>
                    <div class="ag-label hist-text">{{ row.title }}</div>
                  </div>
                  <div class="ag-acts">
                    <button
                      type="button"
                      class="hist-keep"
                      :title="t('resona.keepInShelf')"
                      :aria-label="t('resona.keepInShelf')"
                      @pointerdown.stop
                      @click.stop="moveFromAgentShelfToUserShelf(row.id)"
                    >←</button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>

    <Teleport to="body">
      <div
        v-if="activeDrag"
        class="teleport-drag-ghost"
        :style="{ left: activeDrag.x + 'px', top: activeDrag.y + 'px' }"
        aria-hidden="true"
      >
        <div class="tdg-bar">
          <span class="bar-lead" :class="activeDrag.leadClass">{{ activeDrag.leadLabel }}</span>
          <span class="tdg-grip"></span>
        </div>
        <div class="tdg-body">
          <div v-if="activeDrag.cite" class="tdg-cite">{{ activeDrag.cite }}</div>
          <div class="tdg-title">{{ activeDrag.title }}</div>
        </div>
      </div>
    </Teleport>

    <MediaFullscreen
      :src="fullscreenImage"
      :back="fullscreenBox ? backOf(fullscreenBox) : null"
      @close="closeFullscreen"
      @toggle-favorite="fullscreenBox && toggleFavorite(fullscreenBox)"
      @download="fullscreenBox && downloadBoxMedia(fullscreenBox)"
    />

    <PlatformVoice ref="platformVoice" :anchors="platformVoiceAnchors" />
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, shallowReactive, shallowRef, triggerRef, watch } from 'vue'
import MediaFullscreen from '@/components/MediaFullscreen.vue'
import type { MediaBack } from '@/components/mediaBack'
import { useI18n } from 'vue-i18n'
import { SUPPORTED_LANGUAGES, getLanguageDir } from '@/i18n'
import { useUserPreferencesStore } from '@/stores/userPreferences'
import { useFavoritesStore } from '@/stores/favorites'
import { useLabAuthStore } from '@/stores/labAuth'
import { sseEvents } from '@/lib/sseStream'
import { ChatStreamError } from '@/lib/chatTurn'
import { usePromptPhaseText } from '@/composables/usePromptPhaseText'
import { markRunInterrupted, type RunOwner } from '@/composables/useRunPlace'
import { refusalKeyOf, reportRefusal } from '@/composables/useLabRun'
import { useDeviceId } from '@/composables/useDeviceId'
import { useGenerationStream, safetyBlockOf } from '@/composables/useGenerationStream'
import { startCanvasRun, fetchCanvasPartial, type CanvasRunHandle } from '@/composables/useCanvasRunStream'
import {
  useMaterialIntake,
  uploadCheckedImage,
  uploadCheckedImageFromUrl,
  runPicturePath,
  quickTextSafetyCheck,
  type QuickSafetyResult,
} from '@/composables/useMaterialIntake'
import { imageInputRoute, namedPictureParams } from '@/composables/useMaterialRouting'
import { RASTER_IMAGE_MODEL_SINGLE_DEFAULT } from '@/data/rasterImageModels'
import type { AsmItem } from '@/composables/useAssemblageBoard'
import { useSafetyEventStore } from '@/stores/safetyEvent'
import { usePageContextStore } from '@/stores/pageContext'
import type { PageContext } from '@/composables/usePageContext'
import { readStageCopy, writeStageCopy, settleStageCopy, forgetBoard, type BoardPayload } from './resona_board_memory'
import { useKeptBoard } from '@/composables/useKeptBoard'
import IntakePlus, { type IntakeKind } from '@/components/IntakePlus.vue'
import SurfaceGear from '@/components/SurfaceGear.vue'
import { configuredModel, placeRoleId, registerLoaded } from '@/composables/useModelRegister'
import SurfaceConfirm from '@/components/SurfaceConfirm.vue'
import { useDirectWriting, growWriteLine } from '@/composables/useDirectWriting'
import ColumnFold from '@/components/ColumnFold.vue'
import EmphasisText from '@/components/EmphasisText.vue'
import FlowCard from '@/components/FlowCard.vue'
import ResonaEntityCard, {
  type LibraryDossierView,
  type LibraryDossierTranslationView,
} from '@/components/ResonaEntityCard.vue'
import ResonaEntityCardBack from '@/components/ResonaEntityCardBack.vue'
import MediaCardFront from '@/components/MediaCardFront.vue'
import MediaCardBack from '@/components/MediaCardBack.vue'
import ResonaGraphCard from '@/components/ResonaGraphCard.vue'
import ResonaGraphCardBack from '@/components/ResonaGraphCardBack.vue'
import ResonaCompositionCard from '@/components/ResonaCompositionCard.vue'
import ResonaCompositionCardBack from '@/components/ResonaCompositionCardBack.vue'
import ResonaMemoCardBack, { type MemoSource } from '@/components/ResonaMemoCardBack.vue'
import type { GraphRunBox, GraphProgressRow, GraphResultItem } from './resona_graph_types'
import ResonaVoice from '@/components/ResonaVoice.vue'
import { useSpeech, useSpokenTurn, speechTrace, primeSpeech, splitForSpeech } from '@/composables/useSpeech'
import type { VoiceUtterance, SpeakState } from '@/components/ResonaVoice.vue'
import PlatformVoice, {
  type PlatformVoiceHandle,
  type VoiceAnchor as PlatformVoiceAnchor,
} from '@/components/PlatformVoice.vue'
import { apiBase, type TogetherProfile } from '@/services/labApi'
import { HELD_ADDRESS, downloadBlob, downloadMedia, mediaExtension } from '@/lib/downloadMedia'

const { t, locale } = useI18n()
// The stream of this page's own turn: the reply spot follows it, not a
// generation, a picture check or a Help turn running beside it.
const chatRun = shallowRef<RunOwner | null>(null)
const { promptPhaseText } = usePromptPhaseText({ owner: () => chatRun.value })
const draftRestoredNotice = ref('')
const returnedShelfId = ref<string | null>(null)
let returnedShelfTimer: ReturnType<typeof setTimeout> | null = null
const activeModel = ref('')
registerLoaded()
const userPreferences = useUserPreferencesStore()
const favoritesStore = useFavoritesStore()
const labAuth = useLabAuthStore()
const deviceId = useDeviceId()
const activeDeviceId = () => useDeviceId()

function safeGetLocal(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}
function safeSetLocal(key: string, val: string): void {
  try {
    localStorage.setItem(key, val)
  } catch {
    /* ignore storage errors */
  }
}
function safeRemoveLocal(key: string): void {
  try {
    localStorage.removeItem(key)
  } catch {
    /* ignore storage errors */
  }
}
const pageContextStore = usePageContextStore()

const platformVoiceAnchors: PlatformVoiceAnchor[] = [
  { id: 'compose', selector: '.write-line', words: ['eingabe', 'input', 'schreib', 'textfeld', 'frage'] },
  { id: 'journal', selector: '.fixture-gear', words: ['journal', 'aufzeichnung', 'mitschrift', 'protokoll'] },
]

interface ChatMsg {
  role: 'user' | 'assistant'
  content: string
  /** Drafts this turn wrote and then took back on its own evidence duty. They
   *  STAY on the surface, struck through, with the checked version under them:
   *  a model correcting itself against what it has actually read is one of the
   *  few places where the difference this platform argues for is visible. */
  withdrawn?: string[]
  /** What this platform has to say about the turn — that nothing came, that the
   *  reply broke off, that the connection failed. It stands under the line and
   *  reads like any other sentence there, and it stays OUT of the history: a
   *  notice handed back to the model as its own previous utterance is a
   *  sentence the model then imitates. On 2026-09-09 a whole turn came back as
   *  "The answer did not arrive. Please send it again." — the line above it
   *  said exactly that, and the model read it as the house style. */
  notice?: string
  /** A message the intake refused. It stays on the board and is not sent
   *  again as history. */
  refused?: boolean
}

/** Put a platform notice on a line, under whatever already stands there. */
function note(line: ChatMsg | undefined, text: string) {
  if (!line) return
  line.notice = line.notice ? line.notice + '\n\n' + text : text
}

const messages = ref<ChatMsg[]>([])
const userInput = ref('')
const isLoading = ref(false)

// ---------- Page context: what this page is, and what stands in the line now ----------
// The same spine every other view registers on (setPageContext -> formatForLLM).
// Without it the platform voice is handed a route path and nothing else.
const pageContext = computed<PageContext>(() => ({
  activeViewType: 'resona',
  pageDescription:
    'Die Seite Together, ein dreispaltiger Arbeits- und Planungstisch für Workshops. Links steht das einklappbare Eigene Regal mit aktiv übernommenen, drehbaren Karten-Entitäten; in der Mittelsäule stehen oben in kompakter Zeigegröße (und per Klick als Volltext-Leseblatt in der Hand) das eigene Material sowie primäre Arbeitsentwürfe (Pläne, Workflows, erzeugte Medien) und darunter das mittige rahmenlose 68ch-Ein-Zug-Leseblatt über der dauerhaft am Fuß verankerten offenen Schreibzeile; rechts legt das einklappbare Agent-Regal herangezogene Literatur und Szenarien sofort sowie nicht übernommene Entwürfe ab dem Folgezug nach Typ geordnet ab.',
  pageContent: {
    inputText: userInput.value,
    // The model that answered last, as the server reported it.
    activeModels: activeModel.value ? [activeModel.value] : [],
    activeRoleId: placeRoleId('together'),
  },
}))

watch(
  pageContext,
  (ctx) => {
    pageContextStore.setPageContext(ctx)
  },
  { immediate: true, deep: true }
)

onUnmounted(() => {
  pageContextStore.clearContext(pageContext.value.activeViewType)
})

// ---------- Werkstatt-Journal (R1/J1): restore on mount, opt-out recording ----------

const JOURNAL_HISTORY_CAP = 40 // addendum D2: request history capped; UI still shows all
const journalId = ref<string | null>(null)
const pendingAction = ref<'new_conversation' | 'delete_conversation' | 'clear_surface' | null>(null)
const confirmText = computed(() =>
  pendingAction.value === 'delete_conversation' ? t('resona.newDialogConfirm')
    : pendingAction.value === 'clear_surface' ? t('resona.surfaceClearConfirm')
      : t('resona.newConfirm'))
const confirmYes = computed(() =>
  pendingAction.value === 'delete_conversation' ? t('resona.newDialogConfirmYes')
    : pendingAction.value === 'clear_surface' ? t('resona.surfaceClearConfirmYes')
      : t('resona.newConfirmYes'))
function runPendingAction() {
  if (pendingAction.value === 'delete_conversation') void deleteConversation()
  else if (pendingAction.value === 'clear_surface') clearSurface()
  else startNewConversation()
}
const journalPaused = ref(localStorage.getItem('resona_journal_paused') === '1')

function toggleJournalPause() {
  journalPaused.value = !journalPaused.value
  localStorage.setItem('resona_journal_paused', journalPaused.value ? '1' : '0')
  // While the journal is paused the stage stays on this device; resumed, it
  // goes to the server as it stands now.
  if (!journalPaused.value) stage.changed()
}

let restoringDepth = 0

function beginRestoringBoard() {
  restoringDepth += 1
}
function endRestoringBoardNextTick() {
  void nextTick(() => {
    restoringDepth = Math.max(0, restoringDepth - 1)
  })
}

// ---------- Course Together profile & discrete mode switch (UCD-688) ----------
const courseTogetherProfile = computed<TogetherProfile>(() =>
  (labAuth.course?.together_profile ?? 'workshop') as TogetherProfile,
)
const isFixedInquiryCourse = computed(() =>
  labAuth.activeCourseId != null && courseTogetherProfile.value === 'inquiry',
)
const canSwitchTogetherMode = computed(() =>
  labAuth.activeCourseId != null && courseTogetherProfile.value === 'inquiry_switchable',
)
const courseTogetherMode = ref<'workshop' | 'inquiry'>('inquiry')

function togetherModeStorageKey(courseId: number | null): string | null {
  return courseId != null ? `resona_together_mode:${courseId}` : null
}

function loadCourseTogetherMode(courseId: number | null) {
  const key = togetherModeStorageKey(courseId)
  if (!key) {
    courseTogetherMode.value = 'inquiry'
    return
  }
  const saved = safeGetLocal(key)
  courseTogetherMode.value = saved === 'workshop' ? 'workshop' : 'inquiry'
}

function setCourseTogetherMode(mode: 'workshop' | 'inquiry') {
  courseTogetherMode.value = mode
  const key = togetherModeStorageKey(labAuth.activeCourseId)
  if (key) safeSetLocal(key, mode)
}

watch(
  [() => labAuth.activeCourseId, courseTogetherProfile],
  ([cid]) => {
    loadCourseTogetherMode(cid)
  },
  { immediate: true },
)

function clearBoardStateOnly() {
  for (const h of graphRunHandles) h.cancel()
  graphRunHandles.clear()
  planCards.value = []
  inquiryCards.value = []
  memoCards.value = []
  mediaBoxes.value = []
  graphBoxes.value = []
  compositionBoxes.value = []
  entityCards.value = []
  spawnedIntents.clear()
  clearPlacements()
  heldItemId.value = null
}

interface OpenConversation { jid: string; eventCount: number }

/**
 * The conversation the place or the account has open, on every device it
 * signs in on (resona_journal.current, 2026-12-08), and how many events it
 * holds. Until then this browser kept it under `resona_active_journal`, and
 * only this browser went on with it; that pointer is handed over once, and
 * the server resumes the conversation it names where the place has none open
 * yet.
 */
async function askOpenConversation(): Promise<OpenConversation | null> {
  const hint = safeGetLocal('resona_active_journal')
  const ensureRes = await fetch(`${apiBase()}/api/resona/journal/ensure`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ device_id: activeDeviceId(), ...(hint ? { hint } : {}) }),
  })
  if (!ensureRes.ok) return null
  const ensureData = await ensureRes.json()
  const jid: string | null = ensureData?.journal_id || null
  if (!jid) return null
  safeRemoveLocal('resona_active_journal')
  return { jid, eventCount: ensureData?.event_count || 0 }
}

/** Open the session's conversation with its dialogue and stage; `asked`,
 *  where the server has named it already. */
async function restoreJournal(asked?: OpenConversation) {
  try {
    const open = asked ?? (await askOpenConversation())
    if (!open) return
    const { jid, eventCount } = open
    await openConversation(jid)
    if (journalId.value !== jid) return

    // Restore the MOST RECENT window, not the oldest: offset from event_count.
    const restoreOffset = Math.max(0, eventCount - 500)
    const readRes = await fetch(`${apiBase()}/api/resona/journal/${jid}?offset=${restoreOffset}&limit=500`)
    if (!readRes.ok || journalId.value !== jid) return
    const readData = await readRes.json()
    const events: Array<{ type: string; payload: { role?: string; content?: string } }> = readData?.events || []
    const restored: ChatMsg[] = events
      .filter(e => e.type === 'dialog' && (e.payload?.role === 'user' || e.payload?.role === 'assistant'))
      .map(e => ({ role: e.payload.role as 'user' | 'assistant', content: e.payload.content || '' }))
    if (restored.length) {
      messages.value = restored
      const assistantTurnCount = restored.filter(m => m.role === 'assistant').length
      if (turnCounter.value < assistantTurnCount) {
        beginRestoringBoard()
        turnCounter.value = assistantTurnCount
        endRestoringBoardNextTick()
      }
      await nextTick()
    }
  } catch (e) {
    console.error('[RESONA] Journal restore failed:', e)
  }
}


function resetConversationView() {
  stopSpeech()
  speakFromIdx.value = 0
  messages.value = []
  beginRestoringBoard()
  clearBoardStateOnly()
  draftRestoredNotice.value = ''
  userInput.value = ''
  removeAttachment()
  sentPictures.value = []
  platformVoice.value?.clear()
  if (boardSaveTimer) { clearTimeout(boardSaveTimer); boardSaveTimer = null }
  // The copy on this device belonged to the conversation that stood here.
  forgetBoard()
  endRestoringBoardNextTick()
}

type StoredMediaBox = Omit<MediaBox, 'stream'>
type StoredGraphBox = Omit<GraphRunBox, 'progress'>

function isPersistableMediaUrl(url: string | null | undefined): boolean {
  if (!url) return false
  return !url.startsWith('data:') && !url.startsWith('blob:')
}

function boardSnapshot(): BoardPayload {
  return {
    placements: JSON.parse(JSON.stringify(placements)),
    keptOrder: [...keptOrder.value],
    turnCounter: turnCounter.value,
    userShelfFolded: userShelfFolded.value,
    agentShelfFolded: agentShelfFolded.value,
    media: mediaBoxes.value
      .filter(b => isPersistableMediaUrl(b.outputUrl) || (b.error && !b.brought))
      .map(({ stream: _stream, outputUrl, ...rest }) => ({
        ...rest,
        outputUrl: isPersistableMediaUrl(outputUrl) ? outputUrl : null,
      })),
    compositions: compositionBoxes.value,
    graphs: graphBoxes.value
      .filter(g => g.status !== 'running')
      .map(({ progress: _progress, ...rest }) => rest),
    entities: entityCards.value,
    memos: memoCards.value,
    plans: planCards.value,
    inquiries: inquiryCards.value,
    intents: [...spawnedIntents],
  }
}

function nextSeq(ids: string[], prefix: string): number {
  let top = -1
  for (const id of ids) {
    if (!id.startsWith(prefix)) continue
    const n = Number(id.slice(prefix.length))
    if (Number.isInteger(n) && n > top) top = n
  }
  return top + 1
}

/** Lay a kept stage on the page in place of the one standing there. */
function applyBoard(b: BoardPayload): boolean {
  beginRestoringBoard()
  try {
    for (const k of Object.keys(placements)) delete placements[k]
    for (const [id, pl] of Object.entries((b.placements ?? {}) as Record<string, ItemPlacement>)) {
      if (pl && (pl.zone === 'user' || pl.zone === 'center' || pl.zone === 'agent')) {
        placements[id] = { ...pl }
      }
    }
    if (Array.isArray(b.keptOrder)) {
      keptOrder.value = (b.keptOrder as unknown[]).filter((x): x is string => typeof x === 'string')
    }
    if (typeof b.turnCounter === 'number' && b.turnCounter >= 0) turnCounter.value = b.turnCounter
    if (typeof b.userShelfFolded === 'boolean') userShelfFolded.value = b.userShelfFolded
    if (typeof b.agentShelfFolded === 'boolean') agentShelfFolded.value = b.agentShelfFolded
    mediaBoxes.value = ((b.media ?? []) as StoredMediaBox[]).map(m => ({ ...m, stream: null }))
    compositionBoxes.value = (b.compositions ?? []) as CompositionBox[]
    graphBoxes.value = ((b.graphs ?? []) as StoredGraphBox[]).map(g => shallowReactive({ ...g, progress: [] }))
    entityCards.value = (b.entities ?? []) as EntityCard[]
    memoCards.value = (b.memos ?? []) as MemoCard[]
    planCards.value = ((b.plans ?? []) as PlanCard[]).map(pc => ({ ...pc, createdAt: pc.createdAt || Date.now() }))
    inquiryCards.value = ((b.inquiries ?? []) as InquiryCard[]).map(ic => ({ ...ic, createdAt: ic.createdAt || Date.now() }))
    spawnedIntents.clear()
    for (const id of (b.intents ?? []) as string[]) spawnedIntents.add(id)
    memoSeq = nextSeq(memoCards.value.map(m => m.id), 'memo-')
    planSeq = nextSeq(planCards.value.map(c => c.id), 'plan-')
    inquirySeq = nextSeq(inquiryCards.value.map(c => c.id), 'inquiry-')
    return true
  } catch (e) {
    console.error('[RESONA] Board restore failed:', e)
    return false
  } finally {
    endRestoringBoardNextTick()
  }
}

// The stage and the shelves of the open conversation, kept on the server
// with it (composables/useKeptBoard.ts, since 2026-12-08) and found there on
// every device the place or the account signs in on. Every change is copied
// on this device at once (resona_board_memory.ts) and goes to the server
// shortly after; while the journal is paused it stays on this device.
const stage = useKeptBoard<BoardPayload>({
  label: 'TOGETHER-BOARD',
  path: () => (journalId.value ? `/api/resona/journal/${encodeURIComponent(journalId.value)}/board` : null),
  snapshot: boardSnapshot,
  apply: (b) => applyBoard(b),
  reset: (b) => {
    if (b) {
      applyBoard(b)
      return
    }
    beginRestoringBoard()
    clearBoardStateOnly()
    endRestoringBoardNextTick()
  },
  paused: () => journalPaused.value,
  beforeFlush: () => flushPendingBoardSave(),
  // The server keeps what this device copied: the copy goes, or, where the
  // stage changed since, stays on the revision kept now.
  onKept: (revision, body) => {
    const jid = journalId.value
    if (jid) settleStageCopy(jid, revision, body)
  },
})

let boardSaveTimer: ReturnType<typeof setTimeout> | null = null
function saveBoardNow() {
  if (boardSaveTimer) { clearTimeout(boardSaveTimer); boardSaveTimer = null }
  const jid = journalId.value
  if (!jid || !stage.isLive()) return
  writeStageCopy(jid, stage.revision(), boardSnapshot())
  stage.changed()
}
function flushPendingBoardSave() {
  if (boardSaveTimer !== null) saveBoardNow()
}
function scheduleBoardSave() {
  if (restoringDepth > 0) return
  if (boardSaveTimer) clearTimeout(boardSaveTimer)
  boardSaveTimer = setTimeout(saveBoardNow, 150)
}

function stageHolds(): boolean {
  return (
    mediaBoxes.value.length + compositionBoxes.value.length + graphBoxes.value.length +
    entityCards.value.length + memoCards.value.length + planCards.value.length +
    inquiryCards.value.length
  ) > 0
}

/**
 * Lay the stage of the open conversation: the copy of this device where it
 * holds changes the server has not received yet (or a stage this browser
 * kept before 2026-12-08), else the stage the server keeps. A stage held back
 * at the session's level leaves the page as it stands and takes no copy.
 * Where the server keeps none, what stands on the page goes there.
 */
function settleStage(kept: BoardPayload | null) {
  const jid = journalId.value
  if (!jid) {
    stage.ready()
    return
  }
  if (stage.heldBack()) {
    forgetBoard()
    stage.ready()
    return
  }
  const copy = readStageCopy(jid, stage.revision())
  if (copy) {
    applyBoard(copy)
  } else if (kept) {
    applyBoard(kept)
    stage.ready()
    return
  } else if (!stageHolds()) {
    stage.ready()
    return
  }
  stage.ready({ dirty: true })
  saveBoardNow()
}

async function followStage() {
  const kept = await stage.follow()
  // undefined: another conversation was opened meanwhile, and lays its own.
  if (kept !== undefined) settleStage(kept)
}

/** Open the conversation `jid` on the page, with its stage. */
async function openConversation(jid: string) {
  stage.detach()
  journalId.value = jid
  await followStage()
}

function clearSurface() {
  const keepTurn = turnCounter.value
  beginRestoringBoard()
  clearBoardStateOnly()
  turnCounter.value = keepTurn
  platformVoice.value?.clear()
  pendingAction.value = null
  saveBoardNow()
  endRestoringBoardNextTick()
}

// A turn sent without a journal writes memory that no later "new dialog" can
// ever drop (the record lands unattributed), so the send path insists on one
// rather than trusting that mount-time restore succeeded.
async function ensureJournal(): Promise<void> {
  try {
    const res = await fetch(`${apiBase()}/api/resona/journal/ensure`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ device_id: activeDeviceId() }),
    })
    if (!res.ok) return
    const d = await res.json()
    if (!d?.journal_id || d.journal_id === journalId.value) return
    await openConversation(d.journal_id)
  } catch (e) {
    console.error('[RESONA] ensure journal failed:', e)
  }
}

async function startNewConversation() {
  pendingAction.value = null
  try {
    // What changed on the stage of the conversation before is kept with it.
    await stage.sendNow()
    const res = await fetch(`${apiBase()}/api/resona/journal/new`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ device_id: activeDeviceId() }),
    })
    if (!res.ok) return
    const d = await res.json()
    if (!d?.journal_id) return
    stage.detach()
    journalId.value = d.journal_id
    resetConversationView()
    await followStage()
  } catch (e) {
    console.error('[RESONA] new conversation failed:', e)
  }
}

// "New dialog": the old journal AND the working notes Resona made in it go.
// The server does both halves (resona_routes.journal_delete) — a client that
// only dropped the journal would leave the memory digest to reappear in the
// next turn's prompt, which is what this path exists to stop.
async function deleteConversation() {
  pendingAction.value = null
  const jid = journalId.value
  if (jid) {
    let ok = false
    try {
      const res = await fetch(`${apiBase()}/api/resona/journal/${jid}`, { method: 'DELETE' })
      ok = res.ok
    } catch (e) {
      console.error('[RESONA] new dialog (delete) failed:', e)
    }
    // Nothing was dropped, so nothing is cleared: the group keeps the dialog
    // in front of them instead of an empty board over data still on the server.
    if (!ok) return
  }
  // The board is cleared and the pointer dropped BEFORE the new journal is
  // asked for. If that request fails, the group is left with an empty board and
  // no journal — not with the dropped dialog still on screen, silently writing
  // into an id the server no longer knows.
  stage.detach()
  journalId.value = null
  resetConversationView()
  await startNewConversation()
}

// ---------- Plan blocks (C0) ----------

// Parse [[PLAN: title]] ... [[/PLAN]] out of assistant messages and render
// them as structured cards. Raw text stays untouched in messages/history/
// journal — parsing happens only at render time.
interface PlanSegment {
  type: 'plan'
  title: string
  purpose: string | null
  steps: string[]
  extra: string[]
}
interface TextSegment {
  type: 'text'
  text: string
}
type MsgSegment = PlanSegment | TextSegment

const PLAN_BLOCK_RE = /\[\[PLAN:\s*([^\]\n]*)\]\]([\s\S]*?)\[\[\/PLAN\]\]/g
const INQUIRY_BLOCK_RE = /\[\[INQUIRY:\s*([^\]\n]*)\]\]([\s\S]*?)\[\[\/INQUIRY\]\]/g
// [[ACTION: new_conversation|delete_conversation]] — Resona SURFACES a reset/delete
// for the group to confirm; she never executes it (the human presses the chip).
const ACTION_BLOCK_RE = /\[\[ACTION:\s*(new_conversation|delete_conversation)\s*\]\]/i

function parsePlanBody(title: string, body: string): PlanSegment {
  const steps: string[] = []
  const extra: string[] = []
  let purpose: string | null = null
  for (const rawLine of body.split('\n')) {
    const line = rawLine.trim()
    if (!line) continue
    const stepMatch = line.match(/^\d+[.)]\s+(.*)$/)
    if (stepMatch) {
      steps.push(stepMatch[1] ?? '')
      continue
    }
    const purposeMatch = line.match(/^(zweck|purpose|objectif|propósito|proposito|amaç|amac|목적|мета|الغرض|цел|מטרה|目的)\s*[:：]\s*(.*)$/i)
    if (purposeMatch && purpose === null) {
      purpose = purposeMatch[2] ?? ''
      continue
    }
    extra.push(line)
  }
  return { type: 'plan', title: title.trim(), purpose, steps, extra }
}

// plan blocks are pulled into persistent objects (extractPlans); the voice gets plain prose

const copiedPlanKey = ref<string | null>(null)
let copiedResetTimer: ReturnType<typeof setTimeout> | null = null

interface InquirySegment {
  type: 'inquiry'
  title: string
  observation: string | null
  question: string | null
  design: string | null
  format: string | null
  extra: string[]
}

const INQUIRY_OBS_RE = /^(ausgangsbeobachtung|beobachtung|starting observation|initial observation|observation initiale|observation|observación inicial|observacion inicial|başlangıç gözlemi|baslangic gozlemi|출발 관찰|початкове спостереження|начално наблюдение|الملاحظة الأولية|תצפית פתיחה|初始觀察)\s*[:：]\s*(.*)$/i
const INQUIRY_Q_RE = /^(zentrale forschungsfrage|forschungsfrage|central inquiry question|central research question|research question|inquiry question|question de recherche centrale|question de recherche|pregunta central de investigación|pregunta de investigación|temel araştırma sorusu|araştırma sorusu|핵심 연구 질문|центральне дослідницьке питання|централен изследователски въпрос|سؤال البحث المركزي|שאלת המחקר המרכזית|核心研究問題)\s*[:：]\s*(.*)$/i
const INQUIRY_DESIGN_RE = /^(untersuchungsanlage|untersuchungsmethode|forschungsdesign|investigative design|research design|methodology|method|dispositif d'enquête|plan d'enquête|diseño de investigación|diseno de investigacion|araştırma tasarımı|arastirma tasarimi|조사 설계|дизайн дослідження|изследователски дизайн|تصميم البحث|מערך המחקר|研究設計)\s*[:：]\s*(.*)$/i
const INQUIRY_FORMAT_RE = /^(zielformat|target format|output format|format cible|format|formato objetivo|hedef format|목표 형식|цільовий формат|целеви формат|الصيغة المستهدفة|פורמט יעד|目標格式)\s*[:：]\s*(.*)$/i

function parseInquiryBody(title: string, body: string): InquirySegment {
  let observation: string | null = null
  let question: string | null = null
  let design: string | null = null
  let format: string | null = null
  const extra: string[] = []
  let activeField: 'observation' | 'question' | 'design' | 'format' | null = null

  const appendField = (field: 'observation' | 'question' | 'design' | 'format', val: string) => {
    const clean = val.trim()
    if (!clean) return
    if (field === 'observation') observation = observation ? `${observation} ${clean}` : clean
    else if (field === 'question') question = question ? `${question} ${clean}` : clean
    else if (field === 'design') design = design ? `${design} ${clean}` : clean
    else format = format ? `${format} ${clean}` : clean
  }

  for (const rawLine of body.split('\n')) {
    const line = rawLine.trim()
    if (!line) continue
    let m: RegExpMatchArray | null
    if ((m = line.match(INQUIRY_OBS_RE))) {
      activeField = 'observation'
      appendField('observation', m[2] ?? '')
      continue
    }
    if ((m = line.match(INQUIRY_Q_RE))) {
      activeField = 'question'
      appendField('question', m[2] ?? '')
      continue
    }
    if ((m = line.match(INQUIRY_DESIGN_RE))) {
      activeField = 'design'
      appendField('design', m[2] ?? '')
      continue
    }
    if ((m = line.match(INQUIRY_FORMAT_RE))) {
      activeField = 'format'
      appendField('format', m[2] ?? '')
      continue
    }
    if (activeField) {
      appendField(activeField, line)
    } else {
      extra.push(line)
    }
  }
  return {
    type: 'inquiry',
    title: title.trim(),
    observation,
    question,
    design,
    format,
    extra,
  }
}

function copyInquiry(seg: InquirySegment, key: string) {
  const lines: string[] = []
  if (seg.title) lines.push(seg.title)
  if (seg.observation) lines.push(`${t('resona.inquiryObservationLabel')}: ${seg.observation}`)
  if (seg.question) lines.push(`${t('resona.inquiryQuestionLabel')}: ${seg.question}`)
  if (seg.design) lines.push(`${t('resona.inquiryDesignLabel')}: ${seg.design}`)
  if (seg.format) lines.push(`${t('resona.inquiryFormatLabel')}: ${seg.format}`)
  lines.push(...seg.extra)
  navigator.clipboard
    ?.writeText(lines.join('\n'))
    .then(() => {
      copiedPlanKey.value = key
      if (copiedResetTimer) clearTimeout(copiedResetTimer)
      copiedResetTimer = setTimeout(() => {
        copiedPlanKey.value = null
      }, 1500)
    })
    .catch(() => {
      /* clipboard unavailable (insecure context) — stay silent */
    })
}

function copyPlan(seg: PlanSegment, key: string) {
  const lines: string[] = []
  if (seg.title) lines.push(seg.title)
  if (seg.purpose) lines.push(`${t('resona.planPurposeLabel')}: ${seg.purpose}`)
  seg.steps.forEach((s, i) => lines.push(`${i + 1}. ${s}`))
  lines.push(...seg.extra)
  navigator.clipboard
    ?.writeText(lines.join('\n'))
    .then(() => {
      copiedPlanKey.value = key
      if (copiedResetTimer) clearTimeout(copiedResetTimer)
      copiedResetTimer = setTimeout(() => {
        copiedPlanKey.value = null
      }, 1500)
    })
    .catch(() => {
      /* clipboard unavailable (insecure context) — stay silent */
    })
}


interface StepLeadParts {
  head: string
  sep: string
  tail: string
}

function splitStepLead(step: string): StepLeadParts | null {
  const dashMatch = step.match(/^(.{2,115}?)\s+(—|–|-)\s+([\s\S]+)$/)
  if (dashMatch) {
    return {
      head: (dashMatch[1] ?? '').trim(),
      sep: ` ${dashMatch[2]} `,
      tail: (dashMatch[3] ?? '').trim(),
    }
  }
  const colonIdx = step.indexOf(':')
  if (colonIdx > 1 && colonIdx <= 84) {
    const tail = step.slice(colonIdx + 1).trim()
    if (tail) {
      return {
        head: step.slice(0, colonIdx).trim(),
        sep: ': ',
        tail,
      }
    }
  }
  return null
}

function stepShowLabel(step: string): string {
  const lead = splitStepLead(step)
  if (lead) {
    return step.length <= 72 ? step : lead.head
  }
  return step.length <= 92 ? step : step.slice(0, 89).trimEnd() + '…'
}

// ---------- Three-column shelf, compact show-size stage ("Zeigen, nicht Auslegen") & Teleport drag ----------
type ShelfZone = 'user' | 'center' | 'agent'
interface ItemPlacement {
  zone: ShelfZone
  origin: 'user' | 'agent'
  turn: number
  recalled?: boolean
  recalledForNextTurn?: boolean
}

const placements = reactive<Record<string, ItemPlacement>>({})
const keptOrder = ref<string[]>([])
const turnCounter = ref(0)
const userShelfFolded = ref(false)
const agentShelfFolded = ref(false)
const userShelfEl = ref<HTMLElement | null>(null)
const centerColumnEl = ref<HTMLElement | null>(null)
const stageShellEl = ref<HTMLElement | null>(null)
const stageDeckEl = ref<HTMLElement | null>(null)
const agentShelfEl = ref<HTMLElement | null>(null)
const heldItemId = ref<string | null>(null)

const justKeptId = ref<string | null>(null)
let justKeptTimer: ReturnType<typeof setTimeout> | null = null
const externalDragOverCenter = ref(false)

interface ActiveTeleportDrag {
  id: string
  from: ShelfZone
  leadLabel: string
  leadClass: string
  cite: string
  title: string
  x: number
  y: number
  hoverZone: ShelfZone | null
}
const activeDrag = ref<ActiveTeleportDrag | null>(null)
let stopActiveDragListeners: (() => void) | null = null

function cleanupActiveDrag() {
  stopActiveDragListeners?.()
  stopActiveDragListeners = null
  activeDrag.value = null
}

const showUserKeepSlot = computed(() =>
  !userShelfFolded.value &&
  !!activeDrag.value &&
  (activeDrag.value.from === 'center' || activeDrag.value.from === 'agent'),
)

const showStageDropSlot = computed(() =>
  !!activeDrag.value &&
  (activeDrag.value.from === 'user' || activeDrag.value.from === 'agent'),
)

function activeAgentTurn(): number {
  return Math.max(1, turnCounter.value)
}

function zoneOf(id: string): ShelfZone {
  return placements[id]?.zone ?? 'center'
}

function registerPlacement(id: string, zone: ShelfZone, origin: 'user' | 'agent', turn = activeAgentTurn()) {
  placements[id] = { zone, origin, turn }
  if (zone === 'user') {
    keptOrder.value = [id, ...keptOrder.value.filter(x => x !== id)]
  }
}

function dropPlacement(id: string) {
  delete placements[id]
  if (heldItemId.value === id) heldItemId.value = null
  if (keptOrder.value.includes(id)) {
    keptOrder.value = keptOrder.value.filter(x => x !== id)
  }
}

function clearPlacements() {
  for (const k of Object.keys(placements)) delete placements[k]
  keptOrder.value = []
  turnCounter.value = 0
  heldItemId.value = null
  justKeptId.value = null
}

function markJustKept(id: string) {
  justKeptId.value = id
  if (justKeptTimer) clearTimeout(justKeptTimer)
  justKeptTimer = setTimeout(() => {
    if (justKeptId.value === id) justKeptId.value = null
  }, 1400)
}

/** Move an item into Eigenes Regal (left). Never triggers agent recall context. */
function keepToUserShelf(id: string) {
  const cur = placements[id]
  placements[id] = {
    zone: 'user',
    origin: cur?.origin ?? 'agent',
    turn: cur?.turn ?? activeAgentTurn(),
    recalled: false,
    recalledForNextTurn: false,
  }
  keptOrder.value = [id, ...keptOrder.value.filter(x => x !== id)]
  markJustKept(id)
  saveBoardNow()
}

/** Direct transfer Agent-Regal -> Eigenes Regal: silent personal collection (ignored by agent). */
function moveFromAgentShelfToUserShelf(id: string) {
  keepToUserShelf(id)
}

/** Pull an item from Agent-Regal onto the center stage: registered by agent on next turn. */
function recallFromAgentShelfToCenter(id: string) {
  const cur = placements[id]
  placements[id] = {
    zone: 'center',
    origin: 'agent',
    turn: cur?.turn ?? activeAgentTurn(),
    recalled: true,
    recalledForNextTurn: true,
  }
  saveBoardNow()
}

/** Return a kept item from Eigenes Regal onto the center stage. */
function placeFromUserShelfToCenter(id: string) {
  const cur = placements[id]
  const isAgent = (cur?.origin ?? 'agent') === 'agent'
  placements[id] = {
    zone: 'center',
    origin: cur?.origin ?? 'user',
    turn: cur?.turn ?? activeAgentTurn(),
    recalled: isAgent,
    recalledForNextTurn: isAgent,
  }
  keptOrder.value = keptOrder.value.filter(x => x !== id)
  saveBoardNow()
}

function markReturnedToAgentShelf(id: string) {
  returnedShelfId.value = id
  if (returnedShelfTimer) clearTimeout(returnedShelfTimer)
  returnedShelfTimer = setTimeout(() => {
    if (returnedShelfId.value === id) returnedShelfId.value = null
    returnedShelfTimer = null
  }, 1800)
}

/**
 * Closing (`x`) a card on the center stage:
 * - Agent-originated items (including items recalled from Agent-Regal) return
 *   to their original `#turn` slot in Agent-Regal with `recalled = false` and
 *   `recalledForNextTurn = false`, rather than vanishing from the session.
 * - User-originated items (own notes or uploaded stage material) are removed.
 */
function closeCenterCard(id: string) {
  const cur = placements[id]
  if (cur?.origin === 'agent') {
    placements[id] = {
      zone: 'agent',
      origin: 'agent',
      turn: cur.turn ?? activeAgentTurn(),
      recalled: false,
      recalledForNextTurn: false,
    }
    keptOrder.value = keptOrder.value.filter(x => x !== id)
    markReturnedToAgentShelf(id)
    saveBoardNow()
    return
  }
  if (mediaBoxes.value.some(b => b.id === id && b.brought)) {
    removeBroughtBox(id)
    return
  }
  removeAnyItem(id)
}

function removeAnyItem(id: string) {
  if (mediaBoxes.value.some(b => b.id === id)) {
    mediaBoxes.value = mediaBoxes.value.filter(b => b.id !== id)
    dropPlacement(id)
    saveBoardNow()
    return
  }
  if (graphBoxes.value.some(g => g.id === id)) {
    graphBoxes.value = graphBoxes.value.filter(g => g.id !== id)
    dropPlacement(id)
    saveBoardNow()
    return
  }
  if (compositionBoxes.value.some(c => c.id === id)) {
    compositionBoxes.value = compositionBoxes.value.filter(c => c.id !== id)
    dropPlacement(id)
    saveBoardNow()
    return
  }
  if (planCards.value.some(p => p.id === id)) { dismissPlan(id); return }
  if (inquiryCards.value.some(q => q.id === id)) { dismissInquiry(id); return }
  if (entityCards.value.some(e => e.id === id)) { removeEntity(id); return }
  if (memoCards.value.some(m => m.id === id)) { dismissMemo(id); return }
}

function describeDragItem(id: string): { leadLabel: string; leadClass: string; cite: string; title: string } {
  const plan = planCards.value.find(p => p.id === id)
  if (plan) {
    return {
      leadLabel: t('resona.planLabel'),
      leadClass: 'plan',
      cite: '',
      title: plan.title || t('resona.planLabel'),
    }
  }
  const inquiry = inquiryCards.value.find(q => q.id === id)
  if (inquiry) {
    return {
      leadLabel: t('resona.inquiryLabel'),
      leadClass: 'inquiry',
      cite: '',
      title: inquiry.title || t('resona.inquiryLabel'),
    }
  }
  const ent = entityCards.value.find(e => e.id === id)
  if (ent) {
    return {
      leadLabel: entityKindLabel(ent.kind),
      leadClass: ent.kind === 'apparatus' ? 'wf' : '',
      cite: formatShortCite(entityCite(ent)),
      title: entityDisplayName(ent),
    }
  }
  const graph = graphBoxes.value.find(g => g.id === id)
  if (graph) {
    return {
      leadLabel: t('resonaEntityCard.apparatus'),
      leadClass: 'wf',
      cite: '',
      title: graph.title,
    }
  }
  const media = mediaBoxes.value.find(b => b.id === id)
  if (media) {
    return {
      leadLabel: media.brought ? t('resona.broughtLabel') : media.mediaType,
      leadClass: 'img',
      cite: '',
      title: media.motivation || media.prompt || media.mediaType,
    }
  }
  const comp = compositionBoxes.value.find(c => c.id === id)
  if (comp) {
    return {
      leadLabel: comp.operation,
      leadClass: 'img',
      cite: '',
      title: comp.motivation || comp.operation,
    }
  }
  const memo = memoCards.value.find(m => m.id === id)
  return {
    leadLabel: t('resonaEntityCard.note'),
    leadClass: 'amber',
    cite: '',
    title: memo?.title || t('resonaEntityCard.note'),
  }
}

function startTeleportDrag(e: PointerEvent, id: string, from: ShelfZone, clickFallback?: () => void) {
  if (e.button !== 0 && e.button !== undefined) return
  cleanupActiveDrag()
  const x0 = e.clientX
  const y0 = e.clientY
  const targetEl = e.currentTarget as HTMLElement | null
  const rect = targetEl?.getBoundingClientRect()
  const offsetX = rect && rect.width > 0 ? Math.min(216, Math.max(24, x0 - rect.left)) : 116
  const offsetY = 14
  let moved = false

  const resolveHoverZone = (cx: number, cy: number): ShelfZone | null => {
    if (from === 'center' || from === 'agent') {
      const ur0 = userShelfEl.value?.getBoundingClientRect()
      if (userShelfFolded.value && ur0 && cx <= ur0.right + 18 && cy >= ur0.top && cy <= ur0.bottom) {
        userShelfFolded.value = false
      }
      const ur = userShelfEl.value?.getBoundingClientRect()
      if (ur && cx >= ur.left - 6 && cx <= ur.right + 14 && cy >= ur.top && cy <= ur.bottom) {
        return 'user'
      }
    }
    if (from === 'user' || from === 'agent') {
      const sr = stageShellEl.value?.getBoundingClientRect()
      if (sr && cx >= sr.left && cx <= sr.right && cy >= sr.top && cy <= sr.bottom + 28) {
        return 'center'
      }
      const cr = centerColumnEl.value?.getBoundingClientRect()
      if (!sr && cr && cx >= cr.left && cx <= cr.right && cy >= cr.top && cy <= cr.top + Math.max(180, cr.height * 0.45)) {
        return 'center'
      }
    }
    if (from === 'center' && placements[id]?.origin === 'agent') {
      const ar = agentShelfEl.value?.getBoundingClientRect()
      if (ar && !agentShelfFolded.value && cx >= ar.left - 8 && cx <= ar.right && cy >= ar.top && cy <= ar.bottom) {
        return 'agent'
      }
    }
    return null
  }

  const onMove = (ev: PointerEvent) => {
    if (!moved && Math.hypot(ev.clientX - x0, ev.clientY - y0) > 8) {
      moved = true
      const desc = describeDragItem(id)
      activeDrag.value = {
        id,
        from,
        ...desc,
        x: Math.round(ev.clientX - offsetX),
        y: Math.round(ev.clientY - offsetY),
        hoverZone: resolveHoverZone(ev.clientX, ev.clientY),
      }
      return
    }
    if (moved && activeDrag.value) {
      activeDrag.value.x = Math.round(ev.clientX - offsetX)
      activeDrag.value.y = Math.round(ev.clientY - offsetY)
      activeDrag.value.hoverZone = resolveHoverZone(ev.clientX, ev.clientY)
    }
  }

  const cleanup = () => {
    window.removeEventListener('pointermove', onMove)
    window.removeEventListener('pointerup', onUp)
    window.removeEventListener('pointercancel', onCancel)
    stopActiveDragListeners = null
  }

  const onCancel = () => {
    cleanup()
    activeDrag.value = null
  }

  const onUp = (ev: PointerEvent) => {
    cleanup()
    if (!moved) {
      activeDrag.value = null
      clickFallback?.()
      return
    }
    const zone = resolveHoverZone(ev.clientX, ev.clientY) ?? activeDrag.value?.hoverZone ?? null
    activeDrag.value = null
    if (zone === 'user') {
      heldItemId.value = null
      if (from === 'agent') moveFromAgentShelfToUserShelf(id)
      else if (from === 'center') keepToUserShelf(id)
    } else if (zone === 'center') {
      heldItemId.value = null
      if (from === 'agent') recallFromAgentShelfToCenter(id)
      else if (from === 'user') placeFromUserShelfToCenter(id)
    } else if (zone === 'agent' && from === 'center') {
      heldItemId.value = null
      closeCenterCard(id)
    }
  }

  stopActiveDragListeners = cleanup
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
  window.addEventListener('pointercancel', onCancel)
}

function activateAgentRowFocus(id: string) {
  const media = mediaBoxes.value.find(b => b.id === id)
  if (media) {
    showBox(media)
    return
  }
  heldItemId.value = heldItemId.value === id ? null : id
}

function onAgentItemPointerDown(e: PointerEvent, id: string) {
  const target = e.target as HTMLElement | null
  if (target?.closest('button, a')) return
  startTeleportDrag(e, id, 'agent', () => activateAgentRowFocus(id))
}

function onCardFocusClick(id: string, e: MouseEvent, toggle = false) {
  const target = e.target as HTMLElement | null
  if (target?.closest('button, a, input, textarea, select, [contenteditable], .asm-bar, .asm-resize')) return
  const cardEl = (e.currentTarget as HTMLElement | null)
  if (cardEl?.classList.contains('flipped')) return
  if (typeof window !== 'undefined' && (window.getSelection()?.toString() || '').trim().length > 0) return
  e.stopPropagation()
  heldItemId.value = toggle && heldItemId.value === id ? null : id
}

function onCenterColumnClick(e: MouseEvent) {
  if (!heldItemId.value) return
  const target = e.target as HTMLElement | null
  if (target?.closest('.held-card, .turn-writing, .shelf-card, .hist-row, button, a, input, textarea, select, [contenteditable]')) return
  heldItemId.value = null
}

function keepHeldToUserShelf(id: string) {
  heldItemId.value = null
  keepToUserShelf(id)
}

function placeHeldOnCenterStage(id: string) {
  const fromZone = zoneOf(id)
  heldItemId.value = null
  if (fromZone === 'agent') recallFromAgentShelfToCenter(id)
  else if (fromZone === 'user') placeFromUserShelfToCenter(id)
}

function closeHeldFocus() {
  heldItemId.value = null
}

function onHeldEscapeKey(e: KeyboardEvent) {
  if (e.key !== 'Escape' || !heldItemId.value || fullscreenImage.value) return
  e.preventDefault()
  e.stopPropagation()
  heldItemId.value = null
}

// ---------- Plan objects (C0): shown on center stage, kept in Eigenes Regal or filed into Agent-Regal ----------
interface PlanCard extends PlanSegment { id: string; createdAt: number }
const planCards = ref<PlanCard[]>([])
let planSeq = 0
function extractPlans(content: string): string[] {
  const created: string[] = []
  if (!content.includes('[[PLAN:')) return created
  PLAN_BLOCK_RE.lastIndex = 0
  let m: RegExpExecArray | null
  while ((m = PLAN_BLOCK_RE.exec(content)) !== null) {
    const seg = parsePlanBody(m[1] ?? '', m[2] ?? '')
    const planId = 'plan-' + (planSeq++)
    registerPlacement(planId, 'center', 'agent', activeAgentTurn())
    const next = [...planCards.value, { ...seg, id: planId, createdAt: Date.now() }]
    for (const dropped of next.slice(0, Math.max(0, next.length - 16))) {
      dropPlacement(dropped.id)
    }
    planCards.value = next.slice(-16)
    created.push(planId)
  }
  if (created.length) saveBoardNow()
  return created
}
function liftPlan(p: PlanCard) {
  const lines: string[] = []
  if (p.title) lines.push(p.title)
  if (p.purpose) lines.push(p.purpose)
  p.steps.forEach((step, i) => lines.push(`${i + 1}. ${step}`))
  p.extra.forEach(x => lines.push(x))
  liftToMemo(lines.join('\n'))
}
function dismissPlan(id: string) {
  planCards.value = planCards.value.filter(p => p.id !== id)
  dropPlacement(id)
  saveBoardNow()
}

// ---------- Inquiry objects (UCD-688): Forschungsentwurf cards on stage & shelves ----------
interface InquiryCard extends InquirySegment { id: string; createdAt: number }
const inquiryCards = ref<InquiryCard[]>([])
let inquirySeq = 0
function extractInquiries(content: string): string[] {
  const created: string[] = []
  if (!content.includes('[[INQUIRY:')) return created
  INQUIRY_BLOCK_RE.lastIndex = 0
  let m: RegExpExecArray | null
  while ((m = INQUIRY_BLOCK_RE.exec(content)) !== null) {
    const seg = parseInquiryBody(m[1] ?? '', m[2] ?? '')
    const inquiryId = 'inquiry-' + (inquirySeq++)
    registerPlacement(inquiryId, 'center', 'agent', activeAgentTurn())
    const next = [...inquiryCards.value, { ...seg, id: inquiryId, createdAt: Date.now() }]
    for (const dropped of next.slice(0, Math.max(0, next.length - 16))) {
      dropPlacement(dropped.id)
    }
    inquiryCards.value = next.slice(-16)
    created.push(inquiryId)
  }
  if (created.length) saveBoardNow()
  return created
}
function liftInquiry(q: InquiryCard) {
  const lines: string[] = []
  if (q.title) lines.push(q.title)
  if (q.observation) lines.push(`${t('resona.inquiryObservationLabel')}: ${q.observation}`)
  if (q.question) lines.push(`${t('resona.inquiryQuestionLabel')}: ${q.question}`)
  if (q.design) lines.push(`${t('resona.inquiryDesignLabel')}: ${q.design}`)
  if (q.format) lines.push(`${t('resona.inquiryFormatLabel')}: ${q.format}`)
  q.extra.forEach(x => lines.push(x))
  liftToMemo(lines.join('\n'))
}
function dismissInquiry(id: string) {
  inquiryCards.value = inquiryCards.value.filter(q => q.id !== id)
  dropPlacement(id)
  saveBoardNow()
}

// ---------- Fullscreen ----------

const fullscreenImage = ref<string | null>(null)
/**
 * The media box standing large, so its back stands beside the picture (one
 * click, one view, on every surface). A
 * graph card opens the picture alone and leaves this empty. Shallow, as the
 * list of boxes is: a box carries its generation stream.
 */
const fullscreenBox = shallowRef<MediaBox | null>(null)

function showBox(box: MediaBox) {
  if (!box.outputUrl) return
  fullscreenBox.value = box
  fullscreenImage.value = box.outputUrl
}

function closeFullscreen() {
  fullscreenBox.value = null
  fullscreenImage.value = null
}

/** Whether the run of a box is kept by whoever asks. The store says so
 *  (`isFavorited`), and it follows a sign-in or a sign-out. */
function starOf(box: MediaBox): boolean {
  return !!box.runId && favoritesStore.isFavorited(box.runId)
}

/** The record of a box: on its card's back and beside its picture, one object. */
function backOf(box: MediaBox): MediaBack {
  return {
    mediaType: box.mediaType,
    runId: box.runId,
    mediaUrl: box.outputUrl || undefined,
    isFavorited: starOf(box),
    motivation: box.motivation,
    // Two texts where the run wrote an adaption to its pictures: what was
    // offered, and what the model was given. The same pair as in the Flow.
    original: box.adapted ? box.prompt : undefined,
    originalLabel: t('x2xFlow.backOriginalLabel'),
    adapted: box.adapted || undefined,
    adaptedLabel: t('x2xFlow.backAdaptedLabel'),
    prompt: box.adapted ? undefined : box.prompt,
    configId: box.configId,
    createdAt: box.createdAt,
    modelMeta: box.stream?.modelMeta.value ?? null,
  }
}

// ---------- Media boxes (Resona's generate_media provocations) ----------

interface MediaBox {
  id: string
  /** null while nothing is on the wire: brought material has never had one, and
   *  a box restored after a reload cannot get its own back. */
  stream: ReturnType<typeof useGenerationStream> | null
  /** Brought in by a human (dropped favourite / OS file) rather than generated
   *  here. Until 2026-09-10 this was read off `stream === null`, which held
   *  only as long as the board died with the page: a restored generated box
   *  has no stream either, and would have been reported to Resona as material
   *  somebody carried in. */
  brought: boolean
  outputUrl: string | null
  mediaType: string
  runId: string | null
  error: boolean
  isFavorited: boolean
  // J2 provenance — carried from the generate_media intent to the card back.
  // null also marks brought material — the journal reporters skip it
  // (journal governance; since the 2026-07-17 grant Resona perceives drops
  // via context.brought_items instead — never via the journal).
  intentId: string | null
  motivation: string | null
  prompt: string
  /** The adaption the run wrote to the pictures it was made from. */
  adapted?: string | null
  configId: string
  createdAt: number
}

const mediaBoxes = shallowRef<MediaBox[]>([])

// ---------- Composition boxes (Resona's post-production — Bild+Ton) ----------
// A compose_media call returns a FINISHED artifact (server-side ffmpeg mux via
// post_production_service), so unlike mediaBoxes/graphBoxes there is nothing to
// execute client-side: we hold the url + provenance and render it as a still you
// can play. No stream, no abort — the work is already done when the box appears.
interface ComposedSource {
  role: string
  run_id: string
  type: string
}
interface GeneratedComposition {
  intent_id?: string | null
  operation: string
  url: string
  run_id?: string | null
  media_type?: string
  motivation?: string | null
  composed_from: ComposedSource[]
}
interface CompositionBox {
  id: string
  url: string
  runId: string | null
  operation: string
  motivation: string | null
  composedFrom: ComposedSource[]
  createdAt: number
}
const compositionBoxes = shallowRef<CompositionBox[]>([])

// A turn announces what it built TWICE by design: once the moment the tool
// returns, so that a closing sentence cut mid-word cannot take the built thing
// with it, and once again in the closing payload — for the blocking mouth of
// the chat endpoint, and for a surface that was opened after the event went
// past. The second sighting is dropped here, by the intent id the server
// minted, so the board carries one card per built thing.
const spawnedIntents = new Set<string>()
function firstSighting(intentId: string | null | undefined): boolean {
  if (!intentId) return true
  if (spawnedIntents.has(intentId)) return false
  spawnedIntents.add(intentId)
  return true
}

function addComposition(c: GeneratedComposition) {
  if (!firstSighting(c.intent_id)) return
  const compId = `comp-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
  registerPlacement(compId, 'center', 'agent', activeAgentTurn())
  compositionBoxes.value = [...compositionBoxes.value, {
    id: compId,
    url: c.url,
    runId: c.run_id ?? null,
    operation: c.operation,
    motivation: c.motivation ?? null,
    composedFrom: c.composed_from || [],
    createdAt: Date.now(),
  }]
  saveBoardNow()
}

// ---------- Graph boxes (Resona's apparatus runs — authored Canvas graphs) ----------
// Each generated_graphs[] entry becomes an apparatus card: we execute its
// executor-ready workflow via /api/canvas/execute-stream and render progress
// then the pedagogically relevant outputs. shallowRef + triggerRef mirrors
// mediaBoxes (boxes mutate in place during the stream).
const graphBoxes = shallowRef<GraphRunBox[]>([])
// Handles for in-flight graph run streams, cancelled on unmount.
const graphRunHandles = new Set<CanvasRunHandle>()

interface GeneratedMediaIntent {
  config_id: string
  prompt: string
  motivation?: string | null
  intent_id?: string | null
  /** The pictures the new one is made from, by run_id or upload_id, in order. */
  image_refs?: string[]
}

async function spawnGeneration(intent: GeneratedMediaIntent) {
  if (!firstSighting(intent.intent_id)) return
  // Read before anything runs: a 3D object comes minutes after its offer and
  // still belongs to the turn that offered it.
  const turn = activeAgentTurn()
  if (!imageInputRoute(intent.config_id)?.noOtherPath) {
    await runGeneration(intent, turn)
    return
  }
  // 3D has no text path: the model reads a picture. The same words make the
  // picture first, on a card of its own, and the object is made from it, the
  // order the Flow keeps (finishRun in x2x_flow.vue). Both runs carry the
  // offer's intent id, so the journal and Resona know of both.
  const picture = await runGeneration({ ...intent, config_id: RASTER_IMAGE_MODEL_SINGLE_DEFAULT }, turn)
  // A picture that was taken off the table, or whose conversation was left, is
  // not carried on.
  const onTable = () => mediaBoxes.value.includes(picture)
  if (!picture.outputUrl || !picture.runId || !onTable()) return
  const path = await runPicturePath(picture.outputUrl, picture.runId)
  if (path && onTable()) await runGeneration(intent, turn, path)
}

/** One run and its card. `inputImage` is the server path of the picture a model reads. */
async function runGeneration(
  intent: GeneratedMediaIntent,
  turn: number,
  inputImage?: string,
): Promise<MediaBox> {
  const stream = useGenerationStream()
  const box: MediaBox = {
    id: `gen-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    stream,
    brought: false,
    outputUrl: null,
    mediaType: 'image',
    runId: null,
    error: false,
    isFavorited: false,
    intentId: intent.intent_id || null,
    motivation: intent.motivation || null,
    prompt: intent.prompt,
    configId: intent.config_id,
    createdAt: Date.now(),
  }
  registerPlacement(box.id, 'center', 'agent', turn)
  mediaBoxes.value = [...mediaBoxes.value, box]

  let resultStatus: 'completed' | 'blocked' | 'error' | 'cancelled' = 'error'
  try {
    const result = await stream.executeWithStreaming({
      prompt: intent.prompt,
      output_config: intent.config_id,
      input_image: inputImage,
      ...namedPictureParams(intent.config_id, intent.image_refs ?? []),
      device_id: `${deviceId}_resona${Date.now()}`,
      source_view: 'resona',
    })
    if (result.status === 'blocked' || result.status === 'cancelled') {
      resultStatus = result.status
    }
    if (result.status === 'success' && result.media_output) {
      const mo = result.media_output
      const runId = mo.run_id || result.run_id || null
      const mediaType = mo.media_type || 'image'
      const mediaIndex = mo.index ?? 0
      if (runId) {
        box.runId = runId
        box.mediaType = mediaType
        box.adapted = result.adapted_prompt || null
        // Build the media URL from run_id + type (canonical pattern, mirrors persona).
        // Do NOT trust media_output.url: the backend emits inconsistent url formats
        // per media type and omits it entirely on some audio paths.
        box.outputUrl = mediaType === '3d'
          ? (mo.mesh_url || `/api/media/3d/${runId}`)
          : `/api/media/${mediaType}/${runId}/${mediaIndex}`
        resultStatus = 'completed'
        triggerRef(mediaBoxes)
      }
    }
    if (!box.outputUrl) {
      // No usable result (error status, blocked, or missing run_id) — show it.
      box.error = true
      triggerRef(mediaBoxes)
    }
  } catch (e) {
    console.error('[RESONA] Generation failed:', e)
    box.error = true
    triggerRef(mediaBoxes)
  }
  saveBoardNow()
  reportMediaResult(box, resultStatus)
  return box
}

// J2 provenance: report how a generate_media intent ended back into the
// Werkstatt-Journal (media_result event). Best effort — never blocks the UI;
// respects the journal pause (K1). For blocked results only the generic
// status is recorded, never safety details.
async function reportMediaResult(box: MediaBox, status: 'completed' | 'blocked' | 'error' | 'cancelled') {
  if (!box.intentId || !journalId.value || journalPaused.value) return
  try {
    await fetch(`${apiBase()}/api/resona/journal/${journalId.value}/media`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        intent_id: box.intentId,
        status,
        run_id: box.runId,
        media_type: box.mediaType,
        media_url: box.outputUrl,
        seed: typeof box.stream?.modelMeta.value?.seed === 'number' ? box.stream.modelMeta.value.seed : null,
        device_id: deviceId,
      }),
    })
  } catch (e) {
    console.warn('[RESONA] media_result journal write failed (non-fatal):', e)
  }
}

// ---------- Apparatus runs: execute Resona-authored Canvas graphs ----------

interface GeneratedGraph {
  title: string
  motivation?: string | null
  intent_id?: string | null
  workflow: { nodes: unknown[]; connections: unknown[] }
  summary: string
}

// Node types whose output is a pedagogically relevant text result.
const TEXT_RESULT_TYPES = new Set(['evaluation', 'comparison_evaluator', 'interception', 'translation'])

// Walk complete.results in execution order and keep only the outputs that matter
// pedagogically: every generation node's image/media, every evaluation/comparison/
// interception/translation node's text. seed/resolution/quality/input/collector/
// display are ignored.
function extractGraphResults(
  results: Record<string, unknown>,
  executionOrder: string[],
): GraphResultItem[] {
  const items: GraphResultItem[] = []
  const order = executionOrder.length ? executionOrder : Object.keys(results)
  for (const nodeId of order) {
    const r = results[nodeId] as Record<string, unknown> | undefined
    if (!r) continue
    const nodeType = String(r.type ?? '')
    if (nodeType === 'generation') {
      const output = r.output as Record<string, unknown> | null
      const url = output && typeof output === 'object' ? (output.url as string | undefined) : undefined
      if (!url) continue
      const mediaType = output && typeof output === 'object' ? (output.media_type as string | undefined) : undefined
      items.push({
        nodeId,
        nodeType,
        kind: !mediaType || mediaType === 'image' ? 'image' : 'media',
        url,
        meta: (r.metadata as GraphResultItem['meta']) ?? undefined,
      })
    } else if (TEXT_RESULT_TYPES.has(nodeType)) {
      // evaluation stores commentary under outputs.commentary; the rest use output.
      const outputs = r.outputs as Record<string, unknown> | undefined
      const text =
        (typeof r.output === 'string' ? r.output : undefined) ??
        (outputs && typeof outputs.commentary === 'string' ? (outputs.commentary as string) : undefined)
      if (!text || !text.trim()) continue
      items.push({ nodeId, nodeType, kind: 'text', text })
    }
  }
  return items
}

async function spawnGraphRun(g: GeneratedGraph) {
  if (!firstSighting(g.intent_id)) return
  // REACTIVE, and that is the whole reason this card ever showed anything but
  // its first moment. The card takes the box as ONE prop (`:box="box"`), unlike
  // the media card, which takes its fields one by one. A plain object mutated
  // in place keeps its identity, so Vue compares the child's props, finds them
  // unchanged and skips the child — no matter how often the array around it is
  // triggered. Every apparatus therefore stood at "wird aufgebaut" for the
  // whole of its run and past the end of it, while the run itself completed on
  // the server and wrote its images to disk.
  const box: GraphRunBox = shallowReactive({
    id: `graph-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    intentId: g.intent_id || null,
    title: g.title,
    motivation: g.motivation || null,
    summary: g.summary || '',
    workflow: {
      nodes: (g.workflow?.nodes || []) as Array<Record<string, unknown>>,
      connections: (g.workflow?.connections || []) as Array<Record<string, unknown>>,
    },
    status: 'running',
    progress: [],
    results: [],
    lastEventIndex: -1,
    recovered: [],
    startedAt: Date.now(),
  })
  registerPlacement(box.id, 'center', 'agent', activeAgentTurn())
  graphBoxes.value = [...graphBoxes.value, box]

  // Pull the finished pieces of a torn run off disk and show them as PARTIAL.
  // Reuses the server's partial endpoint, whose URLs point at the same media
  // serve path a completed run uses. Returns true if anything was recovered.
  // (Image filter + box mapping are consumer policy; the fetch lives in the
  // shared client.)
  async function recoverPartial(opts: { keepError?: boolean } = {}): Promise<boolean> {
    if (!box.runId) return false
    const body = await fetchCanvasPartial(box.runId, apiBase())
    if (!body) return false
    const imgs = (body.items || []).filter((it) => it.kind === 'image' && it.url)
    if (!imgs.length) return false
    box.recovered = imgs.map((it) => ({
      kind: 'image' as const, url: it.url, index: it.index, nodeLabel: it.node_label,
    }))
    box.recoveredPending = body.prompts_pending ?? 0
    // A torn connection leaves a PARTIAL run. A node that failed leaves a
    // FAILED one — that stays said. Either way the finished pieces are shown.
    if (!opts.keepError) box.status = 'partial'
    box.finishedAt = Date.now()
    return true
  }

  // The shared client owns transport, SSE framing, the `?after=` cursor and
  // the reconnect/status loop; this view owns every box mutation.
  const handle = startCanvasRun(
    {
      nodes: box.workflow.nodes,
      connections: box.workflow.connections,
      device_id: deviceId,
      lang: locale.value,
    },
    {
      baseUrl: apiBase(),
      reconnect: true,
      onEvent: (event) => {
        // Mirror the core cursor onto the box (GraphRunBox contract unchanged).
        if (typeof event.id === 'number' && event.id > box.lastEventIndex) {
          box.lastEventIndex = event.id
        }
        switch (event.type) {
          case 'run_started': {
            const d = event.data as { run_id?: string }
            if (d.run_id) box.runId = d.run_id
            break
          }
          case 'progress': {
            const d = event.data as { node_id: string; node_type: string; message?: string }
            const row: GraphProgressRow = { nodeId: d.node_id, nodeType: d.node_type, message: d.message }
            box.progress = [...box.progress, row]
            break
          }
          case 'node_complete': {
            const d = event.data as {
              node_id: string
              node_type: string
              output_preview?: { type?: string; url?: string; preview?: string } | null
            }
            const preview = d.output_preview
            if (preview) {
              for (let i = box.progress.length - 1; i >= 0; i--) {
                const row = box.progress[i]
                if (row && row.nodeId === d.node_id) {
                  if (preview.type === 'image' && preview.url) row.previewUrl = preview.url
                  else if (preview.type === 'text' && preview.preview) row.previewText = preview.preview
                  break
                }
              }
              box.progress = [...box.progress]
            }
            break
          }
          case 'complete': {
            const d = event.data as {
              results: Record<string, unknown>
              executionOrder: string[]
              exportPath?: string
              run_id?: string
            }
            box.results = extractGraphResults(d.results || {}, d.executionOrder || [])
            if (d.run_id) box.runId = d.run_id
            else if (d.exportPath) {
              const parts = d.exportPath.split('/').filter(Boolean)
              box.runId = parts.length ? parts[parts.length - 1] : box.runId
            }
            box.status = 'complete'
            box.finishedAt = Date.now()
            break
          }
          case 'cancelled': {
            // The card has no stop of its own. The run was ended from outside
            // (POST /api/canvas/runs/<id>/cancel, by its seat, the course's
            // leader or an admin): what had finished is shown, nothing failed.
            const d = event.data as { results?: Record<string, unknown>; executionOrder?: string[] }
            box.results = extractGraphResults(d.results || {}, d.executionOrder || [])
            box.status = 'complete'
            box.finishedAt = Date.now()
            break
          }
          case 'error': {
            const d = event.data as { message?: string }
            box.status = 'error'
            box.error = d.message || 'Execution failed'
            box.finishedAt = Date.now()
            break
          }
        }
      },
    },
  )
  graphRunHandles.add(handle)
  const outcome = await handle.done
  graphRunHandles.delete(handle)

  let reportStatus: 'completed' | 'error' = 'error'
  switch (outcome.kind) {
    case 'aborted':
      return  // silent: no error card, no journal write (pre-refactor behavior)
    case 'complete':
    case 'cancelled':
      reportStatus = 'completed'
      break
    case 'server_error':
      // The run failed and stays failed, but what it rendered before failing is
      // not lost with it: same recovery the torn path uses, error line kept.
      await recoverPartial({ keepError: true })
      reportStatus = 'error'  // box already set to error inside onEvent
      break
    case 'torn': {
      // error present = thrown network tear (Safari "Load failed" / Chrome
      // "Failed to fetch"); absent = clean EOF after exhausted reconnects.
      // Either way, try to recover finished pieces by run_id first.
      if (outcome.error) console.error('[RESONA] Graph run failed:', outcome.error)
      const recovered = await recoverPartial()
      if (!recovered) {
        box.status = 'error'
        box.error = outcome.error
          ? t('resonaGraphCard.connectionLost')
          : (box.error || t('resonaGraphCard.connectionLost'))
        box.finishedAt = Date.now()
      }
      reportStatus = 'error'  // provenance: the run did not finish cleanly
      break
    }
    case 'transport_error': {
      console.error('[RESONA] Graph run failed:', outcome.error)  // raw thrown value, as before
      // outcome.error is the raw thrown value: re-derive rawMsg exactly as the
      // legacy outer catch did, so non-Error throws surface 'Network error'.
      const rawMsg = outcome.error instanceof Error ? outcome.error.message : ''
      box.status = 'error'
      box.error = rawMsg || 'Network error'
      box.finishedAt = Date.now()
      reportStatus = 'error'
      break
    }
  }
  triggerRef(graphBoxes)
  saveBoardNow()
  reportGraphResult(box, reportStatus)
}

async function reportGraphResult(box: GraphRunBox, status: 'completed' | 'error') {
  if (!box.intentId || !journalId.value || journalPaused.value) return
  try {
    await fetch(`${apiBase()}/api/resona/journal/${journalId.value}/media`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        intent_id: box.intentId,
        status,
        run_id: box.runId ?? null,
        media_type: 'canvas',
        device_id: deviceId,
      }),
    })
  } catch (e) {
    console.warn('[RESONA] graph media_result journal write failed (non-fatal):', e)
  }
}

async function downloadBoxMedia(box: MediaBox) {
  if (!box.outputUrl) return
  const runIdMatch = box.outputUrl.match(/\/api\/media\/\w+\/(.+)$/)
  const runId = runIdMatch ? runIdMatch[1] : 'media'
  const ext = mediaExtension(box.mediaType)
  const name = `ai4artsed_${runId}.${ext}`
  if (box.brought && HELD_ADDRESS.test(box.outputUrl)) {
    // Somebody's own picture while it is still being checked: no run made it.
    downloadBlob(await (await fetch(box.outputUrl)).blob(), name)
    return
  }
  await downloadMedia(box.outputUrl, name)
}

async function toggleFavorite(box: MediaBox) {
  if (!box.runId) return
  // The global gallery view can surface foreign favorites. Since 2026-08-29
  // the backend refuses a foreign delete (favorites_routes `_may_change`), so
  // this is no longer the only thing standing in the way — it stays because a
  // dropped foreign favorite is view-only, and a toggle that can only come
  // back as a 403 is not worth offering. Whose it is the server says
  // (`may_change`): a favourite belongs to the account it was kept under.
  const rec = favoritesStore.favorites.find(f => f.run_id === box.runId)
  if (rec && rec.may_change !== true) return
  const success = await favoritesStore.toggleFavorite(
    box.runId,
    box.mediaType as 'image' | 'video' | 'audio' | 'music' | '3d',
    deviceId,
    'anonymous',
    'resona'
  )
  if (success) {
    box.isFavorited = starOf(box)
    triggerRef(mediaBoxes)
  }
}


// ---------- Material intake (human gesture: favorites drag-in + OS file drop) ----------
const safetyStore = useSafetyEventStore()

/**
 * Brought pictures whose upload and check are still running. Until both are
 * through, the card shows the picture from this browser alone (a data URL),
 * and nothing of it can go with a turn: `buildBroughtItems` names a picture by
 * its upload. A turn sent in that time went without it while the card stood on
 * the table (2026-12-07), so the turn waits for these (`tablePicturesSettled`).
 */
const broughtIntakePending = ref(new Set<string>())

function setBroughtPending(id: string, pending: boolean) {
  if (broughtIntakePending.value.has(id) === pending) return
  const next = new Set(broughtIntakePending.value)
  if (pending) next.add(id)
  else next.delete(id)
  broughtIntakePending.value = next
}

const tablePicturesPending = computed(() =>
  mediaBoxes.value.some(b => broughtIntakePending.value.has(b.id) && zoneOf(b.id) === 'center'),
)
const waitingForTablePictures = ref(false)

/** Set when the page goes, so a turn still waiting for its pictures is dropped
 *  instead of being sent from a page nobody sees. */
const pageLeft = ref(false)
onUnmounted(() => { pageLeft.value = true })

/** True once no picture in the middle is pending; false when the page went first. */
function tablePicturesSettled(): Promise<boolean> {
  if (!tablePicturesPending.value) return Promise.resolve(true)
  return new Promise((resolve) => {
    const stop = watch([tablePicturesPending, pageLeft], ([pending, left]) => {
      if (left) {
        stop()
        resolve(false)
        return
      }
      if (pending) return
      stop()
      resolve(true)
    })
  })
}

function removeBroughtBox(id: string) {
  setBroughtPending(id, false)
  mediaBoxes.value = mediaBoxes.value.filter(b => b.id !== id)
  dropPlacement(id)
  saveBoardNow()
}

function addBroughtBox(
  mediaType: string,
  outputUrl: string | null,
  runId: string | null,
  meta: AsmItem['meta'],
): MediaBox {
  const box: MediaBox = {
    id: `drop-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    stream: null,
    brought: true,
    outputUrl,
    mediaType,
    runId,
    error: false,
    isFavorited: runId ? favoritesStore.isFavorited(runId) : false,
    intentId: null,
    motivation: null,
    prompt: meta?.prompt ?? '',
    configId: meta?.config ?? '',
    createdAt: Date.now(),
  }
  registerPlacement(box.id, 'center', 'user', turnCounter.value)
  mediaBoxes.value = [...mediaBoxes.value, box]
  return box
}

function broughtBoxHandle(box: MediaBox, kind: AsmItem['kind']): AsmItem {
  let _x = 0, _y = 0, _w = 280, _h = 260
  return {
    id: box.id,
    kind,
    get x() { return _x },
    set x(v: number) { _x = Math.round(v) },
    get y() { return _y },
    set y(v: number) { _y = Math.round(v) },
    get w() { return _w },
    set w(v: number) { _w = v },
    get h() { return _h },
    set h(v: number) { _h = v },
    get src() { return box.outputUrl ?? undefined },
    set src(v: string | undefined) { box.outputUrl = v ?? null; triggerRef(mediaBoxes) },
    get runId() { return box.runId ?? undefined },
    set runId(v: string | undefined) {
      box.runId = v ?? null
      box.isFavorited = v ? favoritesStore.isFavorited(v) : false
      triggerRef(mediaBoxes)
    },
    get failed() { return box.error },
    set failed(v: boolean | undefined) {
      // A picture whose upload failed never reaches a turn, and its card would
      // say that a generation did not finish. It leaves the table, and the
      // window says the platform could not take it in, as for a favourite
      // whose intake failed (`placeArtifactImage`).
      if (v) {
        removeBroughtBox(box.id)
        safetyStore.reportBlock(null, { operational: true, uploadFailed: true })
        return
      }
      box.error = false
      triggerRef(mediaBoxes)
    },
    get uploading() { return broughtIntakePending.value.has(box.id) },
    set uploading(v: boolean | undefined) { setBroughtPending(box.id, !!v) },
    imageId: undefined,
    path: undefined,
  }
}

async function holdUnlessChecked(card: MemoCard, text: string) {
  const safety = await quickTextSafetyCheck(text, locale.value)
  if (safety.safe) return
  if (!memoCards.value.some(c => c.id === card.id)) return
  dismissMemo(card.id)
  safetyStore.reportBlock(safety.block, { operational: safety.operational })
}

function broughtTextHandle(wx = 0, wy = 0): AsmItem {
  let card: MemoCard | null = null
  return {
    id: `memo-drop-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    kind: 'text',
    x: wx,
    y: wy,
    w: 280,
    h: 180,
    get text() { return card?.text ?? '' },
    set text(v: string | undefined) {
      const trimmed = (v ?? '').trim()
      if (!trimmed) return
      if (card) {
        card.text = trimmed
        card.title = memoTitle(trimmed)
        return
      }
      const next = layMemo(trimmed, 'brought')
      card = next
      void holdUnlessChecked(next, trimmed)
    },
  }
}

const intakeFileInput = ref<HTMLInputElement | null>(null)

const { onDrop: intakeDrop } = useMaterialIntake({
  fileInput: intakeFileInput,
  adapter: {
    toWorldPoint: () => ({ x: 0, y: 0 }),
    addText: (x = 0, y = 0) => broughtTextHandle(x, y),
    addImage: (src) => {
      const box = addBroughtBox('image', src, null, undefined)
      return broughtBoxHandle(box, 'image')
    },
    addMedia: (kind, src, runId) => {
      const box = addBroughtBox(kind, src, runId, undefined)
      return broughtBoxHandle(box, kind)
    },
    removeItem: (id) => removeBroughtBox(id),
    placeArtifactImage: async (runId, url, meta) => {
      const box = addBroughtBox('image', url, runId, meta)
      // Pending like a picture from the files: a turn waits for the check.
      setBroughtPending(box.id, true)
      try {
        const { up, safety } = await uploadCheckedImageFromUrl(url, `${runId || 'favorite'}.png`)
        if (!mediaBoxes.value.some(b => b.id === box.id)) return
        if (up && safety.safe) {
          if (safety.vlmDescription) safetyStore.reportAnalysis(safety.vlmDescription, true)
          return
        }
        removeBroughtBox(box.id)
        safetyStore.reportBlock(safety.block, {
          vlmDescription: safety.vlmDescription,
          operational: safety.operational,
        })
      } catch {
        removeBroughtBox(box.id)
        safetyStore.reportBlock(null, { operational: true, uploadFailed: true })
      } finally {
        setBroughtPending(box.id, false)
      }
    },
    placeArtifactMedia: (kind, src, runId, meta) => {
      addBroughtBox(meta?.mediaType ?? kind, src, runId, meta)
    },
    artifactDragSource: () => null,
    reportSafetyBlocked: (r: QuickSafetyResult) =>
      safetyStore.reportBlock(r.block, {
        vlmDescription: r.vlmDescription,
        operational: r.operational,
      }),
    reportSafetyAnalysis: (d: string) => safetyStore.reportAnalysis(d, true),
  },
})

function onCenterExternalDragOver() {
  if (!activeDrag.value) externalDragOverCenter.value = true
}

function onCenterExternalDragLeave(e: DragEvent) {
  const cur = e.currentTarget as HTMLElement | null
  const rel = e.relatedTarget as Node | null
  if (cur && rel && cur.contains(rel)) return
  externalDragOverCenter.value = false
}

function onBoardDrop(e: DragEvent) {
  externalDragOverCenter.value = false
  intakeDrop(e)
}

// ---------- Image input (attach + camera) ----------

const fileInputRef = ref<HTMLInputElement | null>(null)
const attachedImagePath = ref<string | null>(null)
const attachedImagePreview = ref<string | null>(null)
const isUploading = ref(false)
/** The uploads sent with the messages of this conversation, oldest first. */
const sentPictures = ref<string[]>([])
const SENT_PICTURES_MAX = 20

function rememberSentPicture(servedUrl: string | null) {
  const id = servedUrl?.match(/\/api\/media\/uploads\/([^/?#]+)$/)?.[1]
  if (id) sentPictures.value = [...sentPictures.value.filter(x => x !== id), id].slice(-SENT_PICTURES_MAX)
}

/**
 * A picture attached to the conversation, from the file button or the camera.
 *
 * It goes through the platform's own intake — upload, then the image check —
 * like every other picture that enters a surface. Until 2026-09-04 this
 * function posted the file itself and put the path straight into the composer,
 * so a photograph taken here reached the vision model with nobody having looked
 * at it; the board intake of this same view was checked all along.
 */
async function uploadImageBlob(blob: Blob, filename: string) {
  isUploading.value = true
  try {
    const { up, safety } = await uploadCheckedImage(
      new File([blob], filename, { type: blob.type || 'image/jpeg' }))
    if (!up || !safety.safe) {
      safetyStore.reportBlock(safety.block, {
        vlmDescription: safety.vlmDescription,
        operational: safety.operational,
      })
      return
    }
    if (safety.vlmDescription) safetyStore.reportAnalysis(safety.vlmDescription, true)
    attachedImagePath.value = up.path
    attachedImagePreview.value = up.servedUrl
  } catch (e) {
    console.error('[RESONA] Image upload failed:', e)
    safetyStore.reportBlock(null, { operational: true, uploadFailed: true })
  } finally {
    isUploading.value = false
  }
}

function onFileSelected(ev: Event) {
  const input = ev.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) uploadImageBlob(file, file.name)
  input.value = ''
}

function removeAttachment() {
  attachedImagePath.value = null
  attachedImagePreview.value = null
}

// The page hidden or gone: `stage` sends what is still out (useKeptBoard).
onMounted(async () => {
  loadSpeechStatus()
  window.addEventListener('keydown', onHeldEscapeKey, true)
  firstRestore = restoreJournal()
  await firstRestore
  speakFromIdx.value = messages.value.length
})

onUnmounted(() => {
  window.removeEventListener('keydown', onHeldEscapeKey, true)
  stopSpeech()
  cleanupActiveDrag()
  if (returnedShelfTimer) clearTimeout(returnedShelfTimer)
  // Cancel any in-flight apparatus run streams so their readers don't leak.
  for (const h of graphRunHandles) h.cancel()
  graphRunHandles.clear()
})


// ---------- Ambient voice: state fed to the shared <ResonaVoice> ----------
//
// The reply arrives as a stream (/api/chat/stream, `streamingIdx`), and the
// words and the voice follow it as it grows. The token cadence that was once
// simulated on top of a whole reply is gone; the stream itself is the pace.

// [[PLAN:]] blocks are pulled into persistent plan-objects (see extractPlans),
// never spoken in the fading voice. Raw content stays in messages[] untouched.
function stripPlans(content: string): string {
  return content
    .replace(PLAN_BLOCK_RE, '')
    .replace(INQUIRY_BLOCK_RE, '')
    // Any action marker, whichever action: a marker is never prose, and one
    // this surface has no chip for stands nowhere.
    .replace(/\[\[ACTION:[^\]]*\]\]/gi, '')
    // A block still being written — `[[PLAN:` / `[[INQUIRY:` with no closing tag yet, or the
    // first characters of its marker at the very end of the text — is not
    // prose either. It is cut off at its opening, so that neither the words
    // nor the voice carry half a card while the rest of it arrives.
    .replace(/\[\[(?:PLAN|INQUIRY|ACTION|\/PLAN|\/INQUIRY)\b[\s\S]*$/i, '')
    .replace(/\[\[[A-Za-z\/]{0,8}$/, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

// The words are SPOKEN. Markdown scaffolding (bold marks, backticks, headers)
// is document syntax — it never reaches the standing line.
function stripSpoken(content: string): string {
  return stripPlans(content)
    // Unpaired as well as paired: while the text is arriving, the closing
    // marks are not there yet, and a sentence that went to the voice with its
    // asterisks would no longer be the sentence that stands once they close.
    // Asterisks inside a code span go with them (`**kwargs` stands as kwargs);
    // this surface is a workshop, and code is read nowhere on it.
    .replace(/\*\*/g, '')
    .replace(/`/g, '')
    .replace(/^#{1,6}\s+/gm, '')
    // The evidence duty's own notation, `[src: …]` and `[own]`, taken off the
    // way evidence_duty.strip_markers takes it off the closing reply. The
    // pieces of the stream never pass that filter, and a sentence goes to the
    // voice before the closing reply exists.
    .replace(/[ \t]*\[\s*(?:src\s*:\s*[^\]]*?|own)\s*\]\s*(?=[.,;:!?])/gi, '')
    .replace(/[ \t]*\[\s*(?:src\s*:\s*[^\]]*?|own)\s*\]/gi, '')
    // A marker still open at the end of the arriving text — `[src: Die Stadt`
    // with its `]` not there yet, or the first letters of one — stays out too:
    // a full stop inside it would otherwise close a sentence for the voice
    // that the closing text, marker gone, does not have.
    .replace(/[ \t]*\[\s*(?:s(?:r(?:c(?:\s*:[^\]]*)?)?)?|o(?:w(?:n)?)?)$/i, '')
}

// Resona surfaces reset/delete as a confirm chip (she never runs it herself).
function extractAction(content: string) {
  const m = content.match(ACTION_BLOCK_RE)
  if (m) pendingAction.value = m[1] as 'new_conversation' | 'delete_conversation'
}


const lastSaidIdx = computed(() => {
  for (let i = messages.value.length - 1; i >= 0; i--) {
    if (messages.value[i]!.role === 'assistant') return i
  }
  return -1
})
// Read-only render copy for the voice. messages[] is never mutated here — how
// the words stand up and give way is ResonaVoice's job, and purely visual.
const voiceTrail = computed<VoiceUtterance[]>(() => {
  const out: VoiceUtterance[] = []
  messages.value.forEach((msg, idx) => {
    const said = msg.role === 'assistant' ? stripSpoken(msg.content) : msg.content
    const text = msg.notice ? (said ? said + '\n\n' + msg.notice : msg.notice) : said
    // An empty line is nothing to stand up — except while it is being written,
    // where it is the line about to carry the answer.
    if (!text && !(msg.withdrawn?.length) && idx !== streamingIdx.value) return
    out.push({
      id: idx,
      role: msg.role,
      text,
      liftable: msg.role === 'assistant',
      withdrawn: msg.withdrawn?.map(stripSpoken).filter(Boolean),
    })
  })
  return out
})

// Listening while the request is out, idle once the reply stands. The written
// line is its own liveness while it grows; 'speaking' belongs to the acoustic
// voice and is set by the coupling, not here.
const speakState = computed<SpeakState>(() => (isLoading.value ? 'listening' : 'idle'))

/** Which line is still being written, by index into messages. */
const streamingIdx = ref<number | null>(null)

// Whether Together is heard is `useSpeech().isAvailable`: the installation can speak and the main-menu switch is on; the words always stand.
const {
  isAvailable: speechAvailable,
  speakingKey,
  pendingKey,
  blockedKey,
  soundingPiece,
  loadStatus: loadSpeechStatus,
  speak: speakAloud,
  stop: stopSpeech,
  resume: resumeSpeech,
} = useSpeech()

// ---------- The open line ----------
//
// Nothing in the corner stands for this agent. It is present in what it says,
// in the voice that says it and in what it makes on the board: no
// representation, only presentation in the action. The mask in the app
// overlay is help, exactly as on every other page.
const pageInputRef = ref<HTMLTextAreaElement | null>(null)

// The open line wraps as it is written in, and a wrapping line has to be told
// its own height. Hung on the model rather than on the keystroke, so it also
// holds for the ways in that never touch the keyboard: writing from anywhere on
// the surface, and the line cleared on send.
watch(userInput, () => { void nextTick(() => growWriteLine(pageInputRef.value)) })

// ---------- Writing is the default way in ----------
//
// A keystroke anywhere lands in the open line, which stands in the exchange
// itself (composables/useDirectWriting, components/ResonaVoice.vue).
function focusCompose() {
  void nextTick(() => pageInputRef.value?.focus({ preventScroll: true }))
}

useDirectWriting({
  text: userInput,
  focus: focusCompose,
  paused: () => !!fullscreenImage.value,
})

// The plus names a way in; this page already knows how to receive each one.
// It offers the two it has: a picture from a file, and a note the room writes
// itself (addNote). The camera is not among them — its modal was removed with
// 39d42f17, and a way the page cannot take is not drawn (IntakePlus.vue).
const INTAKE_OFFERS: IntakeKind[] = ['upload', 'text']
function onIntake(kind: IntakeKind) {
  if (kind === 'upload') fileInputRef.value?.click()
  else if (kind === 'text') addNote()
}

// ---------- What this page says about itself ----------
//
// It is HELP that says it, in help's panel, on the first arrival and on every
// click on the mask afterwards — exactly as on every other page of the
// platform (components/ChatOverlay.vue, stores/pageAddress.ts). The text
// appears in Help as on every page, and no longer on the surface.
//
// It stood on the surface itself before, put there by the platform voice,
// because this page owned its mask and had no panel to open. It has one now.
// The voice stays mounted and stays askable — what goes is this page pushing
// its own address into it.
const platformVoice = ref<PlatformVoiceHandle | null>(null)

const isSounding = computed(() => speakingKey.value !== null)
/** Being synthesized — a different thing from being audible, and much longer. */
const isPreparing = computed(() => pendingKey.value !== null)
/** Synthesized, but the browser wants a tap before it sounds. */
const isBlocked = computed(() => blockedKey.value !== null)

/** The utterance this surface has ASKED to be spoken — set before the request
 *  and unset when it has settled, one way or the other. See the speak watcher. */
const askedKey = ref<number | null>(null)

// The voice sets the pace of the words: where Resona is heard, a sentence
// stands up when its piece begins to sound. With the voice switched off there
// is no voice to follow, nothing is handed over, and the words keep reading
// pace.
//
// The fields are ACCESSORS, not the values they had when this object was made.
// The turn's own words are handed to the voice component in a render, and the
// key that says "this is being spoken" is set after that render, by the watcher
// below — so a snapshot would reach the words one render too late, every time,
// and the whole reply would already be standing before the coupling could hold
// anything back. Read live, the words are held from the very first pass. That
// the object then never changes is worth having on a board this size: a piece
// starting to sound no longer re-renders the entire workshop.
const voiceCoupling = computed(() => {
  if (!speechAvailable.value) return null
  return {
    get piece() { return soundingPiece.value },
    get askedKey() { return askedKey.value },
    get pendingKey() { return pendingKey.value },
    get speakingKey() { return speakingKey.value },
    get blockedKey() { return blockedKey.value },
    // The words must be cut the way the audio was cut, or sentence and piece
    // are not the same thing. The component is given the cutter because it must
    // stay usable where nothing is spoken at all.
    segment: splitForSpeech,
  }
})

// Restored history is a record, not a turn: Resona does not read the journal
// back to the room on page load. Only what is said from here on is spoken.
const speakFromIdx = ref(Number.POSITIVE_INFINITY)

// Watched together with the writing: the line is pushed empty and grows, so
// its INDEX no longer changes when the turn becomes speakable. What says the
// turn is whole is the writing being over.
watch([lastSaidIdx, streamingIdx], ([idx, streaming]) => {
  // Whether a voice is coming is decided when the turn BEGINS, not when it is
  // finished. The words follow it sentence by sentence, and they can only do
  // that if they know from their first pass that one is on the way: a reply
  // that arrives while nothing has been asked stands complete before the first
  // clip exists, and voice and writing then run side by side, which is wrong:
  // the sentences must not arrive in parallel.
  const speakable =
    idx >= 0 && idx >= speakFromIdx.value && speechAvailable.value
  if (streaming !== null) {
    if (speakable && idx === streaming) askedKey.value = idx
    return
  }
  speechTrace(`Resona-Zug ${idx}: ab=${speakFromIdx.value}, verfuegbar=${speechAvailable.value}`)
  // Asked while it was arriving and not spoken after all: the words are
  // released rather than left waiting for a voice that never comes.
  const stay = (why: string) => {
    speechTrace('  still: ' + why)
    spoken.end()
    if (askedKey.value === idx) askedKey.value = null
  }
  if (idx < 0 || idx < speakFromIdx.value) {
    return stay('aelter als der Sitzungsanfang (wiederhergestellt)')
  }
  if (!speechAvailable.value) return stay('Stimme aus oder nicht verfuegbar')
  const msg = messages.value[idx]
  if (!msg) return stay('kein Zug an diesem Platz')
  const said = stripSpoken(msg.content)
  if (!said) return stay('nichts Gesprochenes in diesem Zug')
  // Said here, one line before the asking, because the speech itself cannot say
  // it early enough: speak() may reach its own key only a microtask later, or
  // return before it ever sets one (nothing to say, no voice available, too
  // long a text). This surface knows NOW that it is asking, and the words that
  // are to follow this voice need that answer on the very pass that stands the
  // turn up. It is unsaid again the moment the asking is over, however it
  // ended — a voice that is over is one the words no longer have to follow.
  askedKey.value = idx
  spoken.hand(idx, said, true)
}, { flush: 'post' })

// ---- The voice follows the writing ----
//
// A sentence goes to the voice once the stream has begun the sentence after
// it, and the last one goes with the closing text: the first sentence is
// readable after two or three seconds, and the reply takes ten or twenty
// more. What waits, what is dropped with a text taken back, what
// goes on when the closing text differs, and what stays over is decided in
// one place for both speaking surfaces: useSpokenTurn / useSpeech().follow.
const spoken = useSpokenTurn(() => locale.value, askedKey)

// Watched on the writing itself: every token hands over what it has closed.
// Only for the turn this surface has asked to be spoken — that decision is
// made above, when the turn begins.
watch(
  () => {
    const s = streamingIdx.value
    return s === null ? null : stripSpoken(messages.value[s]?.content ?? '')
  },
  text => {
    const idx = streamingIdx.value
    if (idx === null || text === null || askedKey.value !== idx) return
    spoken.hand(idx, text, false)
  },
  { flush: 'post' },
)

// Nothing here waits for the words to finish arriving any more. The handler
// stays because the component still declares the signal — with no streaming-id
// passed it never fires, and if one is ever passed again this end is honest.
function onRevealDone() { /* no-op */ }
function onVoiceLift(u: VoiceUtterance) { liftToMemo(u.text) }

// Hearing it again is a request, so it is spoken even when the automatic
// reading did not apply — restored history included. Clicking while it is
// still sounding stops it.
function onVoiceReplay(u: VoiceUtterance) {
  if (!speechAvailable.value) return
  // A held-back utterance goes first: this tap is the gesture it was missing.
  if (blockedKey.value !== null) { resumeSpeech(); return }
  if (speakingKey.value === u.id || pendingKey.value === u.id) {
    // Said here as well: the voice reports a stopped utterance as over and
    // the words are released through `over` (useSpeech().follow), but a
    // microtask later. Being asked for is over the moment it is stopped, on
    // this pass, and the rest of that turn's words stand.
    stopSpeech()
    askedKey.value = null
    return
  }
  if (u.text) void speakAloud(u.text, locale.value, u.id)
}


// ---------- Memos: lift an utterance out to keep it ----------
interface MemoCard {
  id: string
  text: string
  title: string
  collapsed: boolean
  source: MemoSource
  createdAt: number
}
const memoCards = ref<MemoCard[]>([])

// ---------- Anchors & direct literature/scenario filing in Agent-Regal ----------
interface EntityCard {
  id: string
  key: string
  kind: string
  name: string
  noteKind?: string
  detail: string
  profile?: string
  facts: string[]
  link?: string
  source?: { version: string; scenario: string }
}

const entityCards = shallowRef<EntityCard[]>([])
const libraryDossiers = shallowReactive<Record<string, LibraryDossierView>>({})
const dossierTranslations = shallowReactive<Record<string, LibraryDossierTranslationView>>({})
const scenarioTranslations = shallowReactive<Record<string, { title: string; detail: string }>>({})
interface SessionCourtesyTranslation {
  title?: string
  purpose?: string
  steps?: string[]
  extra?: string[]
  profile?: string
  excerpt?: string
  backDetail?: string
  text?: string
}
const sessionCourtesyTranslations = shallowReactive<Record<string, SessionCourtesyTranslation>>({})
const courtesyActiveLangByItem = reactive<Record<string, string>>({})
const courtesyLoadingKeys = reactive(new Set<string>())
const courtesyErrors = reactive<Record<string, string>>({})
const loadingDossierIds = reactive(new Set<string>())
const failedDossierIds = new Set<string>()
const DIRECT_AGENT_SHELF_ENTITY_KINDS = new Set(['document', 'page', 'scenario', 'note'])

async function ensureLibraryDossier(docId: string, wantLang?: string) {
  const id = docId.trim()
  if (!id || failedDossierIds.has(id)) return
  const lang = (wantLang || locale.value || '').trim().toLowerCase()
  const existing = libraryDossiers[id]
  if (existing) {
    if (
      lang
      && !dossierTranslations[`${id}:${lang}`]
      && Array.isArray(existing.available_translations)
      && existing.available_translations.includes(lang)
      && !loadingDossierIds.has(`${id}:${lang}`)
    ) {
      loadingDossierIds.add(`${id}:${lang}`)
      try {
        const res = await fetch(`${apiBase()}/api/resona/library/${encodeURIComponent(id)}?lang=${encodeURIComponent(lang)}`)
        if (res.ok) {
          const data = await res.json()
          if (data?.courtesy_translation?.lang) {
            dossierTranslations[`${id}:${data.courtesy_translation.lang}`] = data.courtesy_translation as LibraryDossierTranslationView
          }
        }
      } catch {
        /* ignore background preload error */
      } finally {
        loadingDossierIds.delete(`${id}:${lang}`)
      }
    }
    return
  }
  if (loadingDossierIds.has(id)) return
  loadingDossierIds.add(id)
  try {
    const qs = lang ? `?lang=${encodeURIComponent(lang)}` : ''
    const res = await fetch(`${apiBase()}/api/resona/library/${encodeURIComponent(id)}${qs}`)
    if (!res.ok) {
      failedDossierIds.add(id)
      return
    }
    const data = await res.json()
    if (data && typeof data.doc_id === 'string' && Array.isArray(data.sections)) {
      if (data.courtesy_translation?.lang) {
        dossierTranslations[`${id}:${data.courtesy_translation.lang}`] = data.courtesy_translation as LibraryDossierTranslationView
      }
      libraryDossiers[id] = data as LibraryDossierView
    } else {
      failedDossierIds.add(id)
    }
  } catch {
    failedDossierIds.add(id)
  } finally {
    loadingDossierIds.delete(id)
  }
}

const KNOWN_NOTE_KINDS = ['goal', 'milestone', 'tool_choice', 'discarded', 'canvas_solution', 'note']

function entityKindLabel(kind: string): string {
  const known = ['apparatus', 'note', 'document', 'page', 'scenario']
  return known.includes(kind) ? t(`resonaEntityCard.${kind}`) : kind
}

function entityNoteKind(c: Pick<EntityCard, 'kind' | 'key' | 'name' | 'noteKind'>): string {
  if (c.kind !== 'note') return ''
  if (c.noteKind) return c.noteKind.trim().toLowerCase()
  const keyMatch = c.key?.match(/^note:([^:]+):/i)
  if (keyMatch?.[1]) return keyMatch[1].trim().toLowerCase()
  return (c.name || '').trim().toLowerCase()
}

function entityDisplayName(c: Pick<EntityCard, 'kind' | 'key' | 'name' | 'noteKind'>): string {
  if (c.kind === 'note') {
    const nk = entityNoteKind(c)
    if (KNOWN_NOTE_KINDS.includes(nk)) {
      return t(`resonaEntityCard.noteKinds.${nk}`)
    }
  }
  return c.name
}

function entityCite(c: EntityCard): string {
  const f = c.facts[0]
  if (!f || /^https?:\/\//i.test(f)) return ''
  return f
}

function formatShortCite(rawCite: string): string {
  if (!rawCite) return ''
  const parts = rawCite.split('·').map(s => s.trim()).filter(Boolean)
  return parts.length >= 2 ? `${parts[0]} (${parts[1]})` : rawCite
}

function spawnEntity(e: {
  kind?: string; key?: string; name?: string; note_kind?: string; detail?: string; profile?: string; facts?: string[]
  link?: string
  source?: { version?: unknown; scenario?: unknown } | null
} | null | undefined) {
  if (!e || !e.key || !e.name) return
  const kind = e.kind || ''
  const goesDirectToAgentShelf = DIRECT_AGENT_SHELF_ENTITY_KINDS.has(kind)
  const existing = entityCards.value.find(c => c.key === e.key)
  if (existing) {
    if (e.detail && e.detail.length > existing.detail.length) {
      existing.detail = e.detail
      triggerRef(entityCards)
    }
    if (e.profile && !existing.profile) {
      existing.profile = e.profile
      triggerRef(entityCards)
    }
    // A re-read brings the address the library records now, an empty one
    // included (resona_entities sends `link` with every document).
    if (typeof e.link === 'string' && (existing.link ?? '') !== e.link) {
      existing.link = e.link || undefined
      triggerRef(entityCards)
    }
    if (zoneOf(existing.id) === 'agent') {
      if (goesDirectToAgentShelf) {
        placements[existing.id] = {
          ...placements[existing.id]!,
          zone: 'agent',
          origin: 'agent',
          turn: activeAgentTurn(),
        }
      } else {
        placements[existing.id] = { zone: 'center', origin: 'agent', turn: activeAgentTurn() }
      }
    }
    saveBoardNow()
    return
  }
  const card: EntityCard = {
    id: `entity-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    key: e.key,
    kind,
    name: e.name,
    ...(typeof e.note_kind === 'string' && e.note_kind ? { noteKind: e.note_kind } : {}),
    detail: e.detail || '',
    ...(typeof e.profile === 'string' && e.profile ? { profile: e.profile } : {}),
    facts: Array.isArray(e.facts) ? e.facts : [],
    ...(typeof e.link === 'string' && e.link ? { link: e.link } : {}),
  }
  const src = e.source
  if (src && typeof src.version === 'string' && typeof src.scenario === 'string') {
    card.source = { version: src.version, scenario: src.scenario }
  }
  registerPlacement(card.id, goesDirectToAgentShelf ? 'agent' : 'center', 'agent', activeAgentTurn())
  entityCards.value = [...entityCards.value, card]
  saveBoardNow()
}

function removeEntity(id: string) {
  entityCards.value = entityCards.value.filter(c => c.id !== id)
  dropPlacement(id)
  saveBoardNow()
}

let memoSeq = 0
const MEMO_MAX = 16

function memoTitle(text: string): string {
  const clean = text.replace(/\s+/g, ' ').trim()
  if (clean.length <= 46) return clean
  const cut = clean.slice(0, 46)
  const lastSpace = cut.lastIndexOf(' ')
  return (lastSpace > 20 ? cut.slice(0, lastSpace) : cut).trimEnd() + '…'
}

function layMemo(text: string, source: MemoSource): MemoCard {
  const id = 'memo-' + memoSeq++
  if (source === 'resona') {
    registerPlacement(id, 'user', 'user', activeAgentTurn())
    markJustKept(id)
  } else {
    registerPlacement(id, 'center', 'user', turnCounter.value)
  }
  const all = [...memoCards.value, { id, text, title: memoTitle(text), collapsed: false, source, createdAt: Date.now() }]
  for (const gone of all.slice(0, Math.max(0, all.length - MEMO_MAX))) {
    dropPlacement(gone.id)
  }
  memoCards.value = all.slice(-MEMO_MAX)
  saveBoardNow()
  return memoCards.value.find(m => m.id === id)!
}

function liftToMemo(content: string) {
  const text = stripPlans(content)
  if (!text) return
  layMemo(text, 'resona')
}

function addNote() {
  heldItemId.value = null
  const { id } = layMemo('', 'mine')
  void nextTick(() => {
    stageShellEl.value?.querySelector<HTMLTextAreaElement>(`[data-note="${id}"]`)?.focus({ preventScroll: true })
  })
}

function onNoteInput(m: MemoCard, e: Event) {
  m.text = (e.target as HTMLTextAreaElement).value
  m.title = memoTitle(m.text)
}

function dismissMemo(id: string) {
  memoCards.value = memoCards.value.filter(mc => mc.id !== id)
  dropPlacement(id)
  saveBoardNow()
}

// ---------- Derived zone views (guaranteeing 0 redundancy across the 3 columns) ----------
const centerMediaBoxes = computed(() => mediaBoxes.value.filter(b => zoneOf(b.id) === 'center'))
const centerMemoCards = computed(() => memoCards.value.filter(m => zoneOf(m.id) === 'center'))
const centerCompositionBoxes = computed(() => compositionBoxes.value.filter(c => zoneOf(c.id) === 'center'))
const centerEntityCards = computed(() => entityCards.value.filter(c => zoneOf(c.id) === 'center'))
const centerGraphBoxes = computed(() => graphBoxes.value.filter(g => zoneOf(g.id) === 'center'))
const centerPlanCards = computed(() => planCards.value.filter(p => zoneOf(p.id) === 'center'))
const centerInquiryCards = computed(() => inquiryCards.value.filter(q => zoneOf(q.id) === 'center'))

const centerStageOrderWeights = computed<Array<'normal' | 'wide'>>(() => {
  const out: Array<'normal' | 'wide'> = []
  if (showStageDropSlot.value) out.push('normal')
  for (let i = 0; i < centerMediaBoxes.value.length; i++) out.push('normal')
  for (let i = 0; i < centerMemoCards.value.length; i++) out.push('normal')
  for (let i = 0; i < centerCompositionBoxes.value.length; i++) out.push('normal')
  for (let i = 0; i < centerEntityCards.value.length; i++) out.push('normal')
  for (let i = 0; i < centerGraphBoxes.value.length; i++) out.push('wide')
  for (let i = 0; i < centerPlanCards.value.length; i++) out.push('wide')
  for (let i = 0; i < centerInquiryCards.value.length; i++) out.push('wide')
  return out
})

const isStageEmpty = computed(() =>
  centerMediaBoxes.value.length +
  centerMemoCards.value.length +
  centerCompositionBoxes.value.length +
  centerEntityCards.value.length +
  centerGraphBoxes.value.length +
  centerPlanCards.value.length +
  centerInquiryCards.value.length === 0,
)

const stageDeckClass = computed(() => {
  const weights = centerStageOrderWeights.value
  if (weights.length <= 1) {
    return weights[0] === 'wide' ? 'one-wide' : 'one-card'
  }
  if (weights.length === 2) {
    if (weights[0] === 'normal' && weights[1] === 'wide') return 'two-right-wide'
    if (weights[0] === 'wide' && weights[1] === 'normal') return 'two-left-wide'
    return 'two-equal'
  }
  return 'multi-items'
})

type HeldStageEntry =
  | { id: string; zone: ShelfZone; kind: 'plan'; item: PlanCard }
  | { id: string; zone: ShelfZone; kind: 'inquiry'; item: InquiryCard }
  | { id: string; zone: ShelfZone; kind: 'entity'; item: EntityCard }
  | { id: string; zone: ShelfZone; kind: 'memo'; item: MemoCard }
  | { id: string; zone: ShelfZone; kind: 'graph'; item: GraphRunBox }
  | { id: string; zone: ShelfZone; kind: 'composition'; item: CompositionBox }

const heldItem = computed<HeldStageEntry | null>(() => {
  const id = heldItemId.value
  if (!id) return null
  const zone = zoneOf(id)
  const plan = planCards.value.find(p => p.id === id)
  if (plan) return { id, zone, kind: 'plan', item: plan }
  const inquiry = inquiryCards.value.find(q => q.id === id)
  if (inquiry) return { id, zone, kind: 'inquiry', item: inquiry }
  const ent = entityCards.value.find(e => e.id === id)
  if (ent) return { id, zone, kind: 'entity', item: ent }
  const memo = memoCards.value.find(m => m.id === id)
  if (memo) return { id, zone, kind: 'memo', item: memo }
  const graph = graphBoxes.value.find(g => g.id === id)
  if (graph) return { id, zone, kind: 'graph', item: graph }
  const comp = compositionBoxes.value.find(c => c.id === id)
  if (comp) return { id, zone, kind: 'composition', item: comp }
  return null
})

const heldDocId = computed<string | null>(() => {
  const h = heldItem.value
  if (!h || h.kind !== 'entity' || h.item.kind !== 'document') return null
  return h.item.key.startsWith('doc:') ? h.item.key.slice(4) : null
})

const heldEntityDossier = computed<LibraryDossierView | null>(() => {
  const docId = heldDocId.value
  return docId ? (libraryDossiers[docId] ?? null) : null
})

const heldEntityLoadingDossier = computed<boolean>(() => {
  const docId = heldDocId.value
  return !!docId && loadingDossierIds.has(docId)
})

const heldEntityBackDetail = computed<string>(() => {
  const h = heldItem.value
  if (!h || h.kind !== 'entity') return ''
  const raw = h.item.detail || ''
  const dos = heldEntityDossier.value
  // Upgrade legacy 700-char truncated localStorage excerpts when the full dossier is available
  if (dos && raw.endsWith('…')) {
    const prefix = raw.slice(0, -1).replace(/\s+/g, ' ').trim().slice(0, 96)
    if (prefix.length >= 24) {
      const matchSec = dos.sections.find(sec => sec.body.replace(/\s+/g, ' ').includes(prefix))
      if (matchSec) return matchSec.body
    }
    if (dos.profile) return dos.profile
  }
  return raw
})

const heldEntityBackFacts = computed<string[]>(() => {
  const h = heldItem.value
  if (!h || h.kind !== 'entity') return []
  const out = [...h.item.facts]
  const dos = heldEntityDossier.value
  if (dos) {
    if (dos.quelle && !out.some(f => f.includes(dos.quelle) || dos.quelle.includes(f))) {
      out.push(dos.quelle)
    }
    if (dos.url && !out.some(f => f.includes(dos.url))) {
      out.push(dos.url)
    }
  }
  return out
})

watch([heldDocId, () => locale.value], ([docId, lang]) => {
  if (docId) void ensureLibraryDossier(docId, lang)
}, { immediate: true })

watch(heldItem, (val) => {
  if (!val && heldItemId.value !== null) heldItemId.value = null
})

// ---------- Courtesy translation into active platform language (Karten-Fokus) ----------
const courtesyLangLabel = computed<string>(() => {
  const code = String(locale.value || 'de').toLowerCase()
  return SUPPORTED_LANGUAGES.find(l => l.code === code)?.label || code
})

const courtesyProseDir = computed<'ltr' | 'rtl'>(() =>
  getLanguageDir(String(locale.value || 'de').toLowerCase())
)

const STOPWORDS_BY_LANG: Record<string, ReadonlySet<string>> = {
  de: new Set(['der', 'die', 'das', 'und', 'nicht', 'für', 'mit', 'auf', 'im', 'den', 'des', 'dem', 'ein', 'eine', 'werden', 'wird', 'sich', 'oder', 'durch', 'als']),
  en: new Set(['the', 'and', 'with', 'for', 'from', 'this', 'that', 'which', 'their', 'into', 'are', 'was', 'were', 'through', 'between', 'within', 'about']),
  fr: new Set(['les', 'des', 'une', 'dans', 'pour', 'avec', 'sur', 'pas', 'plus', 'comme', 'cette', 'aux', 'sont', 'par', 'leur']),
  es: new Set(['los', 'las', 'una', 'para', 'con', 'por', 'del', 'como', 'más', 'pero', 'sus', 'sobre', 'entre', 'esta', 'son']),
  tr: new Set(['bir', 'için', 'ile', 'olarak', 'daha', 'gibi', 'olan', 'bu', 'veya', 'ancak', 'üzerine', 'arasında']),
}

function textLooksForeignToLocale(sample: string, targetLocale: string): boolean {
  const clean = (sample || '').replace(/https?:\/\/\S+/g, ' ').trim()
  if (clean.length < 18) return false
  const target = targetLocale.toLowerCase()
  const letters = clean.match(/\p{L}/gu) || []
  if (letters.length < 12) return false

  const scriptRatio = (re: RegExp) => (clean.match(re) || []).length / letters.length
  if (target === 'ar') return scriptRatio(/[\u0600-\u06FF]/g) < 0.25
  if (target === 'he') return scriptRatio(/[\u0590-\u05FF]/g) < 0.25
  if (target === 'bg' || target === 'uk') return scriptRatio(/[\u0400-\u04FF]/g) < 0.25
  if (target === 'ko') return scriptRatio(/[\uAC00-\uD7AF]/g) < 0.2
  if (target === 'zh-hant') return scriptRatio(/[\u4E00-\u9FFF]/g) < 0.15

  // If the text itself is predominantly in a non-Latin script while target is Latin
  if (scriptRatio(/[\u0400-\u04FF\u0600-\u06FF\u0590-\u05FF\uAC00-\uD7AF\u4E00-\u9FFF]/g) > 0.3) {
    return true
  }

  const words = (clean.toLowerCase().match(/\p{L}{2,}/gu) || []).slice(0, 240)
  if (words.length < 4) return false

  let targetHits = 0
  let bestOtherHits = 0
  for (const [code, set] of Object.entries(STOPWORDS_BY_LANG)) {
    let hits = 0
    for (const w of words) {
      if (set.has(w)) hits++
    }
    if (code === target) targetHits = hits
    else if (hits > bestOtherHits) bestOtherHits = hits
  }
  if (targetHits >= 2 && targetHits >= bestOtherHits) return false
  if (targetHits >= 1 && bestOtherHits === 0) return false
  return bestOtherHits >= 2 && bestOtherHits > targetHits
}

function sessionItemFingerprint(h: HeldStageEntry): string {
  if (h.kind === 'plan') {
    return `${h.item.title}|${h.item.purpose}|${h.item.steps.join('\x1f')}|${h.item.extra.join('\x1f')}`
  }
  if (h.kind === 'memo') return h.item.text
  if (h.kind === 'entity') return `${h.item.name}|${h.item.profile || ''}|${h.item.detail || ''}`
  return ''
}

const heldTargetLang = computed(() => String(locale.value || 'de').trim().toLowerCase())

const heldCourtesyKey = computed<string>(() => {
  const h = heldItem.value
  return h ? `${h.id}:${heldTargetLang.value}` : ''
})

const heldCanCourtesyTranslate = computed<boolean>(() => {
  const h = heldItem.value
  if (!h) return false
  const lang = heldTargetLang.value
  if (h.kind === 'entity') {
    if (h.item.kind === 'page') return false
    if (h.item.kind === 'document') {
      const dos = heldEntityDossier.value
      if (dos) {
        const sl = (dos.summary_lang || '').trim().toLowerCase()
        if (sl) return sl !== lang
        return textLooksForeignToLocale(`${dos.title}\n${dos.profile}`, lang)
      }
      if (heldEntityLoadingDossier.value) return false
      return textLooksForeignToLocale(`${h.item.name}\n${h.item.profile || ''}\n${h.item.detail || ''}`, lang)
    }
    if (h.item.kind === 'scenario') {
      return lang !== 'en' && !!(h.item.detail || '').trim()
    }
    return textLooksForeignToLocale(`${h.item.name}\n${h.item.detail || ''}`, lang)
  }
  if (h.kind === 'plan') {
    const sample = [h.item.title, h.item.purpose, ...h.item.steps, ...h.item.extra].join('\n')
    return textLooksForeignToLocale(sample, lang)
  }
  if (h.kind === 'memo') {
    return textLooksForeignToLocale(h.item.text, lang)
  }
  return false
})

const heldCourtesyTranslating = computed<boolean>(() => {
  const key = heldCourtesyKey.value
  return !!key && courtesyLoadingKeys.has(key)
})

const heldCourtesyError = computed<string>(() => {
  const key = heldCourtesyKey.value
  return key ? (courtesyErrors[key] || '') : ''
})

const heldCourtesyDossierTranslation = computed<LibraryDossierTranslationView | null>(() => {
  const docId = heldDocId.value
  if (!docId) return null
  return dossierTranslations[`${docId}:${heldTargetLang.value}`] ?? null
})

const heldSessionCourtesy = computed<SessionCourtesyTranslation | null>(() => {
  const h = heldItem.value
  if (!h) return null
  const key = `${h.id}:${heldTargetLang.value}:${sessionItemFingerprint(h)}`
  return sessionCourtesyTranslations[key] ?? null
})

const heldCourtesyActive = computed<boolean>(() => {
  const h = heldItem.value
  if (!h) return false
  const lang = heldTargetLang.value
  if (courtesyActiveLangByItem[h.id] !== lang) return false
  if (h.kind === 'entity' && h.item.kind === 'document' && heldEntityDossier.value) {
    return !!heldCourtesyDossierTranslation.value
  }
  if (h.kind === 'entity' && h.item.kind === 'scenario' && h.item.source?.scenario) {
    return !!scenarioTranslations[`${h.item.source.scenario}:${lang}`] || !!heldSessionCourtesy.value
  }
  return !!heldSessionCourtesy.value
})

const heldCourtesyEntityTextTranslation = computed<{ title?: string; profile?: string; excerpt?: string } | null>(() => {
  const h = heldItem.value
  if (!h || h.kind !== 'entity') return null
  const lang = heldTargetLang.value
  if (h.item.kind === 'scenario' && h.item.source?.scenario) {
    const st = scenarioTranslations[`${h.item.source.scenario}:${lang}`]
    if (st) return { title: st.title, excerpt: st.detail }
  }
  const sess = heldSessionCourtesy.value
  if (sess) return { title: sess.title, profile: sess.profile, excerpt: sess.excerpt }
  return null
})

function matchDossierPassageTranslation(
  rawDetail: string,
  dos: LibraryDossierView,
  trDos: LibraryDossierTranslationView,
): string {
  const norm = (s: string) => s.replace(/\s+/g, ' ').trim()
  const rawNorm = norm(rawDetail)
  if (!rawNorm) return ''
  if (dos.profile && norm(dos.profile) === rawNorm) return trDos.profile

  for (let i = 0; i < dos.sections.length && i < trDos.sections.length; i++) {
    const secBodyNorm = norm(dos.sections[i]!.body)
    if (secBodyNorm && (secBodyNorm === rawNorm || (rawNorm.length >= 48 && secBodyNorm.includes(rawNorm.slice(0, 96))))) {
      if (rawNorm.length <= secBodyNorm.length + 24) {
        return trDos.sections[i]!.body
      }
    }
  }

  // Multi-section merged readings: check which sections appear in order inside rawDetail
  const matchedTrBodies: string[] = []
  for (let i = 0; i < dos.sections.length && i < trDos.sections.length; i++) {
    const probe = norm(dos.sections[i]!.body).slice(0, 80)
    if (probe.length >= 24 && rawNorm.includes(probe)) {
      matchedTrBodies.push(trDos.sections[i]!.body)
    }
  }
  if (matchedTrBodies.length > 0) return matchedTrBodies.join('\n\n')
  return ''
}

const heldEntityTranslatedBackDetail = computed<string>(() => {
  const h = heldItem.value
  if (!h || h.kind !== 'entity' || !heldCourtesyActive.value) return ''
  const lang = heldTargetLang.value
  if (h.item.kind === 'document') {
    const dos = heldEntityDossier.value
    const trDos = heldCourtesyDossierTranslation.value
    if (dos && trDos) {
      const matched = matchDossierPassageTranslation(heldEntityBackDetail.value, dos, trDos)
      if (matched) return matched
    }
  }
  if (h.item.kind === 'scenario' && h.item.source?.scenario) {
    const st = scenarioTranslations[`${h.item.source.scenario}:${lang}`]
    if (st?.detail) return st.detail
  }
  return heldSessionCourtesy.value?.backDetail || heldSessionCourtesy.value?.excerpt || ''
})

const heldDisplayedPlan = computed<PlanCard | null>(() => {
  const h = heldItem.value
  if (!h || h.kind !== 'plan') return null
  if (!heldCourtesyActive.value || !heldSessionCourtesy.value) return h.item
  const tr = heldSessionCourtesy.value
  return {
    ...h.item,
    title: tr.title || h.item.title,
    purpose: tr.purpose ?? h.item.purpose,
    steps: tr.steps && tr.steps.length === h.item.steps.length ? tr.steps : h.item.steps,
    extra: tr.extra && tr.extra.length === h.item.extra.length ? tr.extra : h.item.extra,
  }
})

const heldDisplayedMemoText = computed<string>(() => {
  const h = heldItem.value
  if (!h || h.kind !== 'memo') return ''
  if (heldCourtesyActive.value && heldSessionCourtesy.value?.text) {
    return heldSessionCourtesy.value.text
  }
  return h.item.text
})

async function translateStringsViaPipeline(texts: string[], lang: string): Promise<{ ok: true; out: string[] } | { ok: false; error: string }> {
  const { postStreamedRun } = await import('@/services/directRun')
  const nonEmptyIdx: number[] = []
  const payloadTexts: string[] = []
  for (let i = 0; i < texts.length; i++) {
    if ((texts[i] || '').trim()) {
      nonEmptyIdx.push(i)
      payloadTexts.push(texts[i]!)
    }
  }
  if (!payloadTexts.length) return { ok: true, out: [...texts] }

  const out = [...texts]
  // Translate single multiline blocks via `text` so paragraph/list line breaks stay intact
  for (let k = 0; k < payloadTexts.length; k++) {
    const orig = payloadTexts[k]!
    const res = await postStreamedRun(
      '/api/schema/pipeline/translate',
      { text: orig, target_language: lang },
      { baseUrl: apiBase(), validateStatus: () => true },
    )
    const refused = res.status === 403 ? safetyBlockOf(res.data) : null
    if (refused) {
      safetyStore.reportBlock(refused)
      return { ok: false, error: '' }
    }
    if (res.status < 400 && res.data?.status === 'success' && typeof res.data.translated_text === 'string') {
      out[nonEmptyIdx[k]!] = res.data.translated_text
    } else {
      return { ok: false, error: String(res.data?.error || t('resona.courtesyTranslationFailed')) }
    }
  }
  return { ok: true, out }
}

async function toggleHeldCourtesyTranslation() {
  const h = heldItem.value
  if (!h) return
  const lang = heldTargetLang.value
  const loadKey = `${h.id}:${lang}`
  if (courtesyLoadingKeys.has(loadKey)) return

  if (heldCourtesyActive.value) {
    delete courtesyActiveLangByItem[h.id]
    delete courtesyErrors[loadKey]
    return
  }

  delete courtesyErrors[loadKey]

  // Instant switch when already loaded from the library or translated in this session
  if (h.kind === 'entity' && h.item.kind === 'document' && heldEntityDossier.value) {
    const docId = heldEntityDossier.value.doc_id
    if (dossierTranslations[`${docId}:${lang}`]) {
      courtesyActiveLangByItem[h.id] = lang
      return
    }
    courtesyLoadingKeys.add(loadKey)
    try {
      const { postStreamedRun } = await import('@/services/directRun')
      const res = await postStreamedRun(
        `/api/resona/library/${encodeURIComponent(docId)}/translate`,
        { target_language: lang },
        { baseUrl: apiBase(), validateStatus: () => true },
      )
      const refused = res.status === 403 ? safetyBlockOf(res.data) : null
      if (refused) {
        safetyStore.reportBlock(refused)
        return
      }
      if (res.status === 200 && res.data?.status === 'success' && res.data.translation) {
        const tr = res.data.translation as LibraryDossierTranslationView
        dossierTranslations[`${docId}:${lang}`] = tr
        const dos = libraryDossiers[docId]
        if (dos) {
          const avail = new Set(dos.available_translations || [])
          avail.add(lang)
          libraryDossiers[docId] = { ...dos, available_translations: [...avail] }
        }
        // If back-face passage was not covered by dossier sections, translate it once in memory
        if (heldEntityBackDetail.value && dos && !matchDossierPassageTranslation(heldEntityBackDetail.value, dos, tr)) {
          const backRes = await translateStringsViaPipeline([heldEntityBackDetail.value], lang)
          if (backRes.ok) {
            sessionCourtesyTranslations[`${h.id}:${lang}:${sessionItemFingerprint(h)}`] = { backDetail: backRes.out[0] }
          }
        }
        courtesyActiveLangByItem[h.id] = lang
        return
      }
      // Graceful fallback if the running backend has not yet reloaded onto the library route
      if (res.status === 404 && heldEntityDossier.value) {
        const dos = heldEntityDossier.value
        const allInputs = [
          dos.title,
          dos.profile,
          ...dos.sections.flatMap(s => [s.heading, s.body]),
          ...dos.glossary.map(g => `${g.term} — ${g.definition}`),
        ]
        const fb = await translateStringsViaPipeline(allInputs, lang)
        if (!fb.ok) {
          if (fb.error) courtesyErrors[loadKey] = fb.error
          return
        }
        let c = 0
        const trTitle = fb.out[c++] || dos.title
        const trProfile = fb.out[c++] || dos.profile
        const trSections = dos.sections.map(() => ({
          heading: fb.out[c++] || '',
          body: fb.out[c++] || '',
        }))
        const trGlossary = dos.glossary.map(origG => {
          const line = fb.out[c++] || ''
          const sep = line.indexOf(' — ')
          return sep > 0
            ? { term: line.slice(0, sep).trim(), definition: line.slice(sep + 3).trim() }
            : { term: origG.term, definition: line.trim() || origG.definition }
        })
        dossierTranslations[`${docId}:${lang}`] = {
          lang,
          title: trTitle,
          profile: trProfile,
          sections: trSections,
          glossary: trGlossary,
        }
        courtesyActiveLangByItem[h.id] = lang
        return
      }
      courtesyErrors[loadKey] = String(res.data?.error || t('resona.courtesyTranslationFailed'))
    } catch {
      courtesyErrors[loadKey] = t('resona.courtesyTranslationFailed')
    } finally {
      courtesyLoadingKeys.delete(loadKey)
    }
    return
  }

  if (h.kind === 'entity' && h.item.kind === 'scenario' && h.item.source?.scenario) {
    const scenId = h.item.source.scenario
    if (scenarioTranslations[`${scenId}:${lang}`]) {
      courtesyActiveLangByItem[h.id] = lang
      return
    }
    courtesyLoadingKeys.add(loadKey)
    try {
      const { postStreamedRun } = await import('@/services/directRun')
      const res = await postStreamedRun(
        '/api/resona/scenario/translate',
        { scenario: scenId, target_language: lang },
        { baseUrl: apiBase(), validateStatus: () => true },
      )
      const refused = res.status === 403 ? safetyBlockOf(res.data) : null
      if (refused) {
        safetyStore.reportBlock(refused)
        return
      }
      if (res.status === 200 && res.data?.status === 'success' && res.data.translation) {
        scenarioTranslations[`${scenId}:${lang}`] = {
          title: String(res.data.translation.title || h.item.name),
          detail: String(res.data.translation.detail || h.item.detail),
        }
        courtesyActiveLangByItem[h.id] = lang
        return
      }
      if (res.status === 404) {
        const fb = await translateStringsViaPipeline([h.item.name, h.item.detail], lang)
        if (fb.ok) {
          scenarioTranslations[`${scenId}:${lang}`] = { title: fb.out[0] || h.item.name, detail: fb.out[1] || h.item.detail }
          courtesyActiveLangByItem[h.id] = lang
          return
        }
        if (fb.error) courtesyErrors[loadKey] = fb.error
        return
      }
      courtesyErrors[loadKey] = String(res.data?.error || t('resona.courtesyTranslationFailed'))
    } catch {
      courtesyErrors[loadKey] = t('resona.courtesyTranslationFailed')
    } finally {
      courtesyLoadingKeys.delete(loadKey)
    }
    return
  }

  // Session-scoped courtesy translation (plan, memo, note/apparatus, or fallback document without dossier)
  const sessKey = `${h.id}:${lang}:${sessionItemFingerprint(h)}`
  if (sessionCourtesyTranslations[sessKey]) {
    courtesyActiveLangByItem[h.id] = lang
    return
  }
  courtesyLoadingKeys.add(loadKey)
  try {
    if (h.kind === 'plan') {
      const inputs = [h.item.title || '', h.item.purpose || '', ...h.item.steps, ...h.item.extra]
      const tr = await translateStringsViaPipeline(inputs, lang)
      if (!tr.ok) {
        if (tr.error) courtesyErrors[loadKey] = tr.error
        return
      }
      const stepEnd = 2 + h.item.steps.length
      sessionCourtesyTranslations[sessKey] = {
        title: tr.out[0] || h.item.title || undefined,
        purpose: tr.out[1] || h.item.purpose || undefined,
        steps: tr.out.slice(2, stepEnd),
        extra: tr.out.slice(stepEnd),
      }
      courtesyActiveLangByItem[h.id] = lang
      return
    }
    if (h.kind === 'memo') {
      const tr = await translateStringsViaPipeline([h.item.text], lang)
      if (!tr.ok) {
        if (tr.error) courtesyErrors[loadKey] = tr.error
        return
      }
      sessionCourtesyTranslations[sessKey] = { text: tr.out[0] || h.item.text }
      courtesyActiveLangByItem[h.id] = lang
      return
    }
    if (h.kind === 'entity') {
      const tr = await translateStringsViaPipeline([h.item.name, h.item.profile || '', h.item.detail || ''], lang)
      if (!tr.ok) {
        if (tr.error) courtesyErrors[loadKey] = tr.error
        return
      }
      sessionCourtesyTranslations[sessKey] = {
        title: tr.out[0] || h.item.name,
        profile: tr.out[1] || '',
        excerpt: tr.out[2] || '',
        backDetail: tr.out[2] || '',
      }
      courtesyActiveLangByItem[h.id] = lang
    }
  } catch {
    courtesyErrors[loadKey] = t('resona.courtesyTranslationFailed')
  } finally {
    courtesyLoadingKeys.delete(loadKey)
  }
}

type UserShelfEntry =
  | { id: string; kind: 'media'; item: MediaBox }
  | { id: string; kind: 'graph'; item: GraphRunBox }
  | { id: string; kind: 'composition'; item: CompositionBox }
  | { id: string; kind: 'plan'; item: PlanCard }
  | { id: string; kind: 'inquiry'; item: InquiryCard }
  | { id: string; kind: 'entity'; item: EntityCard }
  | { id: string; kind: 'memo'; item: MemoCard }

const userShelfEntries = computed<UserShelfEntry[]>(() => {
  const byId = new Map<string, UserShelfEntry>()
  for (const b of mediaBoxes.value) if (zoneOf(b.id) === 'user') byId.set(b.id, { id: b.id, kind: 'media', item: b })
  for (const g of graphBoxes.value) if (zoneOf(g.id) === 'user') byId.set(g.id, { id: g.id, kind: 'graph', item: g })
  for (const c of compositionBoxes.value) if (zoneOf(c.id) === 'user') byId.set(c.id, { id: c.id, kind: 'composition', item: c })
  for (const p of planCards.value) if (zoneOf(p.id) === 'user') byId.set(p.id, { id: p.id, kind: 'plan', item: p })
  for (const q of inquiryCards.value) if (zoneOf(q.id) === 'user') byId.set(q.id, { id: q.id, kind: 'inquiry', item: q })
  for (const e of entityCards.value) if (zoneOf(e.id) === 'user') byId.set(e.id, { id: e.id, kind: 'entity', item: e })
  for (const m of memoCards.value) if (zoneOf(m.id) === 'user') byId.set(m.id, { id: m.id, kind: 'memo', item: m })

  const ordered: UserShelfEntry[] = []
  for (const id of keptOrder.value) {
    const found = byId.get(id)
    if (found) {
      ordered.push(found)
      byId.delete(id)
    }
  }
  for (const rest of byId.values()) ordered.push(rest)
  return ordered
})

interface AgentShelfRow {
  id: string
  title: string
  cite: string
  detail: string
  tooltip: string
  dotClass: string
  turn: number
  isCurrentTurn: boolean
}
interface AgentShelfGroup {
  key: 'literature' | 'plans' | 'workflows' | 'artifacts'
  label: string
  rows: AgentShelfRow[]
}

const agentShelfGroups = computed<AgentShelfGroup[]>(() => {
  const lit: AgentShelfRow[] = []
  const plans: AgentShelfRow[] = []
  const workflows: AgentShelfRow[] = []
  const artifacts: AgentShelfRow[] = []
  const nowTurn = turnCounter.value

  for (const c of entityCards.value) {
    if (zoneOf(c.id) !== 'agent') continue
    const turn = placements[c.id]?.turn ?? 1
    const rawCite = entityCite(c)
    const cite = c.kind === 'document'
      ? formatShortCite(rawCite)
      : c.kind === 'scenario'
        ? (c.facts[0] || t('resonaEntityCard.scenario'))
        : c.kind === 'page'
          ? (c.facts[0]?.replace(/^https?:\/\/(?:www\.)?/i, '').split('/')[0] || t('resonaEntityCard.page'))
          : entityKindLabel(c.kind)
    const sourceLine = c.source ? t('resonaEntityCard.scenarioSource', c.source) : ''
    const detail = [c.detail, sourceLine || (!rawCite && c.facts[0] ? c.facts[0] : '')].filter(Boolean).join('\n\n')
    const tip = [cite, c.name, c.detail].filter(Boolean).join(' — ')
    const isCurrentTurn = nowTurn > 0 && turn === nowTurn
    if (c.kind === 'apparatus') {
      workflows.push({ id: c.id, title: c.name, cite, detail, tooltip: tip, dotClass: 'wf', turn, isCurrentTurn })
    } else if (c.kind === 'note') {
      const noteLabel = entityDisplayName(c)
      plans.push({
        id: c.id,
        title: c.detail || noteLabel,
        cite: noteLabel,
        detail: c.detail,
        tooltip: [noteLabel, c.detail].filter(Boolean).join(' — '),
        dotClass: 'plan',
        turn,
        isCurrentTurn,
      })
    } else {
      lit.push({ id: c.id, title: c.name, cite, detail, tooltip: tip, dotClass: 'lit', turn, isCurrentTurn })
    }
  }
  for (const p of planCards.value) {
    if (zoneOf(p.id) !== 'agent') continue
    const turn = placements[p.id]?.turn ?? 1
    const title = p.title || t('resona.planLabel')
    const detail = [p.purpose, ...p.steps.map((s, i) => `${i + 1}. ${s}`)].filter(Boolean).join('\n')
    const tip = [title, p.purpose, ...p.steps.map((s, i) => `${i + 1}. ${s}`)].filter(Boolean).join(' · ')
    plans.push({ id: p.id, title, cite: t('resona.planLabel'), detail, tooltip: tip, dotClass: 'plan', turn, isCurrentTurn: nowTurn > 0 && turn === nowTurn })
  }
  for (const q of inquiryCards.value) {
    if (zoneOf(q.id) !== 'agent') continue
    const turn = placements[q.id]?.turn ?? 1
    const title = q.title || t('resona.inquiryLabel')
    const fields = [q.observation, q.question, q.design, q.format].filter(Boolean)
    const detail = fields.join('\n')
    const tip = [title, ...fields].filter(Boolean).join(' · ')
    plans.push({ id: q.id, title, cite: t('resona.inquiryLabel'), detail, tooltip: tip, dotClass: 'inquiry', turn, isCurrentTurn: nowTurn > 0 && turn === nowTurn })
  }
  for (const g of graphBoxes.value) {
    if (zoneOf(g.id) !== 'agent') continue
    const turn = placements[g.id]?.turn ?? 1
    const detail = [g.motivation, g.summary].filter(Boolean).join('\n')
    workflows.push({ id: g.id, title: g.title, cite: t('resonaEntityCard.apparatus'), detail, tooltip: [g.title, g.summary].filter(Boolean).join(' — '), dotClass: 'wf', turn, isCurrentTurn: nowTurn > 0 && turn === nowTurn })
  }
  for (const b of mediaBoxes.value) {
    if (zoneOf(b.id) !== 'agent') continue
    const turn = placements[b.id]?.turn ?? 1
    const title = b.motivation || b.prompt || b.mediaType
    artifacts.push({ id: b.id, title, cite: b.mediaType, detail: b.prompt || '', tooltip: title, dotClass: 'art', turn, isCurrentTurn: nowTurn > 0 && turn === nowTurn })
  }
  for (const c of compositionBoxes.value) {
    if (zoneOf(c.id) !== 'agent') continue
    const turn = placements[c.id]?.turn ?? 1
    const title = c.motivation || c.operation
    const detail = c.composedFrom.map(s => `${s.role}: ${s.run_id}`).join(' · ')
    artifacts.push({ id: c.id, title, cite: c.operation, detail, tooltip: title, dotClass: 'art', turn, isCurrentTurn: nowTurn > 0 && turn === nowTurn })
  }

  const byNewestTurn = (a: AgentShelfRow, b: AgentShelfRow) => b.turn - a.turn
  lit.sort(byNewestTurn)
  plans.sort(byNewestTurn)
  workflows.sort(byNewestTurn)
  artifacts.sort(byNewestTurn)

  const groups: AgentShelfGroup[] = []
  if (lit.length) groups.push({ key: 'literature', label: t('resona.shelfGroupLiterature'), rows: lit })
  if (plans.length) groups.push({ key: 'plans', label: t('resona.shelfGroupPlans'), rows: plans })
  if (workflows.length) groups.push({ key: 'workflows', label: t('resona.shelfGroupWorkflows'), rows: workflows })
  if (artifacts.length) groups.push({ key: 'artifacts', label: t('resona.shelfGroupArtifacts'), rows: artifacts })
  return groups
})

/** Sweep unkept agent objects from the previous turn off the center stage into Agent-Regal. */
function sweepUnkeptAgentItemsForNewTurn(nextTurn: number) {
  for (const [, pl] of Object.entries(placements)) {
    if (pl.zone !== 'center' || pl.origin !== 'agent') continue
    if (pl.recalledForNextTurn) {
      pl.recalledForNextTurn = false
      pl.turn = nextTurn
      continue
    }
    pl.zone = 'agent'
    pl.recalled = false
  }
}

function toggleMemoFold(m: MemoCard) { m.collapsed = !m.collapsed }

// ---------- Brought material -> chat perception (grant 2026-07-17) ----------
// Compact directory of what the group placed on the board, sent as
// context.brought_items with every Resona chat call — ids + capped text
// excerpts only, never paths or file contents. The server re-validates
// everything; this builder only selects and shapes. Brought images are
// auto-perceived server-side (a short caption inline), with view_favorite /
// view_upload for the full look.

// Anti-abuse ceiling on the untrusted brought-items payload — NOT a perception
// limit; a real board never approaches it. Kept in sync with the server
// (chat_routes.RESONA_BROUGHT_MAX).
const BROUGHT_ITEMS_MAX = 64
// Mirrors the server cap (chat_routes.RESONA_BROUGHT_EXCERPT_MAX) — keep in sync.
const BROUGHT_EXCERPT_MAX = 200

interface BroughtItem {
  kind: 'favorite' | 'upload' | 'text'
  media_type?: string
  run_id?: string
  upload_id?: string
  excerpt?: string
}

function buildBroughtItems(): BroughtItem[] {
  const items: BroughtItem[] = []
  // Only brought material currently standing on the center table enters active turn context.
  const broughtBoxes = mediaBoxes.value.filter(b => b.brought && zoneOf(b.id) === 'center')
  for (let i = broughtBoxes.length - 1; i >= 0; i--) {
    const box = broughtBoxes[i]
    if (!box) continue
    if (box.runId) {
      items.push({ kind: 'favorite', media_type: box.mediaType, run_id: box.runId })
      continue
    }
    const uploadId = box.outputUrl?.match(/\/api\/media\/uploads\/([^/?#]+)$/)?.[1]
    if (uploadId) items.push({ kind: 'upload', media_type: box.mediaType, upload_id: uploadId })
  }
  const broughtMemos = memoCards.value.filter(
    mc => (mc.source === 'brought' || mc.source === 'mine') && zoneOf(mc.id) === 'center',
  )
  for (let i = broughtMemos.length - 1; i >= 0; i--) {
    const excerpt = (broughtMemos[i]?.text ?? '').trim().replace(/\s+/g, ' ')
    if (excerpt) items.push({ kind: 'text', excerpt: excerpt.slice(0, BROUGHT_EXCERPT_MAX) })
  }
  return items.slice(0, BROUGHT_ITEMS_MAX)
}

interface RecalledItem {
  kind: string
  title: string
  summary?: string
  /** The run of a medium, by which it can be opened and worked on. */
  run_id?: string
}

/** Items explicitly pulled from Agent-Regal onto the center table (direct moves to Eigenes Regal excluded). */
function buildRecalledItems(): RecalledItem[] {
  const out: RecalledItem[] = []
  for (const e of entityCards.value) {
    if (zoneOf(e.id) === 'center' && placements[e.id]?.recalled) {
      const summary = [entityCite(e), e.detail].filter(Boolean).join(' — ').slice(0, 260)
      out.push({ kind: e.kind || 'document', title: e.name, summary })
    }
  }
  for (const p of planCards.value) {
    if (zoneOf(p.id) === 'center' && placements[p.id]?.recalled) {
      const summary = [p.purpose, ...p.steps].filter(Boolean).join(' · ').slice(0, 260)
      out.push({ kind: 'plan', title: p.title || t('resona.planLabel'), summary })
    }
  }
  for (const q of inquiryCards.value) {
    if (zoneOf(q.id) === 'center' && placements[q.id]?.recalled) {
      const summary = [q.observation, q.question, q.design, q.format].filter(Boolean).join(' · ').slice(0, 260)
      out.push({ kind: 'inquiry', title: q.title || t('resona.inquiryLabel'), summary })
    }
  }
  for (const g of graphBoxes.value) {
    if (zoneOf(g.id) === 'center' && placements[g.id]?.recalled) {
      out.push({ kind: 'graph', title: g.title, summary: (g.summary || '').slice(0, 260) })
    }
  }
  for (const b of mediaBoxes.value) {
    if (!b.brought && zoneOf(b.id) === 'center' && placements[b.id]?.recalled) {
      out.push({
        kind: 'media',
        title: b.motivation || b.prompt || b.mediaType,
        summary: (b.prompt || '').slice(0, 260),
        ...(b.runId ? { run_id: b.runId } : {}),
      })
    }
  }
  for (const c of compositionBoxes.value) {
    if (zoneOf(c.id) === 'center' && placements[c.id]?.recalled) {
      out.push({ kind: 'composition', title: c.operation, summary: (c.motivation || '').slice(0, 260) })
    }
  }
  return out.slice(0, 12)
}

// ---------- Chat logic ----------

/**
 * One turn, read while it is written.
 *
 * `onToken` is handed each piece as it lands, `onWithdraw` the draft the turn
 * took back on its own evidence duty. The whole payload — media intents,
 * graphs, compositions — comes back at the end exactly as it always did, so
 * everything after this call stayed as it was.
 */
async function callChat(
  message: string,
  history: Array<{ role: string; content: string }>,
  imagePath: string | null | undefined,
  broughtItems: BroughtItem[],
  recalledItems: RecalledItem[],
  onToken: (text: string) => void,
  onWithdraw: (draft: string) => void,
): Promise<any> {
  const cappedHistory = history.slice(-JOURNAL_HISTORY_CAP)
  const body = {
      message,
      history: cappedHistory,
      ...(imagePath ? { image_path: imagePath } : {}),
      context: {
        resona_mode: true,
        language: userPreferences.language,
        device_id: deviceId,
        // Whether this turn is heard as well as read: the voice switch in the
        // main menu, which lives in this browser and reaches the server only
        // with a chat request. GIVEN VOICE states it as a fact rather than guessing.
        voice_mode: speechAvailable.value ? 'both' : 'text',
        // Active course as factual context for Resona (P-R). The server
        // is authoritative: for participants it ignores this and uses the
        // session-pinned course; for educators it validates leadership.
        ...(labAuth.activeCourseId != null ? { course_id: labAuth.activeCourseId } : {}),
        ...(labAuth.activeCourseId != null && courseTogetherProfile.value === 'inquiry'
          ? { resona_situation: 'inquiry' }
          : labAuth.activeCourseId != null && courseTogetherProfile.value === 'inquiry_switchable'
            ? { resona_situation: courseTogetherMode.value }
            : {}),
        // The journal is named even while paused, and the pause is stated
        // separately: pausing stops the RECORDING (K1), it does not make the
        // conversation unknown. A record that did not know which dialog it was
        // made in could never be dropped with that dialog again.
        ...(journalId.value ? { journal_id: journalId.value } : {}),
        ...(journalPaused.value ? { journal_paused: true } : {}),
        // Perception grant 2026-07-17: compact directory of brought material
        // (ids + capped text excerpts only — never paths). Server re-validates.
        ...(broughtItems.length ? { brought_items: broughtItems } : {}),
        ...(recalledItems.length ? { recalled_items: recalledItems } : {}),
        // The pictures sent with the messages of this conversation, by their
        // upload: a later message can still refer to one of them.
        ...(sentPictures.value.length ? { sent_pictures: sentPictures.value } : {}),
      },
  }
  let done: any = null
  const run: RunOwner = {}
  chatRun.value = run
  for await (const ev of sseEvents<any>(`${apiBase()}/api/chat/stream`, body, { runOwner: run })) {
    if (ev.type === 'token') onToken(ev.text || '')
    else if (ev.type === 'discard') onToken('\u0000')  // see applyToken: the round was a tool call
    else if (ev.type === 'withdraw') onWithdraw(ev.text || '')
    // An apparatus reaches the board the moment it exists, ahead of the
    // sentence Resona writes about it. What follows can break; this cannot be
    // taken back by that.
    else if (ev.type === 'graph') { if (ev.graph) spawnGraphRun(ev.graph) }
    // An anchor for something the turn is finished with, sent when the tool
    // returns — for the same reason the apparatus goes early.
    else if (ev.type === 'entity') { spawnEntity(ev.entity) }
    else if (ev.type === 'done') done = ev
    else if (ev.type === 'error') {
      // A failed turn still hands over what it managed to build. That work is
      // finished and paid for, and losing it means having it built again.
      for (const m of ev.generated_media || []) spawnGeneration(m)
      for (const g of ev.generated_graphs || []) spawnGraphRun(g)
      for (const c of ev.generated_compositions || []) addComposition(c)
      for (const w of ev.worked_entities || []) spawnEntity(w)
      throw new ChatStreamError(ev.details || ev.error || 'chat stream error', ev.status,
        ev.safety_block)
    }
  }
  if (!done) {
    markRunInterrupted()
    throw new Error('the reply stream ended without a reply')
  }
  if (typeof done.model_used === 'string' && done.model_used) activeModel.value = done.model_used
  return done
}

async function sendMessage() {
  let text = userInput.value.trim()
  let imagePath = attachedImagePath.value
  // A picture still being judged is not a picture this turn may carry. The
  // camera closes at the shutter and the check runs on afterwards, so without
  // this the turn could go with the attachment missing or unjudged.
  if ((!text && !imagePath) || isLoading.value || isUploading.value) return
  // Speaking to her is the gesture that lets her answer be heard: the reply
  // sounds seconds from now, far outside this click, and without this the
  // browser refuses it.
  if (speechAvailable.value) primeSpeech()

  // A picture laid on the table goes with the turn once its upload and its
  // check are through (`broughtIntakePending`); the turn waits for it instead
  // of going without it. The line is held meanwhile, so nothing is sent twice.
  // What is sent is read after the wait: the attachment can be taken off
  // meanwhile.
  if (tablePicturesPending.value) {
    isLoading.value = true
    waitingForTablePictures.value = true
    let settled = false
    try {
      settled = await tablePicturesSettled()
    } finally {
      waitingForTablePictures.value = false
      isLoading.value = false
    }
    if (!settled) return
    text = userInput.value.trim()
    imagePath = attachedImagePath.value
    if ((!text && !imagePath) || isUploading.value) return
  }

  // The page's address is what stands at the door: it says what this surface is
  // before anything has happened on it. The moment somebody writes, it has been
  // read and the surface is in use — it goes, instead of standing across the
  // ground the exchange stands on.
  platformVoice.value?.clear()
  heldItemId.value = null

  draftRestoredNotice.value = ''
  const sentText = text
  const sentImagePath = imagePath
  const sentImagePreview = attachedImagePreview.value
  const prevTurnCounter = turnCounter.value
  const prevPlacementsSnap = JSON.parse(JSON.stringify(placements)) as Record<string, ItemPlacement>

  // Snapshot active center-table context BEFORE sweeping prior turn's unkept agent objects.
  const broughtItems = buildBroughtItems()
  const recalledItems = buildRecalledItems()
  const nextTurn = turnCounter.value + 1
  turnCounter.value = nextTurn
  sweepUnkeptAgentItemsForNewTurn(nextTurn)

  const sentIdx = messages.value.length
  messages.value.push({ role: 'user', content: text || (imagePath ? '🖼️' : '') })
  userInput.value = ''
  rememberSentPicture(sentImagePreview)
  removeAttachment()
  isLoading.value = true
  if (!journalId.value && !journalPaused.value) await ensureJournal()

  // The line that will carry the reply is put up EMPTY and grows: what the
  // model writes is read in the room while it is being written, instead of the
  // group waiting for a block they read slower than it arrives.
  messages.value.push({ role: 'assistant', content: '' })
  const replyIdx = messages.value.length - 1
  streamingIdx.value = replyIdx
  // What the current round has written. A round that turns out to be a tool
  // call takes its own preamble back (the NUL marker above), and the standing
  // text falls back to what the rounds before it had already said.
  let settled = ''
  let round = ''
  const applyToken = (piece: string) => {
    const line = messages.value[replyIdx]
    if (!line) return
    if (piece === '\u0000') round = ''
    else round += piece
    line.content = settled + round
  }

  try {
    const history = messages.value
      .slice(0, -2)
      .filter(m => (m.role === 'user' || m.content.trim()) && !m.refused)
      .map(m => ({ role: m.role, content: m.content }))
    const data = await callChat(text, history, imagePath, broughtItems, recalledItems, applyToken, (draft) => {
      const line = messages.value[replyIdx]
      if (!line) return
      // Struck through and left standing; the checked version starts fresh
      // underneath it.
      line.withdrawn = [...(line.withdrawn || []), draft]
      settled = ''
      round = ''
      line.content = ''
    })
    let newPlanIds: string[] = []
    const line = messages.value[replyIdx]!
    if (data?.reply) {
      // The stream is a reading pace; what the turn actually SAID is what the
      // closing payload carries — it has been through the delivery filters the
      // pieces never saw.
      line.content = data.reply
      newPlanIds = extractPlans(data.reply)
      extractInquiries(data.reply)
      extractAction(data.reply)
    } else {
      note(line, t('resona.noResponse'))
    }
    // The reply stream was cut and the turn shipped what it had. Said the same
    // way a lost connection is said — under what was already read, in the
    // room's language — so that half a sentence goes unread as a whole answer.
    if (data?.broke_off) {
      note(line, t('resona.replyBrokeOff'))
    }
    for (const m of data?.generated_media || []) spawnGeneration(m)
    for (const g of data?.generated_graphs || []) spawnGraphRun(g)
    for (const c of data?.generated_compositions || []) addComposition(c)
    for (const w of data?.worked_entities || []) spawnEntity(w)
  } catch (e) {
    // What stands on the board is for the people in the room, and the name of a
    // JavaScript exception is not something anyone there can do anything with.
    // The technical detail is not lost — it goes where it is of use, with the
    // stack that comes with it.
    const line = messages.value[replyIdx]
    // Whatever had already been read stays; the trouble is said under it. A
    // refusal is said there in the room's language and explained in the safety
    // window, and a message the intake refused is not sent again as history.
    const refusal = refusalKeyOf(e)
    if (refusal) {
      const block = reportRefusal(e)
      if (block?.checkpoint === 'intake' && block.field === 'message') {
        const sent = messages.value[sentIdx]
        if (sent) sent.refused = true
      }
      note(line, t(refusal))
    } else if (!(e instanceof ChatStreamError) && !(line?.content || '').trim()) {
      // Connection tore before any reply arrived: roll back premature shelf sweep,
      // flag the global connection indicator, and restore the draft with inline cursor.
      markRunInterrupted()
      turnCounter.value = prevTurnCounter
      for (const k of Object.keys(placements)) delete placements[k]
      for (const [k, v] of Object.entries(prevPlacementsSnap)) placements[k] = v
      messages.value.splice(sentIdx)
      if (!userInput.value.trim()) userInput.value = sentText
      if (sentImagePath && !attachedImagePath.value) {
        attachedImagePath.value = sentImagePath
        attachedImagePreview.value = sentImagePreview
      }
      draftRestoredNotice.value = t('llmStatus.draftRestored')
      void nextTick(() => {
        const el = pageInputRef.value
        if (el) {
          growWriteLine(el)
          el.focus({ preventScroll: true })
          el.setSelectionRange(el.value.length, el.value.length)
        }
      })
    } else {
      note(line, t('resona.connectionError'))
    }
    console.error('[RESONA] callChat failed:', e)
  } finally {
    streamingIdx.value = null
    isLoading.value = false
    saveBoardNow()
  }
}

watch(
  [mediaBoxes, compositionBoxes, graphBoxes, entityCards, memoCards, planCards, inquiryCards, placements, keptOrder, turnCounter, userShelfFolded, agentShelfFolded],
  scheduleBoardSave,
  { deep: true },
)

// Another course or another account in the header: the conversation open
// under it takes the page, once a turn under way has ended. What changed on
// the stage before went to the server first (stores/labAuth.ts,
// `beforeSessionChange`). The server says which conversation that is, as it
// says which board on Flow (useKeptBoard, `followSession`): the header also
// changes when the page learns a session it opened under already, and then
// the conversation and what was done on it stay.
let firstRestore: Promise<void> | null = null
let ownerChangeWaits = false
let ownerAsked = 0
async function followOwner() {
  if (isLoading.value) {
    ownerChangeWaits = true
    return
  }
  ownerChangeWaits = false
  await firstRestore
  const asked = ++ownerAsked
  let open: OpenConversation | null = null
  try {
    open = await askOpenConversation()
  } catch (e) {
    console.error('[RESONA] the conversation of the session could not be asked for:', e)
    return
  }
  // A later change has asked again meanwhile, or a turn began.
  if (asked !== ownerAsked) return
  if (isLoading.value) {
    ownerChangeWaits = true
    return
  }
  if (!open || open.jid === journalId.value) return
  stage.detach()
  journalId.value = null
  resetConversationView()
  void restoreJournal(open)
}
watch(() => `${labAuth.user?.id ?? ''}:${labAuth.activeCourseId ?? ''}`, () => void followOwner())
watch(isLoading, (busy) => {
  if (!busy && ownerChangeWaits) void followOwner()
})
</script>

<style scoped>
.resona-page {
  position: relative;
  width: 100%;
  height: 100%;
  box-sizing: border-box;
  padding-bottom: var(--footer-collapsed-height, 36px);
  background: var(--bg-base);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.together-page {
  flex: 1 1 auto;
  min-height: 0;
}

/* ---------- Canonical three-column workshop stage (Rule 13: .cmp-page > .cmp-stage > section.cmp-column) ---------- */
.together-stage {
  grid-template-columns:
    var(--left-track, clamp(248px, 18.5vw, 296px))
    minmax(0, 1fr)
    var(--right-track, clamp(264px, 20.5vw, 328px));
  grid-template-rows: minmax(0, 1fr);
  overflow: hidden;
}
.together-stage.left-folded { --left-track: 34px; }
.together-stage.right-folded { --right-track: 34px; }

.shelf-label {
  font-size: var(--flow-fs-sub);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: rgba(255, 255, 255, 0.85);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ---------- Left column: Eigenes Regal (section.cmp-column, rotatable FlowCard entities + top drop slot) ---------- */
.user-shelf {
  min-width: 0;
}
.user-shelf:not(.folded) {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  grid-template-rows: auto minmax(0, 1fr);
  align-items: center;
  row-gap: 0.65rem;
  column-gap: 0.5rem;
}
.user-shelf.folded,
.agent-shelf.folded {
  display: flex;
  flex-direction: column;
}
.user-entities {
  grid-column: 1 / -1;
  align-self: stretch;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  padding-right: 2px;
}

.keep-drop-slot {
  flex: 0 0 auto;
  min-height: 92px;
  border: 1.5px dashed rgba(167, 139, 250, 0.76);
  background: rgba(167, 139, 250, 0.13);
  border-radius: 7px;
  padding: 0.65rem 0.75rem;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  font-size: 0.74rem;
  font-weight: 500;
  color: #ede9fe;
  box-shadow: inset 0 0 0 1px rgba(167, 139, 250, 0.16);
  transition: background-color 0.14s ease, border-color 0.14s ease;
}
.keep-drop-slot.is-over {
  border-color: #c4b5fd;
  background: rgba(167, 139, 250, 0.24);
}

.shelf-card {
  width: 100%;
  max-height: 204px;
  flex: 0 0 auto;
  box-shadow: 0 5px 16px rgba(0, 0, 0, 0.42);
  transition: border-color 0.14s ease, box-shadow 0.14s ease;
}
.shelf-card.is-interactive {
  cursor: pointer;
}
.shelf-card.is-interactive:hover {
  border-color: rgba(196, 181, 253, 0.46);
}
.shelf-card.is-focused {
  border-color: rgba(196, 181, 253, 0.82) !important;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.5), 0 0 0 1px rgba(196, 181, 253, 0.28);
}
.shelf-card :deep(.ec-cite) {
  white-space: normal;
  overflow: visible;
  text-overflow: unset;
  line-height: 1.3;
}
.shelf-card.memo-shelf-card {
  border-color: rgba(255, 179, 0, 0.28);
}
.shelf-card.memo-shelf-card.collapsed {
  max-height: none;
}
.shelf-card.plan-shelf-card {
  border-color: rgba(134, 239, 172, 0.28);
}
.shelf-card.just-kept {
  border-color: rgba(167, 139, 250, 0.58);
  box-shadow: 0 8px 22px rgba(0, 0, 0, 0.52), 0 0 0 1px rgba(167, 139, 250, 0.18);
}

/* ---------- Card bar type labels and shelf transfer glyphs ---------- */
.bar-lead {
  font-size: 0.625rem;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: #a5b4fc;
  font-weight: 700;
  white-space: nowrap;
  margin-right: 0.42rem;
}
.bar-lead.amber { color: #e8b84b; }
.bar-lead.plan { color: #86efac; }
.bar-lead.inquiry { color: #5eead4; }
.bar-lead.img { color: #93c5fd; }
.bar-lead.wf { color: #38bdf8; }

.bar-keep,
.bar-move {
  flex: 0 0 auto;
  background: transparent;
  border: none;
  color: rgba(255, 255, 255, 0.68);
  font-size: 0.76rem;
  line-height: 1;
  padding: 0 4px;
  cursor: pointer;
  transition: color 0.14s ease;
}
.bar-keep:hover,
.bar-move:hover {
  color: #ffd166;
}

/* ---------- Middle column (section.cmp-column): frameless corners when empty, compact show-size stage, held sheet & 68ch reading sheet ---------- */
.center-column {
  position: relative;
  min-width: 0;
  min-height: 0;
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
  overflow: hidden;
  transition: border-color 0.15s ease;
}
.center-column.is-drop-over {
  border-color: rgba(167, 139, 250, 0.56);
}

.empty-stage-corners {
  position: absolute;
  top: 12px;
  left: 16px;
  right: 16px;
  z-index: 32;
  display: flex;
  align-items: center;
  justify-content: space-between;
  pointer-events: none;
}
.empty-stage-corners > * {
  pointer-events: auto;
}

.stage-shell {
  position: relative;
  z-index: 20;
  flex: 0 0 auto;
  max-height: clamp(256px, 37%, 328px);
  overflow: visible;
  background-color: #0c0e12;
  background-image: radial-gradient(rgba(255, 255, 255, 0.05) 1px, transparent 1px);
  background-size: 24px 24px;
  border: 1px solid rgba(255, 255, 255, 0.09);
  border-radius: 6px;
  padding: 6px 12px 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: border-color 0.15s ease;
}
.stage-shell.is-drop-over {
  border-color: rgba(167, 139, 250, 0.62);
}

.stage-topbar {
  position: relative;
  z-index: 32;
  flex: 0 0 auto;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.empty-stage-corners > .fixture-plus:not(.placed) {
  --flow-glyph-plus: 28px;
  --flow-glyph-fixture: 34px;
}
.stage-topbar > .fixture-plus:not(.placed) {
  --flow-glyph-plus: 24px;
  --flow-glyph-fixture: 28px;
}
.empty-stage-corners > .fixture-plus :deep(.ip-arc),
.stage-topbar > .fixture-plus :deep(.ip-arc) {
  --ip-r: 86px;
  z-index: 60;
}
.empty-stage-corners > .fixture-plus :deep(.ip-way),
.stage-topbar > .fixture-plus :deep(.ip-way) {
  min-width: 66px;
  background: #161821;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 10px;
  padding: 6px 12px;
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.78);
  color: rgba(255, 255, 255, 0.9);
}
.empty-stage-corners > .fixture-plus :deep(.ip-way:hover),
.stage-topbar > .fixture-plus :deep(.ip-way:hover) {
  border-color: rgba(134, 239, 172, 0.55);
  color: #ffffff;
}
.empty-stage-corners > .fixture-gear:not(.placed),
.stage-topbar > .fixture-gear:not(.placed) {
  --flow-glyph-fixture: 22px;
}
.empty-stage-corners > .fixture-gear :deep(.sg-mark),
.stage-topbar > .fixture-gear :deep(.sg-mark) {
  color: rgba(255, 255, 255, 0.44);
}
.empty-stage-corners > .fixture-gear :deep(.sg-mark:hover),
.empty-stage-corners > .fixture-gear :deep(.sg-mark.open),
.stage-topbar > .fixture-gear :deep(.sg-mark:hover),
.stage-topbar > .fixture-gear :deep(.sg-mark.open) {
  color: rgba(255, 255, 255, 0.84);
}

.stage-deck::-webkit-scrollbar { width: 5px; }
.stage-deck::-webkit-scrollbar-track { background: rgba(255, 255, 255, 0.04); border-radius: 3px; }
.stage-deck::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.24); border-radius: 3px; }
.stage-deck {
  flex: 0 1 auto;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  display: grid;
  gap: 12px;
  align-items: start;
  align-content: start;
}
.stage-deck.one-wide {
  grid-template-columns: minmax(0, 74ch);
  justify-content: center;
}
.stage-deck.one-card {
  grid-template-columns: minmax(0, 520px);
  justify-content: center;
}
.stage-deck.two-right-wide {
  grid-template-columns: minmax(156px, 214px) minmax(0, 1fr);
}
.stage-deck.two-left-wide {
  grid-template-columns: minmax(0, 1fr) minmax(156px, 214px);
}
.stage-deck.two-equal {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.stage-deck.multi-items {
  grid-template-columns: repeat(auto-fit, minmax(232px, 1fr));
}
@media (max-width: 960px) {
  .stage-deck.two-right-wide,
  .stage-deck.two-left-wide,
  .stage-deck.two-equal {
    grid-template-columns: minmax(0, 1fr);
  }
}

.stage-drop-slot {
  min-height: 82px;
  border: 1.5px dashed rgba(167, 139, 250, 0.72);
  background: rgba(167, 139, 250, 0.11);
  border-radius: 8px;
  padding: 0.65rem 0.9rem;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.76rem;
  font-weight: 500;
  color: #ede9fe;
}
.stage-drop-slot.is-over {
  border-color: #c4b5fd;
  background: rgba(167, 139, 250, 0.22);
}

.stage-card {
  position: relative;
  width: 100%;
  height: auto;
  max-height: 100%;
  box-sizing: border-box;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.46);
}
.stage-card.is-interactive {
  cursor: pointer;
}
.stage-card.is-interactive:hover {
  border-color: rgba(255, 255, 255, 0.26);
}
.stage-card.plan-node.is-interactive:hover {
  border-color: rgba(134, 239, 172, 0.56);
}
.stage-card :deep(.face) {
  height: auto;
  max-height: 100%;
}
.stage-card :deep(.face.back) {
  position: absolute;
  inset: 0;
  height: 100%;
}
.together-table .stage-card.media-node :deep(.output-frame.card .output-image) {
  max-height: clamp(124px, 17vh, 172px);
  width: 100%;
  object-fit: contain;
}
.stage-card.graph-node,
.stage-card.comp-node {
  max-height: 204px;
}
.stage-card.user-obj {
  border-color: rgba(147, 197, 253, 0.34);
}
/* A brought picture still being uploaded and checked: dimmed as on the Flow
   board (`.asm-item.busy`), and the turn waits for it. */
.stage-card.busy {
  opacity: 0.5;
}
.stage-card.plan-node {
  border-color: rgba(134, 239, 172, 0.3);
}
.origin-placeholder {
  opacity: 0.4 !important;
  border-style: dashed !important;
  box-shadow: none !important;
}

.held-stage-backdrop {
  flex: 1 1 auto;
  min-height: 0;
  width: 100%;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  padding: 0.35rem 14px 0.5rem;
  overflow: hidden;
}
.held-card {
  width: min(100%, 880px);
  max-height: 100%;
  min-height: 0;
  box-sizing: border-box;
  box-shadow: 0 18px 46px rgba(0, 0, 0, 0.66);
}
.held-card.two {
  grid-template-rows: minmax(0, 1fr);
}
.held-card.plan-node {
  border-color: rgba(134, 239, 172, 0.4);
}
.held-card.inquiry-node {
  border-color: rgba(94, 234, 212, 0.4);
}
.held-card.memo-node {
  border-color: rgba(255, 179, 0, 0.36);
}
.held-card :deep(.face) {
  max-height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.held-card :deep(.asm-body) {
  flex: 1 1 auto;
  min-height: 0;
}
.held-card :deep(.asm-body::-webkit-scrollbar) {
  width: 6px;
}
.held-card :deep(.asm-body::-webkit-scrollbar-track) {
  background: rgba(255, 255, 255, 0.04);
  border-radius: 3px;
}
.held-card :deep(.asm-body::-webkit-scrollbar-thumb) {
  background: rgba(196, 181, 253, 0.36);
  border-radius: 3px;
}
.held-card.plan-node :deep(.asm-body::-webkit-scrollbar-thumb) {
  background: rgba(134, 239, 172, 0.36);
}
.held-card.inquiry-node :deep(.asm-body::-webkit-scrollbar-thumb) {
  background: rgba(94, 234, 212, 0.36);
}

/* Lower dialogue zone: centered 68ch reading sheet + permanently anchored foot write line */
.speech-zone.dialogue-region {
  flex: 1 1 auto;
  min-height: 0;
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0.25rem 0.5rem 0.1rem;
  display: flex;
  flex-direction: column;
  position: relative;
  z-index: 15;
}
.speech-zone.dialogue-region.solo-turn {
  padding: 0.35rem 2.75rem 0.15rem;
}
.speech-zone.dialogue-region.is-sheet-hidden {
  flex: 0 0 auto;
  padding: 0 0.5rem 0.1rem;
}

/* ---------- Right column: Agent-Regal · Verlauf (multi-line expandable items by type) ---------- */
.agent-shelf {
  min-width: 0;
}
.agent-shelf:not(.folded) {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  grid-template-rows: auto minmax(0, 1fr);
  align-items: center;
  row-gap: 0.7rem;
  column-gap: 0.55rem;
}
.agent-shelf:not(.folded) > :deep(.col-fold .col-fold-icon) {
  transform: scaleX(-1);
}
.agent-shelf.folded > :deep(.col-fold .col-fold-icon) {
  transform: none;
}
[dir='rtl'] .agent-shelf:not(.folded) > :deep(.col-fold .col-fold-icon) {
  transform: none;
}
[dir='rtl'] .agent-shelf.folded > :deep(.col-fold .col-fold-icon) {
  transform: scaleX(-1);
}

.agent-shelf-body {
  grid-column: 1 / -1;
  align-self: stretch;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  padding-bottom: 4.5rem;
}

.quiet-empty {
  font-size: var(--flow-fs-sub);
  line-height: 1.48;
  color: rgba(255, 255, 255, 0.45);
  padding: 0.15rem 0.15rem 0;
}

.ag-group {
  display: flex;
  flex-direction: column;
  gap: 0.38rem;
}
.ag-group-hd {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.66rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: rgba(255, 255, 255, 0.68);
  padding: 0 0.15rem 0.24rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}
.ag-group-cnt {
  font-variant-numeric: tabular-nums;
  color: rgba(255, 255, 255, 0.62);
}
.ag-item {
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.035);
  border: 1px solid rgba(255, 255, 255, 0.08);
  overflow: hidden;
  cursor: grab;
  user-select: none;
  transition: border-color 0.14s ease, background-color 0.14s ease;
}
.ag-item:active {
  cursor: grabbing;
}
.ag-item.current-turn {
  background: rgba(165, 180, 252, 0.075);
  border-color: rgba(165, 180, 252, 0.28);
}
.ag-item.returned {
  border-color: rgba(144, 202, 249, 0.52);
  background: rgba(100, 181, 246, 0.1);
}
.ag-item:hover,
.ag-item:focus-visible {
  border-color: rgba(167, 139, 250, 0.48);
  outline: none;
}
.ag-item.is-focused {
  border-color: rgba(196, 181, 253, 0.84);
  background: rgba(167, 139, 250, 0.14);
}
.ag-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: start;
  gap: 0.45rem;
  padding: 0.44rem 0.56rem;
}
.ag-main {
  min-width: 0;
}
.ag-meta-line {
  display: flex;
  align-items: baseline;
  gap: 0.28rem;
  margin-bottom: 0.12rem;
  font-size: 0.65rem;
  line-height: 1.25;
  color: rgba(165, 180, 252, 0.9);
  overflow: hidden;
}
.ag-meta-line.older {
  color: rgba(255, 255, 255, 0.68);
}
.hist-turn {
  font-family: 'SF Mono', 'Fira Code', ui-monospace, monospace;
  font-size: 0.64rem;
  flex: 0 0 auto;
  font-variant-numeric: tabular-nums;
}
.ag-cite {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ag-label {
  font-size: 0.75rem;
  line-height: 1.35;
  color: rgba(255, 255, 255, 0.91);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.ag-item.expanded .ag-label {
  display: block;
  -webkit-line-clamp: unset;
  line-clamp: unset;
  overflow: visible;
}
.ag-acts {
  display: inline-flex;
  align-items: center;
  gap: 0.18rem;
  color: rgba(255, 255, 255, 0.74);
}
.hist-keep {
  flex: 0 0 auto;
  min-width: 24px;
  min-height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: 4px;
  color: rgba(255, 255, 255, 0.76);
  font-size: 0.82rem;
  line-height: 1;
  padding: 0;
  cursor: pointer;
  transition: color 0.12s ease, background-color 0.12s ease;
}
.hist-keep:hover {
  color: #ffd166;
  background: rgba(255, 255, 255, 0.08);
}

/* ---------- Memos & Plans ---------- */
.memo-body {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  padding: 0.72rem 0.9rem 0.82rem;
}
.memo-body.compact {
  padding: 0.55rem 0.7rem 0.65rem;
}
.memo-body.stage-show {
  padding: 0.52rem 0.72rem 0.58rem;
}
.memo-text {
  margin: 0;
  flex: 0 0 auto;
  font-family: var(--font-sans);
  font-size: 0.9rem;
  line-height: 1.48;
  color: #e6ddcc;
  white-space: pre-line;
}
.memo-text.show-clamp {
  font-size: 0.8rem;
  line-height: 1.38;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.memo-body.compact .memo-text {
  font-size: 0.78rem;
  line-height: 1.42;
}
.memo-write {
  flex: 1 1 auto;
  min-height: 68px;
  max-height: 132px;
  box-sizing: border-box;
  border: 0;
  background: transparent;
  resize: vertical;
  padding: 0;
  width: 100%;
  cursor: text;
  font-family: var(--font-sans);
  font-size: 0.86rem;
  line-height: 1.44;
  color: #e6ddcc;
  caret-color: rgba(255, 179, 0, 0.9);
}
.memo-body.compact .memo-write {
  min-height: 54px;
}
.memo-write:focus { outline: none; }
.memo-attr {
  flex: 0 0 auto;
  margin-top: 0.45rem;
  font-size: 0.68rem;
  letter-spacing: 0.04em;
  color: rgba(255, 255, 255, 0.34);
}
.memo-title {
  display: block;
  padding: 0.38rem 0.82rem;
  font-family: var(--font-sans);
  font-size: 0.84rem;
  line-height: 1.3;
  color: #f0e4c8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.memo-fold {
  flex: 0 0 auto;
  background: transparent;
  border: none;
  padding: 0 3px;
  color: rgba(255, 255, 255, 0.52);
  font-size: 14px;
  line-height: 1;
  cursor: pointer;
}
.memo-fold:hover { color: rgba(255, 255, 255, 0.92); }

.plan-object {
  box-sizing: border-box;
  padding: 0.9rem 1.15rem 1.02rem;
  font-family: var(--font-sans, system-ui);
  font-size: 0.85rem;
  color: #e8e6f2;
}
@media (max-height: 850px) {
  .plan-object {
    padding: 0.68rem 0.92rem 0.78rem;
    font-size: 0.8rem;
  }
}
.plan-object.compact {
  padding: 0.55rem 0.68rem 0.65rem;
  font-size: 0.75rem;
}
.memo-body.held-memo {
  padding: 1.05rem 1.35rem 1.3rem;
}
.memo-body.held-memo .memo-text {
  font-size: 0.94rem;
  line-height: 1.56;
}
.plan-object.held-full {
  padding: 0.92rem 1.28rem 1.12rem;
  font-size: 0.9rem;
}
.plan-object.held-full .plan-card-header {
  margin-bottom: 0.5rem;
  gap: 1rem;
}
.plan-object.held-full .plan-card-title {
  font-size: 1.12rem;
  line-height: 1.32;
}
.plan-object.held-full .plan-purpose {
  display: flex;
  flex-direction: column;
  gap: 0.18rem;
  margin: 0 0 0.72rem;
  padding-bottom: 0.6rem;
  border-bottom: 1px solid rgba(134, 239, 172, 0.18);
  line-height: 1.48;
}
.plan-object.held-full .plan-purpose-tag {
  font-size: 0.66rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #86efac;
}
.plan-object.held-full .plan-purpose-text {
  font-size: 0.89rem;
  line-height: 1.48;
  color: rgba(236, 244, 239, 0.92);
}
.plan-object.held-full .plan-steps {
  list-style: none;
  padding-left: 0;
  gap: 0.5rem;
}
.plan-object.held-full .plan-steps li.plan-phase-item {
  display: grid;
  grid-template-columns: 2rem minmax(0, 1fr);
  column-gap: 0.6rem;
  align-items: start;
  padding: 0.58rem 0.86rem;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.028);
  border: 1px solid rgba(134, 239, 172, 0.15);
  line-height: 1.48;
}
.plan-object.held-full .phase-index {
  font-size: 0.88rem;
  font-weight: 700;
  color: #86efac;
  line-height: 1.38;
  font-variant-numeric: tabular-nums;
}
.plan-object.held-full .phase-content {
  display: flex;
  flex-direction: column;
  gap: 0.18rem;
  min-width: 0;
}
.plan-object.held-full .phase-head {
  display: block;
  font-size: 0.93rem;
  font-weight: 650;
  line-height: 1.34;
  color: #f0fdf4;
}
.plan-object.held-full .phase-tail,
.plan-object.held-full .phase-single {
  display: block;
  font-size: 0.875rem;
  line-height: 1.5;
  color: rgba(226, 238, 231, 0.92);
}
.plan-object.held-full .plan-extra {
  margin-top: 0.65rem;
  font-size: 0.88rem;
  line-height: 1.5;
}
.plan-object.stage-show {
  padding: 0.38rem 0.72rem 0.44rem;
  font-size: 0.75rem;
}
@media (max-height: 920px) {
  .plan-object.stage-show {
    padding: 0.32rem 0.66rem 0.38rem;
    font-size: 0.72rem;
  }
}
.plan-card-header {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: start;
  gap: 0.75rem;
  margin-bottom: 0.4rem;
}
.plan-card-header.show-head {
  grid-template-columns: minmax(0, 1fr);
  margin-bottom: 0.14rem;
}
.plan-card-header.show-head .plan-card-title {
  font-size: 1em;
  line-height: 1.22;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.plan-card-title {
  font-weight: 700;
  font-size: 1.06em;
  line-height: 1.32;
  color: #f5f3ff;
}
.plan-actions {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 0.36rem;
  flex-shrink: 0;
}
.plan-copy-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.34rem;
  flex-shrink: 0;
  padding: 0.16rem 0.56rem;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 999px;
  color: rgba(255, 255, 255, 0.8);
  font-size: 0.68rem;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.15s ease;
}
.plan-copy-btn:hover:not(:disabled) {
  border-color: rgba(255, 255, 255, 0.42);
  color: #ffffff;
}
.plan-copy-btn:disabled {
  opacity: 0.76;
  cursor: default;
}
.plan-copy-btn.courtesy.active {
  border-color: rgba(165, 180, 252, 0.48);
  color: #e0e7ff;
}
.courtesy-btn-ring {
  width: 10px;
  height: 10px;
  flex-shrink: 0;
}
.courtesy-inline-badge {
  font-size: 0.66rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  color: #c7d2fe;
  background: rgba(165, 180, 252, 0.12);
  border: 1px solid rgba(165, 180, 252, 0.28);
  border-radius: 999px;
  padding: 0.13rem 0.5rem;
  white-space: nowrap;
}
.courtesy-inline-err {
  margin: 0.15rem 0 0.4rem;
  font-size: 0.76rem;
  line-height: 1.4;
  color: #fca5a5;
}
.held-memo-courtesy {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-bottom: 0.45rem;
}
.plan-copy-btn.amber {
  border-color: rgba(245, 166, 35, 0.38);
  color: #f5b952;
}
.plan-copy-btn.amber:hover {
  background: rgba(245, 166, 35, 0.1);
  border-color: rgba(245, 166, 35, 0.62);
}
.plan-purpose {
  color: rgba(232, 230, 242, 0.85);
  font-size: 0.96em;
  margin: 0 0 0.48rem;
  padding-bottom: 0.42rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  line-height: 1.44;
}
.plan-purpose.show-line {
  font-size: 0.9em;
  line-height: 1.24;
  margin: 0 0 0.2rem;
  padding-bottom: 0.18rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.plan-extra {
  opacity: 0.86;
  font-size: 0.92em;
  margin: 0.28rem 0 0;
  line-height: 1.42;
}
.plan-steps {
  margin: 0;
  padding-left: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.46rem;
}
.plan-steps.show-only {
  list-style: none;
  padding-left: 0;
  gap: 0.08rem;
}
.plan-steps.show-only li {
  display: flex;
  align-items: baseline;
  gap: 0.36rem;
  min-width: 0;
  line-height: 1.24;
  color: #e2f5e9;
  font-weight: 500;
}
.plan-steps.show-only .step-num {
  flex: 0 0 auto;
  color: rgba(134, 239, 172, 0.88);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.plan-steps.show-only .step-head {
  flex: 1 1 auto;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
@media (max-height: 850px) {
  .plan-steps {
    gap: 0.3rem;
  }
}
.plan-steps li {
  line-height: 1.42;
  color: #d8ece0;
}
.plan-steps li strong {
  color: #f0fdf4;
  font-weight: 600;
}

/* ---------- The open line inside the lower speech zone ---------- */
.speak-col { display: flex; flex-direction: column; gap: 0.28rem; width: 100%; min-width: 0; }
.speak-col .attachment-row { padding: 0.15rem 0 0; }
.write-line {
  display: block;
  width: 100%;
  margin: 0;
  padding: 0;
  background: transparent;
  border: none;
  outline: none;
  resize: none;
  overflow: hidden;
  font-family: var(--font-sans);
  font-size: 1.18rem;
  line-height: 1.36;
  color: #ffffff;
  caret-color: #FFB300;
  text-align: left;
}
.write-line:disabled { opacity: 0.5; }

.hidden-file-input { display: none; }

/* ---------- Inquiry card (Forschungsentwurf, UCD-688) ---------- */
.inquiry-object {
  padding: 0.65rem 0.8rem 0.72rem;
  color: rgba(235, 243, 241, 0.94);
  font-size: 0.8rem;
  line-height: 1.44;
}
.inquiry-object.compact {
  padding: 0.55rem 0.68rem 0.65rem;
  font-size: 0.75rem;
}
.inquiry-object.stage-show {
  padding: 0.38rem 0.72rem 0.44rem;
  font-size: 0.75rem;
}
@media (max-height: 920px) {
  .inquiry-object.stage-show {
    padding: 0.32rem 0.66rem 0.38rem;
    font-size: 0.72rem;
  }
}
.inquiry-fields {
  margin: 0.28rem 0 0;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}
.inquiry-fields.stage-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.24rem 0.6rem;
  margin-top: 0.22rem;
}
@media (max-width: 1180px) {
  .inquiry-fields.stage-fields {
    grid-template-columns: minmax(0, 1fr);
  }
}
.inquiry-field {
  min-width: 0;
}
.inquiry-field dt {
  font-size: 0.62rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #5eead4;
  line-height: 1.25;
}
.inquiry-field dd {
  margin: 0.06rem 0 0;
  color: rgba(232, 241, 239, 0.9);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  line-height: 1.32;
}
.inquiry-object.held-full {
  padding: 0.92rem 1.28rem 1.12rem;
  font-size: 0.9rem;
}
.inquiry-object.held-full .plan-card-header {
  margin-bottom: 0.62rem;
  gap: 1rem;
}
.inquiry-object.held-full .plan-card-title {
  font-size: 1.12rem;
  line-height: 1.32;
}
.inquiry-fields.held-fields {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
}
.inquiry-field-card {
  padding: 0.62rem 0.88rem;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.028);
  border: 1px solid rgba(94, 234, 212, 0.18);
}
.inquiry-field-tag {
  font-size: 0.66rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #5eead4;
  margin-bottom: 0.2rem;
}
.inquiry-field-val {
  margin: 0;
  font-size: 0.89rem;
  line-height: 1.5;
  color: rgba(234, 243, 241, 0.94);
}

/* ---------- Together course mode switch inside SurfaceGear ---------- */
.together-mode-switch {
  display: flex;
  flex-direction: column;
  gap: 0.32rem;
  padding-bottom: 0.45rem;
  margin-bottom: 0.35rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.together-mode-label {
  font-size: 0.64rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: rgba(230, 230, 230, 0.56);
}
.together-mode-pills {
  display: flex;
  gap: 0.32rem;
  flex-wrap: wrap;
}
.together-mode-btn.active {
  border-color: rgba(94, 234, 212, 0.58);
  background: rgba(94, 234, 212, 0.14);
  color: #f0fdfa;
}
.together-mode-fixed {
  padding-bottom: 0.35rem;
  margin-bottom: 0.25rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

/* ---------- Journal notice inside SurfaceGear ---------- */
.journal-notice-row { font-size: 0.72rem; line-height: 1.45; }
.journal-notice-text { color: rgba(230, 230, 230, 0.38); }
.journal-toggle-btn {
  padding: 0.15rem 0.55rem;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 8px;
  color: rgba(230, 230, 230, 0.56);
  font-size: 0.66rem;
  cursor: pointer;
}
.journal-toggle-btn:hover { color: #e6e6e6; }
.journal-delete-btn { color: rgba(230, 120, 120, 0.58); }
.journal-delete-btn:hover { color: #e06b6b; }

/* ---------- Attachment ---------- */
.attachment-row { flex: 0 0 auto; padding: 0.4rem 0 0; }
.attachment-thumb {
  position: relative;
  width: 64px;
  height: 64px;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.15);
}
.attachment-thumb img { width: 100%; height: 100%; object-fit: cover; }
.attachment-remove {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 18px;
  height: 18px;
  border: none;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.7);
  color: #fff;
  font-size: 12px;
  line-height: 1;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>

<!-- Unscoped rules for the body-teleported drag preview card -->
<style>
.teleport-drag-ghost {
  position: fixed;
  width: 268px;
  z-index: 9500;
  pointer-events: none;
  transform: rotate(-1.2deg);
  background: #1b1d28;
  border: 1.5px solid rgba(167, 139, 250, 0.9);
  border-radius: 8px;
  box-shadow: 0 20px 44px rgba(0, 0, 0, 0.76);
  overflow: hidden;
  font-family: var(--font-sans, system-ui, sans-serif);
}
.teleport-drag-ghost .tdg-bar {
  height: 24px;
  padding: 0 10px;
  background: rgba(255, 255, 255, 0.05);
  border-bottom: 1px solid rgba(255, 255, 255, 0.09);
  display: flex;
  align-items: center;
  gap: 8px;
}
.teleport-drag-ghost .bar-lead {
  font-size: 0.62rem;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: #a5b4fc;
  font-weight: 700;
  white-space: nowrap;
}
.teleport-drag-ghost .bar-lead.amber { color: #e8b84b; }
.teleport-drag-ghost .bar-lead.plan { color: #86efac; }
.teleport-drag-ghost .bar-lead.inquiry { color: #5eead4; }
.teleport-drag-ghost .bar-lead.img { color: #93c5fd; }
.teleport-drag-ghost .bar-lead.wf { color: #38bdf8; }
.teleport-drag-ghost .tdg-grip {
  flex: 1;
  height: 4px;
  border-radius: 2px;
  background: repeating-linear-gradient(90deg, rgba(255, 255, 255, 0.24) 0 3px, transparent 3px 6px);
}
.teleport-drag-ghost .tdg-body {
  padding: 9px 12px 11px;
}
.teleport-drag-ghost .tdg-cite {
  font-size: 0.66rem;
  color: rgba(165, 180, 252, 0.85);
  margin-bottom: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.teleport-drag-ghost .tdg-title {
  font-size: 0.78rem;
  font-weight: 600;
  line-height: 1.32;
  color: #f5f3ff;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
