<!--
  In-app beta feedback dialog for course leaders and admins (option A).
  Opened from the single menu item in `components/SignInField.vue`, rendered
  inside the canonical `OverlayFrame` (`docs/ELEMENT_STRUCTURE_REGISTRY.md`).
  Captures transparent diagnostic context at open time and posts to
  POST /api/lab/feedback with optional PNG/JPG/WEBP screenshot (max 8 MB).
-->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import OverlayFrame from './OverlayFrame.vue'
import { useFeedbackModalStore } from '@/stores/feedbackModal'
import { usePageContextStore } from '@/stores/pageContext'
import { useSafetyLevelStore } from '@/stores/safetyLevel'
import { useCurrentSession } from '@/composables/useCurrentSession'
import {
  feedbackApi,
  type FeedbackCategory,
  type FeedbackContext,
} from '@/services/labApi'

const MAX_MESSAGE_LEN = 4000
const MAX_IMAGE_BYTES = 8 * 1024 * 1024
const ALLOWED_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp'])
const CATEGORIES: FeedbackCategory[] = ['bug', 'usage', 'idea']

const { t, locale } = useI18n()
const route = useRoute()
const feedbackModal = useFeedbackModalStore()
const pageContext = usePageContextStore()
const safetyStore = useSafetyLevelStore()
const { currentSession } = useCurrentSession()

const category = ref<FeedbackCategory>('bug')
const message = ref('')
const screenshot = ref<File | null>(null)
const previewUrl = ref<string | null>(null)
const fileInputRef = ref<HTMLInputElement | null>(null)
const fileError = ref<string | null>(null)
const submitError = ref<string | null>(null)
const submitting = ref(false)
const submittedId = ref<number | null>(null)
const diagnosticContext = ref<FeedbackContext>({})

function collectContext(): FeedbackContext {
  const surfaceMedia = pageContext.pageContent.surfaceMedia ?? []
  const lastSurfaceRun = surfaceMedia.length > 0 ? surfaceMedia[surfaceMedia.length - 1]?.runId ?? null : null
  const lastRunId = lastSurfaceRun || currentSession.value.runId || null
  const viewport = typeof window !== 'undefined' ? `${window.innerWidth}x${window.innerHeight}` : ''
  const userAgent = typeof navigator !== 'undefined' ? navigator.userAgent : ''
  return {
    path: route.path,
    view_type: pageContext.activeViewType || String(route.name || ''),
    safety_level: safetyStore.resolved ? safetyStore.level : null,
    active_models: [...pageContext.activeModels],
    last_run_id: lastRunId,
    viewport,
    locale: locale.value,
    user_agent: userAgent,
    timestamp: new Date().toISOString(),
  }
}

function revokePreview(): void {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = null
  }
}

function clearScreenshot(): void {
  revokePreview()
  screenshot.value = null
  fileError.value = null
  if (fileInputRef.value) fileInputRef.value.value = ''
}

function resetForm(): void {
  category.value = 'bug'
  message.value = ''
  clearScreenshot()
  submitError.value = null
  submittedId.value = null
  diagnosticContext.value = collectContext()
}

watch(() => feedbackModal.open, (isOpen) => {
  if (isOpen) {
    resetForm()
  } else {
    revokePreview()
  }
})

onBeforeUnmount(revokePreview)

const remainingValid = computed(() => {
  const len = message.value.trim().length
  return len > 0 && len <= MAX_MESSAGE_LEN && fileError.value === null
})

function onToggle(next: boolean): void {
  if (!next) feedbackModal.close()
}

function onFileChange(event: Event): void {
  fileError.value = null
  const input = event.target as HTMLInputElement | null
  const file = input?.files?.[0] ?? null
  if (!file) {
    clearScreenshot()
    return
  }
  if (!ALLOWED_TYPES.has(file.type)) {
    clearScreenshot()
    fileError.value = t('feedback.screenshotInvalidType')
    return
  }
  if (file.size > MAX_IMAGE_BYTES) {
    clearScreenshot()
    fileError.value = t('feedback.screenshotTooLarge')
    return
  }
  revokePreview()
  screenshot.value = file
  previewUrl.value = URL.createObjectURL(file)
}

function openFilePicker(): void {
  fileInputRef.value?.click()
}

async function submit(): Promise<void> {
  if (submitting.value || !remainingValid.value) return
  submitting.value = true
  submitError.value = null
  try {
    const { data } = await feedbackApi.submit({
      category: category.value,
      message: message.value.trim(),
      context: diagnosticContext.value,
      screenshot: screenshot.value,
    })
    submittedId.value = data.report.id
    clearScreenshot()
  } catch (e: any) {
    const code = e?.response?.data?.error
    if (code === 'image_too_large') {
      submitError.value = t('feedback.screenshotTooLarge')
    } else if (code === 'invalid_image_type') {
      submitError.value = t('feedback.screenshotInvalidType')
    } else {
      submitError.value = t('feedback.submitFailed')
    }
  } finally {
    submitting.value = false
  }
}

