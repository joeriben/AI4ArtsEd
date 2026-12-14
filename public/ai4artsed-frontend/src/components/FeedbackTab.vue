<!--
  Admin tab "Reports" / "Meldungen" in SettingsView.vue (option A).
  Visible only for signed-in admins (`labAuth.isAdmin`); deliberately carries
  no red CountBubble on the header gear icon in App.vue.
-->
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import OverlayFrame from './OverlayFrame.vue'
import {
  feedbackApi,
  type FeedbackCategory,
  type FeedbackReport,
  type FeedbackStatus,
} from '@/services/labApi'
import { formatAgreedAt } from '@/lib/termsVersion'

const STATUSES: FeedbackStatus[] = ['open', 'triaged', 'issue_created', 'resolved']
const CATEGORIES: FeedbackCategory[] = ['bug', 'usage', 'idea']

const { t, locale } = useI18n()

const reports = ref<FeedbackReport[]>([])
const counts = ref<Record<FeedbackStatus, number>>({
  open: 0,
  triaged: 0,
  issue_created: 0,
  resolved: 0,
})
const statusFilter = ref<FeedbackStatus | 'all'>('all')
const categoryFilter = ref<FeedbackCategory | 'all'>('all')
const loading = ref(false)
const loadError = ref<string | null>(null)

interface Draft {
  status: FeedbackStatus
  github_issue_url: string
  admin_note: string
  saving: boolean
  saved: boolean
  error: string | null
}
const drafts = ref<Record<number, Draft>>({})
const lightboxUrl = ref<string | null>(null)
const lightboxOpen = computed({
  get: () => lightboxUrl.value !== null,
  set: (v: boolean) => { if (!v) lightboxUrl.value = null },
})

const totalCount = computed(() =>
  STATUSES.reduce((acc, s) => acc + (counts.value[s] ?? 0), 0)
)

const visibleReports = computed(() =>
  reports.value.filter((r) => {
    if (statusFilter.value !== 'all' && r.status !== statusFilter.value) return false
    if (categoryFilter.value !== 'all' && r.category !== categoryFilter.value) return false
    return true
  })
)

function ensureDraft(r: FeedbackReport): Draft {
  if (!drafts.value[r.id]) {
    drafts.value[r.id] = {
      status: r.status,
      github_issue_url: r.github_issue_url ?? '',
      admin_note: r.admin_note ?? '',
      saving: false,
      saved: false,
      error: null,
    }
  }
  return drafts.value[r.id]!
}

function syncDrafts(list: FeedbackReport[]): void {
  const next: Record<number, Draft> = {}
  for (const r of list) {
    next[r.id] = {
      status: r.status,
      github_issue_url: r.github_issue_url ?? '',
      admin_note: r.admin_note ?? '',
      saving: false,
      saved: false,
      error: null,
    }
  }
  drafts.value = next
}

async function load(): Promise<void> {
  loading.value = true
  loadError.value = null
  try {
    const { data } = await feedbackApi.list()
    reports.value = data.reports ?? []
    counts.value = {
      open: data.counts?.open ?? 0,
      triaged: data.counts?.triaged ?? 0,
      issue_created: data.counts?.issue_created ?? 0,
      resolved: data.counts?.resolved ?? 0,
    }
    syncDrafts(reports.value)
  } catch {
    loadError.value = t('feedback.admin.loadFailed')
  } finally {
    loading.value = false
  }
}

async function save(r: FeedbackReport): Promise<void> {
  const d = ensureDraft(r)
  if (d.saving) return
  d.saving = true
  d.saved = false
  d.error = null
  try {
    const { data } = await feedbackApi.update(r.id, {
      status: d.status,
      github_issue_url: d.github_issue_url.trim() || null,
      admin_note: d.admin_note.trim() || null,
    })
    const updated = data.report
    const prevStatus = r.status
    const idx = reports.value.findIndex((item) => item.id === r.id)
    if (idx >= 0) reports.value[idx] = updated
    if (prevStatus !== updated.status) {
      counts.value[prevStatus] = Math.max(0, (counts.value[prevStatus] ?? 0) - 1)
      counts.value[updated.status] = (counts.value[updated.status] ?? 0) + 1
    }
    d.status = updated.status
    d.github_issue_url = updated.github_issue_url ?? ''
    d.admin_note = updated.admin_note ?? ''
    d.saved = true
  } catch (e: any) {
    const code = e?.response?.data?.error
    d.error = code === 'invalid_github_issue_url'
      ? t('feedback.admin.invalidIssueUrl')
      : t('feedback.admin.saveFailed')
  } finally {
    d.saving = false
  }
}

function formattedTime(iso: string | null): string {
  const parts = formatAgreedAt(iso, locale.value)
  return parts ? `${parts.date}, ${parts.time}` : (iso ?? '')
}

function reporterLabel(r: FeedbackReport): string {
  if (r.user_display_name && r.user_identifier && r.user_display_name !== r.user_identifier) {
    return `${r.user_display_name} (${r.user_identifier})`
  }
  return r.user_display_name || r.user_identifier || t('feedback.admin.reporterRemoved')
}

function screenshotSrc(r: FeedbackReport): string {
  return feedbackApi.screenshotUrl(r.id)
}

function openScreenshot(r: FeedbackReport): void {
  lightboxUrl.value = screenshotSrc(r)
}

onMounted(() => { void load() })
</script>

<template>
  <div class="fb-admin">
    <div class="fb-admin-head">
      <div>
        <h2>{{ t('feedback.admin.title') }}</h2>
        <p class="fb-admin-help">{{ t('feedback.admin.help') }}</p>
      </div>
      <button type="button" class="fb-refresh-btn" :disabled="loading" @click="load">
        {{ t('feedback.admin.refresh') }}
      </button>
    </div>

    <div class="fb-filters">
      <div class="fb-status-pills" role="tablist">
        <button
          type="button"
          class="fb-pill"
          :class="{ active: statusFilter === 'all' }"
          @click="statusFilter = 'all'"
        >
          {{ t('feedback.admin.filterAll') }} ({{ totalCount }})
        </button>
        <button
          v-for="s in STATUSES"
          :key="s"
          type="button"
          class="fb-pill"
          :class="{ active: statusFilter === s }"
          @click="statusFilter = s"
        >
          {{ t(`feedback.admin.statuses.${s}`) }} ({{ counts[s] ?? 0 }})
        </button>
      </div>

      <label class="fb-cat-filter">
        <span>{{ t('feedback.categoryLabel') }}</span>
        <select v-model="categoryFilter">
          <option value="all">{{ t('feedback.admin.filterAll') }}</option>
          <option v-for="c in CATEGORIES" :key="c" :value="c">
            {{ t(`feedback.categories.${c}`) }}
          </option>
        </select>
      </label>
    </div>

    <p v-if="loading && reports.length === 0" class="fb-state">{{ t('feedback.admin.loading') }}</p>
    <p v-else-if="loadError" class="fb-error">{{ loadError }}</p>
    <p v-else-if="visibleReports.length === 0" class="fb-state">{{ t('feedback.admin.empty') }}</p>

    <div v-else class="fb-list">
      <article v-for="r in visibleReports" :key="r.id" class="fb-card">
        <header class="fb-card-head">
          <div class="fb-badges">
            <span class="fb-id">#{{ r.id }}</span>
            <span class="fb-badge fb-badge-cat">{{ t(`feedback.categories.${r.category}`) }}</span>
            <span class="fb-badge" :class="`fb-badge-${r.status}`">
              {{ t(`feedback.admin.statuses.${r.status}`) }}
            </span>
          </div>
          <span class="fb-time">{{ formattedTime(r.created_at) }}</span>
        </header>

        <div class="fb-meta">
          <span><strong>{{ t('feedback.admin.reporter') }}:</strong> {{ reporterLabel(r) }}</span>
          <span><strong>{{ t('feedback.admin.course') }}:</strong> {{ r.course_name || t('feedback.admin.ownUse') }}</span>
        </div>

        <p class="fb-message">{{ r.message }}</p>

        <div v-if="r.has_screenshot" class="fb-shot">
          <button type="button" class="fb-shot-btn" @click="openScreenshot(r)">
            <img :src="screenshotSrc(r)" :alt="t('feedback.admin.screenshotOpen')" class="fb-shot-thumb" />
            <span>{{ t('feedback.admin.screenshotOpen') }}</span>
          </button>
        </div>

        <details v-if="r.context && Object.keys(r.context).length > 0" class="fb-ctx">
          <summary>{{ t('feedback.contextSummary') }}</summary>
          <dl class="fb-ctx-list">
            <template v-if="r.context.path">
              <dt>{{ t('feedback.contextFields.path') }}</dt>
              <dd>{{ r.context.path }}</dd>
            </template>
            <template v-if="r.context.view_type">
              <dt>{{ t('feedback.contextFields.viewType') }}</dt>
              <dd>{{ r.context.view_type }}</dd>
            </template>
            <template v-if="r.context.safety_level">
              <dt>{{ t('feedback.contextFields.safetyLevel') }}</dt>
              <dd>{{ r.context.safety_level }}</dd>
            </template>
            <template v-if="r.context.active_models?.length">
              <dt>{{ t('feedback.contextFields.activeModels') }}</dt>
              <dd>{{ r.context.active_models.join(', ') }}</dd>
            </template>
            <template v-if="r.context.last_run_id">
              <dt>{{ t('feedback.contextFields.lastRunId') }}</dt>
              <dd>{{ r.context.last_run_id }}</dd>
            </template>
            <template v-if="r.context.viewport">
              <dt>{{ t('feedback.contextFields.viewport') }}</dt>
              <dd>{{ r.context.viewport }}</dd>
            </template>
            <template v-if="r.context.locale">
              <dt>{{ t('feedback.contextFields.locale') }}</dt>
              <dd>{{ r.context.locale }}</dd>
            </template>
            <template v-if="r.context.user_agent">
              <dt>{{ t('feedback.contextFields.userAgent') }}</dt>
              <dd>{{ r.context.user_agent }}</dd>
            </template>
          </dl>
        </details>

        <form class="fb-triage" @submit.prevent="save(r)">
          <div class="fb-triage-row">
            <label class="fb-triage-field fb-triage-status">
              <span>{{ t('feedback.admin.statusLabel') }}</span>
              <select v-model="ensureDraft(r).status">
                <option v-for="s in STATUSES" :key="s" :value="s">
                  {{ t(`feedback.admin.statuses.${s}`) }}
                </option>
              </select>
            </label>

            <label class="fb-triage-field fb-triage-url">
              <span>{{ t('feedback.admin.githubIssueLabel') }}</span>
              <div class="fb-url-wrap">
                <input
                  v-model="ensureDraft(r).github_issue_url"
                  type="url"
                  :placeholder="t('feedback.admin.githubIssuePlaceholder')"
                />
                <a
                  v-if="r.github_issue_url"
                  :href="r.github_issue_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="fb-issue-link"
                >
                  {{ t('feedback.admin.openIssue') }}
                </a>
              </div>
            </label>
          </div>

          <label class="fb-triage-field">
            <span>{{ t('feedback.admin.noteLabel') }}</span>
            <textarea
              v-model="ensureDraft(r).admin_note"
              rows="2"
              :placeholder="t('feedback.admin.notePlaceholder')"
            />
          </label>

          <div class="fb-triage-actions">
            <button type="submit" class="fb-save-btn" :disabled="ensureDraft(r).saving">
              {{ ensureDraft(r).saving ? t('feedback.admin.saving') : t('feedback.admin.save') }}
            </button>
            <span v-if="ensureDraft(r).saved" class="fb-saved">{{ t('feedback.admin.saved') }}</span>
            <span v-if="ensureDraft(r).error" class="fb-error">{{ ensureDraft(r).error }}</span>
          </div>
        </form>
      </article>
    </div>

    <OverlayFrame v-model="lightboxOpen" :title="t('feedback.screenshotLabel')">
      <div class="fb-lightbox">
        <img v-if="lightboxUrl" :src="lightboxUrl" :alt="t('feedback.screenshotLabel')" />
      </div>
    </OverlayFrame>
  </div>