function startAnother(): void {
  resetForm()
}
</script>

<template>
  <OverlayFrame
    :model-value="feedbackModal.open"
    :title="t('feedback.title')"
    @update:model-value="onToggle"
  >
    <div class="fb-body">
      <div v-if="submittedId !== null" class="fb-sent">
        <h2>{{ t('feedback.sentTitle') }}</h2>
        <p>{{ t('feedback.sentBody', { id: submittedId }) }}</p>
        <div class="fb-actions">
          <button type="button" class="fb-btn-secondary" @click="startAnother">
            {{ t('feedback.sendAnother') }}
          </button>
          <button type="button" class="fb-btn-primary" @click="feedbackModal.close()">
            {{ t('feedback.close') }}
          </button>
        </div>
      </div>

      <form v-else id="fb-report-form" class="fb-form" @submit.prevent="submit">
        <p class="fb-intro">{{ t('feedback.intro') }}</p>

        <div class="fb-field">
          <span class="fb-label" id="fb-category-label">{{ t('feedback.categoryLabel') }}</span>
          <div class="fb-categories" role="radiogroup" aria-labelledby="fb-category-label">
            <button
              v-for="cat in CATEGORIES"
              :key="cat"
              type="button"
              role="radio"
              :aria-checked="category === cat"
              class="fb-cat-btn"
              :class="{ active: category === cat }"
              @click="category = cat"
            >
              {{ t(`feedback.categories.${cat}`) }}
            </button>
          </div>
        </div>

        <div class="fb-field">
          <div class="fb-label-row">
            <label for="fb-message" class="fb-label">{{ t('feedback.messageLabel') }}</label>
            <span class="fb-count">{{ t('feedback.charCount', { used: message.length, max: MAX_MESSAGE_LEN }) }}</span>
          </div>
          <textarea
            id="fb-message"
            v-model="message"
            class="fb-textarea"
            rows="6"
            :maxlength="MAX_MESSAGE_LEN"
            :placeholder="t('feedback.messagePlaceholder')"
            required
          />
        </div>

        <div class="fb-field">
          <span class="fb-label">{{ t('feedback.screenshotLabel') }}</span>
          <div class="fb-upload-row">
            <input
              ref="fileInputRef"
              type="file"
              accept="image/png,image/jpeg,image/webp"
              class="fb-file-hidden"
              @change="onFileChange"
            />
            <button type="button" class="fb-btn-secondary" @click="openFilePicker">
              {{ t('feedback.screenshotChoose') }}
            </button>
            <span class="fb-hint">{{ t('feedback.screenshotHint') }}</span>
          </div>
          <div v-if="screenshot && previewUrl" class="fb-preview">
            <img :src="previewUrl" :alt="screenshot.name" class="fb-preview-img" />
            <div class="fb-preview-meta">
              <span class="fb-preview-name">{{ screenshot.name }}</span>
              <button type="button" class="fb-link-remove" @click="clearScreenshot">
                {{ t('feedback.screenshotRemove') }}
              </button>
            </div>
          </div>
          <p v-if="fileError" class="fb-error">{{ fileError }}</p>
        </div>

        <details class="fb-context">
          <summary>{{ t('feedback.contextSummary') }}</summary>
          <dl class="fb-context-list">
            <dt>{{ t('feedback.contextFields.path') }}</dt>
            <dd>{{ diagnosticContext.path || '—' }}</dd>
            <dt>{{ t('feedback.contextFields.viewType') }}</dt>
            <dd>{{ diagnosticContext.view_type || '—' }}</dd>
            <dt>{{ t('feedback.contextFields.safetyLevel') }}</dt>
            <dd>{{ diagnosticContext.safety_level || '—' }}</dd>
            <dt>{{ t('feedback.contextFields.activeModels') }}</dt>
            <dd>{{ diagnosticContext.active_models?.length ? diagnosticContext.active_models.join(', ') : '—' }}</dd>
            <dt>{{ t('feedback.contextFields.lastRunId') }}</dt>
            <dd>{{ diagnosticContext.last_run_id || '—' }}</dd>
            <dt>{{ t('feedback.contextFields.viewport') }}</dt>
            <dd>{{ diagnosticContext.viewport || '—' }}</dd>
            <dt>{{ t('feedback.contextFields.locale') }}</dt>
            <dd>{{ diagnosticContext.locale || '—' }}</dd>
            <dt>{{ t('feedback.contextFields.userAgent') }}</dt>
            <dd class="fb-ua">{{ diagnosticContext.user_agent || '—' }}</dd>
            <dt>{{ t('feedback.contextFields.timestamp') }}</dt>
            <dd>{{ diagnosticContext.timestamp || '—' }}</dd>
          </dl>
        </details>

        <p v-if="submitError" class="fb-error">{{ submitError }}</p>
      </form>
    </div>
    <div v-if="submittedId === null" class="fb-footer">
      <button type="button" class="fb-btn-secondary" @click="feedbackModal.close()">
        {{ t('feedback.close') }}
      </button>
      <button
        type="submit"
        form="fb-report-form"
        class="fb-btn-primary"
        :disabled="submitting || !remainingValid"
      >
        {{ submitting ? t('feedback.submitting') : t('feedback.submit') }}
      </button>
    </div>
  </OverlayFrame>