</template>

<style scoped>
.fb-admin {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  color: rgba(255, 255, 255, 0.9);
}

.fb-admin-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.fb-admin-head h2 {
  margin: 0 0 0.25rem;
  font-size: 1.15rem;
  color: #ffffff;
}

.fb-admin-help {
  margin: 0;
  font-size: 0.85rem;
  color: rgba(255, 255, 255, 0.65);
}

.fb-refresh-btn {
  padding: 0.45rem 0.9rem;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: var(--surface-2);
  color: rgba(255, 255, 255, 0.85);
  font-size: 0.84rem;
  cursor: pointer;
}

.fb-refresh-btn:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.1);
}

.fb-filters {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.fb-status-pills {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.fb-pill {
  padding: 0.35rem 0.7rem;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.15);
  background: var(--surface-1);
  color: rgba(255, 255, 255, 0.72);
  font-size: 0.8rem;
  cursor: pointer;
}

.fb-pill.active {
  border-color: #4CAF50;
  background: rgba(76, 175, 80, 0.16);
  color: #ffffff;
}

.fb-cat-filter {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.7);
}

.fb-cat-filter select {
  padding: 0.35rem 0.55rem;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: var(--surface-1);
  color: #ffffff;
  font-size: 0.82rem;
}

.fb-state {
  font-size: 0.9rem;
  color: rgba(255, 255, 255, 0.65);
  padding: 1rem 0;
}

.fb-list {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.fb-card {
  background: var(--surface-1);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 8px;
  padding: 1rem 1.15rem;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
}

.fb-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.fb-badges {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-wrap: wrap;
}

.fb-id {
  font-weight: 700;
  font-size: 0.88rem;
  color: rgba(255, 255, 255, 0.88);
}

.fb-badge {
  font-size: 0.75rem;
  padding: 0.18rem 0.5rem;
  border-radius: 4px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: rgba(255, 255, 255, 0.85);
}

.fb-badge-cat {
  background: rgba(255, 255, 255, 0.06);
}

.fb-badge-open {
  border-color: rgba(255, 183, 77, 0.5);
  background: rgba(255, 183, 77, 0.14);
}

.fb-badge-triaged {
  border-color: rgba(100, 181, 246, 0.5);
  background: rgba(100, 181, 246, 0.14);
}

.fb-badge-issue_created {
  border-color: rgba(179, 136, 255, 0.5);
  background: rgba(179, 136, 255, 0.14);
}

.fb-badge-resolved {
  border-color: rgba(76, 175, 80, 0.5);
  background: rgba(76, 175, 80, 0.16);
}

.fb-time {
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.55);
}

.fb-meta {
  display: flex;
  gap: 1.25rem;
  flex-wrap: wrap;
  font-size: 0.82rem;
  color: rgba(255, 255, 255, 0.72);
}

.fb-message {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 0.92rem;
  line-height: 1.55;
  color: rgba(255, 255, 255, 0.92);
}

.fb-shot-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.4rem 0.7rem;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.15);
  background: var(--surface-2);
  color: rgba(255, 255, 255, 0.85);
  font-size: 0.8rem;
  cursor: pointer;
}

.fb-shot-thumb {
  width: 56px;
  height: 40px;
  object-fit: cover;
  border-radius: 4px;
}

.fb-ctx {
  font-size: 0.8rem;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding-top: 0.55rem;
}

.fb-ctx summary {
  cursor: pointer;
  color: rgba(255, 255, 255, 0.68);
}

.fb-ctx-list {
  display: grid;
  grid-template-columns: minmax(110px, auto) 1fr;
  gap: 0.25rem 0.75rem;
  margin-top: 0.5rem;
}

.fb-ctx-list dt {
  color: rgba(255, 255, 255, 0.5);
}

.fb-ctx-list dd {
  margin: 0;
  color: rgba(255, 255, 255, 0.82);
  word-break: break-word;
}

.fb-triage {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding-top: 0.7rem;
}

.fb-triage-row {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.fb-triage-field {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.68);
}

.fb-triage-status {
  flex: 0 0 180px;
}

.fb-triage-url {
  flex: 1 1 280px;
}

.fb-url-wrap {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.fb-triage select,
.fb-triage input,
.fb-triage textarea {
  width: 100%;
  padding: 0.45rem 0.6rem;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  background: var(--bg-base);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.84rem;
}

.fb-issue-link {
  flex: 0 0 auto;
  font-size: 0.8rem;
  color: #4CAF50;
  text-decoration: none;
  white-space: nowrap;
}

.fb-issue-link:hover {
  text-decoration: underline;
}

.fb-triage-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.fb-save-btn {
  padding: 0.45rem 0.95rem;
  border: none;
  border-radius: 6px;
  background: #4CAF50;
  color: #ffffff;
  font-size: 0.84rem;
  font-weight: 600;
  cursor: pointer;
}

.fb-save-btn:disabled {
  opacity: 0.55;
  cursor: default;
}

.fb-saved {
  font-size: 0.82rem;
  color: #66BB6A;
}

.fb-error {
  font-size: 0.82rem;
  color: #ff6b6b;
}

.fb-lightbox {
  padding: 1rem;
  display: flex;
  justify-content: center;
  align-items: center;
  overflow: auto;
}

.fb-lightbox img {
  max-width: 100%;
  max-height: 75vh;
  border-radius: 6px;
}
</style>