</template>

<style scoped>
.fb-body {
  padding: 1.5rem 2rem 2rem;
  overflow-y: auto;
  flex: 1;
  color: rgba(255, 255, 255, 0.9);
  color-scheme: dark;
}

.fb-intro {
  margin: 0 0 1.1rem;
  font-size: 0.9rem;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.72);
}

.fb-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.fb-field {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.fb-label-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem;
}

.fb-label {
  font-size: 0.82rem;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.78);
}

.fb-count {
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.5);
  font-variant-numeric: tabular-nums;
}

.fb-categories {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.fb-cat-btn {
  flex: 1 1 110px;
  padding: 0.55rem 0.9rem;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  background: var(--surface-1);
  color: rgba(255, 255, 255, 0.72);
  font-size: 0.88rem;
  cursor: pointer;
  transition: border-color 0.15s, color 0.15s, background 0.15s;
}

.fb-cat-btn:hover {
  border-color: rgba(255, 255, 255, 0.32);
  color: #ffffff;
}

.fb-cat-btn.active {
  border-color: #4CAF50;
  background: rgba(76, 175, 80, 0.16);
  color: #ffffff;
}

.fb-textarea {
  width: 100%;
  padding: 0.75rem;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  background: var(--surface-1);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.92rem;
  line-height: 1.5;
  resize: vertical;
  min-height: 120px;
}

.fb-textarea:focus {
  outline: none;
  border-color: #4CAF50;
}

.fb-upload-row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.fb-file-hidden {
  display: none;
}

.fb-hint {
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.55);
}

.fb-preview {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-top: 0.35rem;
  padding: 0.5rem;
  border-radius: 8px;
  background: var(--surface-1);
  border: 1px solid rgba(255, 255, 255, 0.12);
}

.fb-preview-img {
  width: 72px;
  height: 54px;
  object-fit: cover;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.14);
}

.fb-preview-meta {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  min-width: 0;
}

.fb-preview-name {
  font-size: 0.82rem;
  color: rgba(255, 255, 255, 0.86);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fb-link-remove {
  align-self: flex-start;
  background: transparent;
  border: none;
  padding: 0;
  color: #ff8a80;
  font-size: 0.78rem;
  cursor: pointer;
}

.fb-link-remove:hover {
  text-decoration: underline;
}

.fb-context {
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 8px;
  padding: 0.65rem 0.9rem;
  background: var(--surface-1);
  font-size: 0.82rem;
}

.fb-context summary {
  cursor: pointer;
  color: rgba(255, 255, 255, 0.78);
  font-weight: 500;
}

.fb-context-list {
  display: grid;
  grid-template-columns: minmax(110px, auto) 1fr;
  gap: 0.3rem 0.75rem;
  margin-top: 0.7rem;
}

.fb-context-list dt {
  color: rgba(255, 255, 255, 0.55);
}

.fb-context-list dd {
  margin: 0;
  color: rgba(255, 255, 255, 0.86);
  word-break: break-word;
}

.fb-ua {
  font-size: 0.76rem;
  color: rgba(255, 255, 255, 0.7);
}

.fb-error {
  margin: 0;
  font-size: 0.85rem;
  color: #ff6b6b;
}

.fb-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.65rem;
  margin-top: 0.35rem;
}

.fb-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.65rem;
  padding: 0.9rem 2rem;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  background: var(--bg-base);
  flex-shrink: 0;
}

.fb-btn-primary {
  padding: 0.6rem 1.2rem;
  border: none;
  border-radius: 8px;
  background: #4CAF50;
  color: #ffffff;
  font-weight: 600;
  font-size: 0.9rem;
  cursor: pointer;
}

.fb-btn-primary:disabled {
  opacity: 0.55;
  cursor: default;
}

.fb-btn-secondary {
  padding: 0.55rem 1rem;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: transparent;
  color: rgba(255, 255, 255, 0.85);
  font-size: 0.88rem;
  cursor: pointer;
}

.fb-btn-secondary:hover {
  background: rgba(255, 255, 255, 0.08);
}

.fb-sent {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding: 0.5rem 0;
}

.fb-sent h2 {
  margin: 0;
  font-size: 1.15rem;
  color: #4CAF50;
}

.fb-sent p {
  margin: 0;
  font-size: 0.92rem;
  color: rgba(255, 255, 255, 0.85);
}

@media (max-width: 768px) {
  .fb-body {
    padding: 1rem 1.25rem 1.5rem;
  }
}
</style>
