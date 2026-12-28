<template>
  <div id="app" :style="figureTintStyle">
    <!-- Header with Mode Selection -->
    <header class="app-header">
      <div class="header-content">
        <div class="header-left">
          <a href="https://www.ucdcae.fau.de/" target="_blank" rel="noopener noreferrer" class="header-logo-link">
            <img src="/logos/unesco_chair.png" alt="UNESCO Chair" class="header-logo" />
          </a>
          <span class="app-title"><span style="color:#667eea">U</span><span style="color:#e91e63">C</span><span style="color:#7C4DFF">D</span><span style="color:#FF6F00">C</span><span style="color:#4CAF50">A</span><span style="color:#00BCD4">E</span> <span style="color:#667eea">A</span><span style="color:#e91e63">I</span> <span style="color:#7C4DFF">L</span><span style="color:#FF6F00">A</span><span style="color:#4CAF50">B</span></span>
          <!-- Whom this device is signed in as: a course, the own use, or a
               place; never a person's name (the header is on the projector). -->
          <SignInField />
          <!-- The place of help's mask: empty, and as large as the mask that
               stands on it (components/ChatOverlay.vue measures it). -->
          <span v-if="signedIn" class="figure-home" data-figure-home aria-hidden="true"></span>
        </div>

        <div class="header-center">
          <!-- The mode selector is never gated by what the platform is doing.
               It was, from 2026-03-22 until 2026-08-15: every button here was
               set to pointer-events:none while a generation ran, on the idea
               that a device may hold one inference at a time. That is the GPU
               service's business and the backend's per-device slot, both of
               which already refuse a second run and say so. Up here it only
               ever produced a dead menu — and, because the settings and
               language links were exempt, a room somebody could walk into and
               not back out of. Nothing in this header may depend on run state
               again: a flag that can be left standing must not be able to take
               the way out with it. -->
          <div v-if="signedIn" class="mode-selector">
            <router-link to="/" class="mode-button" active-class="active">
              <span class="mode-icon">
                <svg xmlns="http://www.w3.org/2000/svg" height="24" viewBox="0 -960 960 960" width="24" fill="currentColor">
                  <path d="M240-200h120v-240h240v240h120v-360L480-740 240-560v360Zm-80 80v-480l320-240 320 240v480H520v-240h-80v240H160Zm320-350Z"/>
                </svg>
              </span>
            </router-link>
            <router-link to="/together" class="mode-button" active-class="active" :title="$t('resona.title')">
              <span class="mode-icon">
                <svg xmlns="http://www.w3.org/2000/svg" height="24" viewBox="0 -960 960 960" width="24" fill="currentColor">
                  <path d="M40-160v-160q0-34 23.5-57t56.5-23h131q20 0 38 10t29 27q29 39 71.5 61t90.5 22q49 0 91.5-22t70.5-61q13-17 30.5-27t36.5-10h131q34 0 57 23t23 57v160H640v-91q-35 25-75.5 38T480-200q-43 0-84-13.5T320-252v92H40Zm440-160q-38 0-72-17.5T351-386q-17-25-42.5-39.5T253-440q22-37 93-58.5T480-520q63 0 134 21.5t93 58.5q-29 0-55 14.5T609-386q-22 32-56 49t-73 17ZM160-440q-50 0-85-35t-35-85q0-51 35-85.5t85-34.5q51 0 85.5 34.5T280-560q0 50-34.5 85T160-440Zm640 0q-50 0-85-35t-35-85q0-51 35-85.5t85-34.5q51 0 85.5 34.5T920-560q0 50-34.5 85T800-440ZM480-560q-50 0-85-35t-35-85q0-51 35-85.5t85-34.5q51 0 85.5 34.5T600-680q0 50-34.5 85T480-560Z"/>
                </svg>
              </span>
            </router-link>
            <router-link to="/challenge" class="mode-button" :class="{ active: $route.path === '/challenge' || $route.path === '/contesting' }" :title="$t('persona.title')">
              <span class="mode-icon">
                <svg xmlns="http://www.w3.org/2000/svg" height="24" viewBox="0 -960 960 960" width="24" fill="currentColor">
                  <path d="M160-360q-50 0-85-35t-35-85q0-50 35-85t85-35v-80q0-33 23.5-56.5T240-760h120q0-50 35-85t85-35q50 0 85 35t35 85h120q33 0 56.5 23.5T800-680v80q50 0 85 35t35 85q0 50-35 85t-85 35v160q0 33-23.5 56.5T720-120H240q-33 0-56.5-23.5T160-200v-160Zm200-80q25 0 42.5-17.5T420-500q0-25-17.5-42.5T360-560q-25 0-42.5 17.5T300-500q0 25 17.5 42.5T360-440Zm240 0q25 0 42.5-17.5T660-500q0-25-17.5-42.5T600-560q-25 0-42.5 17.5T540-500q0 25 17.5 42.5T600-440ZM320-280h320v-80H320v80Zm-80 80h480v-480H240v480Zm240-240Z"/>
                </svg>
              </span>
            </router-link>
            <router-link to="/x2x-flow" class="mode-button" active-class="active" :title="$t('x2xFlow.modeTitle')">
              <span class="mode-icon">
                <svg xmlns="http://www.w3.org/2000/svg" height="24" viewBox="0 -960 960 960" width="24" fill="currentColor">
                  <path d="M750-614q-27 27-62 41t-70 14q-35 0-69-13.5T488-614l-75-75q-15-15-34-22.5t-39-7.5q-20 0-39 7.5T267-689l-75 75-57-57 75-75q27-27 61-40.5t69-13.5q35 0 68.5 13.5T469-746l75 75q16 16 35 23.5t39 7.5q20 0 39.5-7.5T693-671l75-75 57 57-75 75Zm0 200q-27 27-61.5 40.5T619-360q-35 0-69.5-13.5T488-414l-75-75q-15-15-34-22.5t-39-7.5q-20 0-39 7.5T267-489l-75 75-57-56 75-76q27-27 61-40.5t69-13.5q35 0 68.5 13.5T469-546l75 75q16 16 35 23.5t39 7.5q20 0 39.5-7.5T693-471l75-75 57 57-75 75Zm-1 200q-27 27-61 40.5T619-160q-35 0-69.5-13.5T488-214l-76-75q-15-15-34-22.5t-39-7.5q-20 0-39 7.5T266-289l-75 75-56-56 75-76q27-27 61-40.5t69-13.5q35 0 68.5 13.5T469-346l75 75q16 16 35.5 23.5T619-240q20 0 39-7.5t35-23.5l75-75 56 57-75 75Z"/>
                </svg>
              </span>
            </router-link>
            <router-link to="/latent-lab" class="mode-button" :class="{ active: $route.path.startsWith('/latent-lab') || $route.path === '/direct' }" title="Latent Lab">
              <span class="mode-icon">
                <svg xmlns="http://www.w3.org/2000/svg" height="24" viewBox="0 -960 960 960" width="24" fill="currentColor">
                  <path d="M200-120v-80h200v-80q-83 0-141.5-58.5T200-480q0-61 33.5-111t90.5-73q8-34 35.5-55t62.5-21l-22-62 38-14-14-36 76-28 12 38 38-14 110 300-38 14 14 38-76 28-12-38-38 14-24-66q-15 14-34.5 21t-39.5 5q-22-2-41-13.5T338-582q-27 16-42.5 43T280-480q0 50 35 85t85 35h320v80H520v80h240v80H200Zm346-458 36-14-68-188-38 14 70 188Zm-126-22q17 0 28.5-11.5T460-640q0-17-11.5-28.5T420-680q-17 0-28.5 11.5T380-640q0 17 11.5 28.5T420-600Zm126 22Zm-126-62Zm0 0Z"/>
                </svg>
              </span>
            </router-link>
            <router-link to="/canvas" class="mode-button" active-class="active" title="Canvas Workflow">
              <span class="mode-icon">
                <svg xmlns="http://www.w3.org/2000/svg" height="24" viewBox="0 0 24 24" width="24" fill="currentColor">
                  <path d="M22 11V3h-7v3H9V3H2v8h7V8h2v10h4v3h7v-8h-7v3h-2V8h2v3z"/>
                </svg>
              </span>
            </router-link>
          </div>
        </div>

        <div class="header-right">
          <!-- Without a sign-in the row holds the language and the legal
               notices, and nothing else (2026-11-15): every other page needs
               a sign-in, and the settings, the documentation, the voice, the
               background tone and the conditions of the session belong to
               them. -->
          <nav class="header-nav-links">
            <!-- The quick guide (components/help/QuickGuideWindow.vue). Help is
                 not here: it is the mask on the page (ChatOverlay). -->
            <button
              v-if="signedIn"
              type="button"
              class="nav-link guide-link"
              :class="{ open: quickGuide.open }"
              :title="$t('trashy.quickGuideTab')"
              :aria-label="$t('trashy.quickGuideTab')"
              :aria-expanded="quickGuide.open"
              @click="quickGuide.open = !quickGuide.open"
            >
              <svg xmlns="http://www.w3.org/2000/svg" height="24" viewBox="0 -960 960 960" width="24" fill="currentColor">
                <path d="M478-240q21 0 35.5-14.5T528-290q0-21-14.5-35.5T478-340q-21 0-35.5 14.5T428-290q0 21 14.5 35.5T478-240Zm-36-154h74q0-33 7.5-52t42.5-52q26-26 41-49.5t15-56.5q0-56-41-86t-97-30q-57 0-92.5 30T342-618l66 26q5-18 22.5-39t53.5-21q32 0 48 17.5t16 38.5q0 20-12 37.5T506-526q-44 39-54 59t-10 73Zm38 314q-83 0-156-31.5T197-197q-54-54-85.5-127T80-480q0-83 31.5-156T197-763q54-54 127-85.5T480-880q83 0 156 31.5T763-763q54 54 85.5 127T880-480q0 83-31.5 156T763-197q-54 54-127 85.5T480-80Zm0-80q134 0 227-93t93-227q0-134-93-227t-227-93q-134 0-227 93t-93 227q0 134 93 227t227 93Zm0-320Z"/>
              </svg>
            </button>
            <!-- For the admin, the number of date requests that wait
                 (2026-11-22, stores/dateRequests.ts). -->
            <button v-if="signedIn" class="nav-link settings-link" :title="settingsTitle" @click="showSettings = true">
              <svg xmlns="http://www.w3.org/2000/svg" height="20" viewBox="0 -960 960 960" width="20" fill="currentColor">
                <path d="m370-80-16-128q-13-5-24.5-12T307-235l-119 50L78-375l103-78q-1-7-1-13.5v-27q0-6.5 1-13.5L78-585l110-190 119 50q11-8 23-15t24-12l16-128h220l16 128q13 5 24.5 12t22.5 15l119-50 110 190-103 78q1 7 1 13.5v27q0 6.5-2 13.5l103 78-110 190-118-50q-11 8-23 15t-24 12L590-80H370Zm70-80h79l14-106q31-8 57.5-23.5T639-327l99 41 39-68-86-65q5-14 7-29.5t2-31.5q0-16-2-31.5t-7-29.5l86-65-39-68-99 42q-22-23-48.5-38.5T533-694l-13-106h-79l-14 106q-31 8-57.5 23.5T321-633l-99-41-39 68 86 64q-5 15-7 30t-2 32q0 16 2 31t7 30l-86 65 39 68 99-42q22 23 48.5 38.5T427-266l13 106Zm42-180q58 0 99-41t41-99q0-58-41-99t-99-41q-59 0-99.5 41T342-480q0 58 40.5 99t99.5 41Zm-2-140Z"/>
              </svg>
              <CountBubble v-if="waitingRequests > 0" :n="waitingRequests" />
            </button>
            <div class="lang-dropdown" ref="langDropdownRef">
              <button @click="langMenuOpen = !langMenuOpen" class="nav-link lang-toggle" :title="$t('nav.language')">
                {{ currentLanguage.toUpperCase() }} <span class="lang-caret">&#9662;</span>
              </button>
              <div v-if="langMenuOpen" class="header-menu">
                <button
                  v-for="lang in SUPPORTED_LANGUAGES"
                  :key="lang.code"
                  class="header-menu-option"
                  :class="{ active: currentLanguage === lang.code }"
                  @click="selectLanguage(lang.code)"
                >
                  {{ lang.label }}
                </button>
              </div>
            </div>
            <!-- The voice, on or off, for everything that speaks here. -->
            <button
              v-if="signedIn"
              class="nav-link voice-toggle"
              :class="{ off: !userPreferences.voiceChat }"
              :title="userPreferences.voiceChat ? $t('nav.voiceOff') : $t('nav.voiceOn')"
              :aria-label="userPreferences.voiceChat ? $t('nav.voiceOff') : $t('nav.voiceOn')"
              :aria-pressed="userPreferences.voiceChat"
              @click="toggleVoiceChat"
            >
              <svg v-if="userPreferences.voiceChat" xmlns="http://www.w3.org/2000/svg" height="20" viewBox="0 -960 960 960" width="20" fill="currentColor">
                <path d="M560-131v-82q90-26 145-100t55-168q0-94-55-168T560-749v-82q124 28 202 125.5T840-481q0 127-78 224.5T560-131ZM120-360v-240h160l200-200v640L280-360H120Zm440 40v-322q47 22 73.5 66t26.5 96q0 51-26.5 94.5T560-320ZM400-606l-86 86H200v80h114l86 86v-252ZM300-480Z"/>
              </svg>
              <svg v-else xmlns="http://www.w3.org/2000/svg" height="20" viewBox="0 -960 960 960" width="20" fill="currentColor">
                <path d="M792-56 671-177q-25 16-53 27.5T560-131v-82q14-5 27.5-10t25.5-12L480-368v208L280-360H120v-240h128L56-792l56-56 736 736-56 56Zm-8-232-58-58q17-31 25.5-65t8.5-70q0-94-55-168T560-749v-82q124 28 202 125.5T840-481q0 53-14.5 102T784-288ZM650-422l-90-90v-130q47 22 73.5 66t26.5 96q0 15-2.5 29.5T650-422ZM480-592 376-696l104-104v208Zm-80 238v-94l-72-72H200v80h114l86 86Zm-36-130Z"/>
              </svg>
            </button>
            <div class="legal-dropdown" ref="legalDropdownRef">
              <button @click="legalMenuOpen = !legalMenuOpen" class="nav-link nav-link-text" :title="$t('nav.impressum')">
                §
              </button>
              <div v-if="legalMenuOpen" class="header-menu legal-menu">
                <button class="header-menu-option" @click="openImpressum">{{ $t('nav.impressum') }}</button>
                <button class="header-menu-option" @click="openDatenschutz">{{ $t('nav.privacy') }}</button>
                <template v-if="signedIn">
                  <button
                    v-for="page in ['welcome', 'news', 'license']"
                    :key="page"
                    class="header-menu-option"
                    @click="openAbout(page)"
                  >{{ $t(`docs.tabs.${page}`) }}</button>
                </template>
              </div>
            </div>
            <div v-if="signedIn" class="bg-dropdown" ref="bgDropdownRef">
              <button @click="bgMenuOpen = !bgMenuOpen" class="nav-link bg-toggle" :title="$t('nav.background')">
                <span class="bg-swatch" :style="{ background: userPreferences.currentTint().base }"></span>
                <span class="lang-caret">&#9662;</span>
              </button>
              <div v-if="bgMenuOpen" class="bg-menu">
                <div class="bg-grid">
                  <span class="bg-grid-corner">{{ $t('backgroundTint.darkness') }}</span>
                  <span v-for="h in BACKGROUND_HUES" :key="h.id" class="bg-grid-head">
                    {{ $t(`backgroundTint.hue.${h.id}`) }}
                  </span>

                  <span class="bg-grid-label">{{ $t('backgroundTint.level.pure') }}</span>
                  <button
                    class="bg-cell bg-cell-wide"
                    :class="{ active: userPreferences.backgroundTint === 'pure' }"
                    :style="{ background: findTint('pure').base }"
                    :title="$t('backgroundTint.level.pure')"
                    @click="selectBackgroundTint('pure')"
                  ></button>

                  <template v-for="level in BACKGROUND_LEVELS" :key="level.id">
                    <span class="bg-grid-label">{{ $t(`backgroundTint.level.${level.id}`) }}</span>
                    <button
                      v-for="tint in tintsOfLevel(level.id)"
                      :key="tint.id"
                      class="bg-cell"
                      :class="{ active: userPreferences.backgroundTint === tint.id }"
                      :style="{ background: tint.base }"
                      :title="`${$t(`backgroundTint.level.${level.id}`)} · ${$t(`backgroundTint.hue.${tint.hueId}`)}`"
                      @click="selectBackgroundTint(tint.id)"
                    ></button>
                  </template>
                </div>
              </div>
            </div>
            <!-- The standing conditions of the session, at the far end of the
                 row: what the card draws and what it costs, the DSGVO setting
                 and the filter that holds. The fields are operated, this is
                 only read — so it closes the row rather than opening it. -->
            <PolicyChips v-if="signedIn" />
          </nav>
        </div>
      </div>
    </header>

    <div class="app-content">
      <router-view />
    </div>

    <!-- The one mask: help, on every page. -->
    <ChatOverlay v-if="signedIn" :figure-label="t('figure.help')" />
    <QuickGuideWindow v-if="signedIn" v-model="quickGuide.open" />
    <FooterGallery v-if="signedIn && route.path !== '/'" />

    <!-- Global overlays -->
    <PlaceSignInEnded />

    <!-- Modals -->
    <!-- The settings, as a layer over whatever page is open:
         the page keeps its state, and closing the layer is standing on it
         again. Full size, because the settings' tables have the width of a
         page; they bring their own head, so the frame draws none. -->
    <OverlayFrame v-model="showSettings" size="full">
      <div class="settings-layer">
        <SettingsView @close="showSettings = false" />
      </div>
    </OverlayFrame>
    <!-- The pages of the course leaders, as a layer like the settings
         (2026-11-22): the course overview and a course. They move between
         each other inside the layer. The admin's functions are tabs of the
         settings. -->
    <OverlayFrame v-model="showLeaderLayer" size="full">
      <div v-if="leaderLayer.view" class="settings-layer">
        <EducatorDashboard v-if="leaderLayer.view.name === 'dashboard'" />
        <CourseEditor v-else-if="leaderLayer.view.name === 'course'"
                      :key="leaderLayer.view.id" :course-id="leaderLayer.view.id" />
      </div>
    </OverlayFrame>
    <ImpressumModal v-model="showImpressum" />
    <DatenschutzModal v-model="showDatenschutz" />
    <FeedbackModal v-if="signedIn && labAuth.isEducator" />
    <!-- The model profile, one for the whole platform; every place that names
         a model opens it (composables/useModelSteckbrief.ts). -->
    <ModelSteckbrief />
    <!-- Every model's name on the platform opens the model's card. -->
    <ModelNameLayer v-if="signedIn" />
  </div>
</template>

<script setup lang="ts">
/**
 * App.vue - Main application component
 *
 * Uses Vue Router to render different views:
 * - / (home): Legacy execution interface
 * - /select: Phase 1 Property Quadrants selection interface
 * - /about: About page
 *
 * ChatOverlay is mounted here as a global component for interactive LLM help.
 */
import { computed, ref, onMounted, onUnmounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { isPublicRoute } from './router'
import { layerPiece } from './lib/layerPiece'
import { useLeaderLayerStore, type LeaderView } from './stores/leaderLayer'
import { useFeedbackModalStore } from './stores/feedbackModal'
import ChatOverlay from './components/ChatOverlay.vue'
import QuickGuideWindow from './components/help/QuickGuideWindow.vue'
import OverlayFrame from './components/OverlayFrame.vue'
import FooterGallery from './components/FooterGallery.vue'
import PlaceSignInEnded from './components/PlaceSignInEnded.vue'
import ImpressumModal from './components/ImpressumModal.vue'
import DatenschutzModal from './components/DatenschutzModal.vue'
import FeedbackModal from './components/FeedbackModal.vue'
import ModelSteckbrief from './components/ModelSteckbrief.vue'
import ModelNameLayer from './components/ModelNameLayer.vue'
import PolicyChips from './components/PolicyChips.vue'
import SignInField from './components/SignInField.vue'
import { useQuickGuideStore } from './stores/quickGuide'
import CountBubble from './components/CountBubble.vue'
import {
  useUserPreferencesStore,
  BACKGROUND_TINTS,
  BACKGROUND_LEVELS,
  BACKGROUND_HUES,
  findTint
} from './stores/userPreferences'
import { useSafetyLevelStore } from './stores/safetyLevel'
import { useUiModeStore } from './stores/uiMode'
import { useLabAuthStore } from './stores/labAuth'
import { useDateRequestsStore } from './stores/dateRequests'
import { SUPPORTED_LANGUAGES, type SupportedLanguage } from './i18n'
import { primeSpeech } from './composables/useSpeech'

// Loaded when a layer opens (lib/layerPiece.ts).
const SettingsView = layerPiece(() => import('./views/SettingsView.vue'), '/settings')
const EducatorDashboard = layerPiece(() => import('./views/educator/EducatorDashboard.vue'), '/educator')
const CourseEditor = layerPiece(() => import('./views/educator/CourseEditor.vue'), '/educator')

const { locale, t } = useI18n()
const safetyStore = useSafetyLevelStore()
if (!safetyStore.loaded) safetyStore.fetchLevel()
const uiModeStore = useUiModeStore()
if (!uiModeStore.loaded) uiModeStore.fetchMode()
const route = useRoute()
const router = useRouter()

/**
 * Every page but the start page, the sign-in, the imprint and the privacy
 * notice needs a sign-in (2026-11-15, router/index.ts). Without one the
 * header shows the sign-in, the language and the legal notices; the help and
 * the gallery of the page foot belong to the pages behind the sign-in.
 */
const labAuth = useLabAuthStore()
const signedIn = computed(() => labAuth.user !== null)

// A sign-in that ends while a page stands open (stores/labAuth.ts,
// `sessionLost`) leaves a page that needs one with nothing it may ask the
// server; the sign-in page takes its place and leads back afterwards.
watch(() => labAuth.sessionLost, () => {
  if (isPublicRoute(route)) return
  void router.push({ name: 'login', query: { redirect: route.fullPath } })
})
// The end of a place's sign-in is learned by its own check
// (`checkPlaceSession`), which keeps the account on the page; reading the
// session again ends it here as well.
watch(() => labAuth.endedPlace, (place) => {
  if (place !== null) void labAuth.fetchMe()
})

/**
 * The settings are a layer, not a page (since 2026-09-17). The gear opens it
 * over whatever is on screen. The address /settings still works — bookmarks
 * and handouts carry it — and opens the same layer over the start page; closing
 * it there takes the address back to /. A navigation from inside the layer
 * (the two dev pages in the tab "Minigame Demo") leaves the layer behind, so
 * the layer goes with it. The password prompt cancelled closes it too: without
 * the password there is nothing in it.
 */
const showSettings = ref(false)
watch(() => route.name, (name) => {
  if (name === 'settings') showSettings.value = true
}, { immediate: true })
watch(() => route.fullPath, () => {
  if (route.name !== 'settings') showSettings.value = false
})
watch(showSettings, (open) => {
  if (!open && route.name === 'settings') router.replace('/')
})

/**
 * The admin's functions are tabs of the settings (2026-11-22). The date
 * requests that wait for the admin stand on the gear as a number
 * (components/CountBubble.vue), asked for while an admin is signed in; a
 * course leader never sees one (stores/dateRequests.ts).
 */
const dateRequests = useDateRequestsStore()
watch(() => labAuth.isAdmin, (admin) => {
  if (admin) dateRequests.start()
  else dateRequests.stop()
}, { immediate: true })
const waitingRequests = computed(() => (labAuth.isAdmin ? dateRequests.count : 0))
const settingsTitle = computed(() => (waitingRequests.value > 0
  ? t('nav.settingsWithRequests', { n: waitingRequests.value }, waitingRequests.value)
  : t('nav.settings')))

/**
 * The pages of the course leaders are a layer as well (2026-11-22). The menu
 * of the header opens it over the page that is open; the addresses /educator
 * and /educator/courses/:id open it over the start page, and closing it there takes the address back to /;
 * moving inside the layer there keeps the address with it, so a reload opens
 * what was open. Another page, or the end of the sign-in, closes the layer.
 * Only the path counts: a page under the layer that writes its state into the
 * query does not close it.
 */
const leaderLayer = useLeaderLayerStore()
const feedbackModal = useFeedbackModalStore()
const LEADER_ROUTES = new Set(['educator-dashboard', 'educator-course'])
function leaderViewOf(): LeaderView | null {
  if (route.name === 'educator-dashboard') return { name: 'dashboard' }
  if (route.name === 'educator-course') {
    const id = Number(route.params.id)
    return Number.isInteger(id) && id > 0 ? { name: 'course', id } : { name: 'dashboard' }
  }
  return null
}
watch(() => route.path, () => {
  const view = leaderViewOf()
  if (view) leaderLayer.open(view)
  else leaderLayer.close()
}, { immediate: true })
watch(signedIn, (inside) => {
  if (!inside) {
    leaderLayer.close()
    feedbackModal.close()
  }
})
const showLeaderLayer = computed({
  get: () => leaderLayer.view !== null,
  set: (open: boolean) => { if (!open) leaderLayer.close() },
})
function leaderAddress(view: LeaderView): string {
  return view.name === 'course' ? `/educator/courses/${view.id}` : '/educator'
}
watch(() => leaderLayer.view, (view) => {
  if (!LEADER_ROUTES.has(String(route.name))) return
  const address = view === null ? '/' : leaderAddress(view)
  if (route.path !== address) router.replace(address)
})

/**
 * THE ONE MASK ON A PAGE IS HELP. On every page, without exception.
 *
 * Two routes had claimed it for themselves: the workshop and the contesting
 * surface each declared the mask to BE their agent, so a click on it went to
 * that agent and the help panel did not exist there. That is over: the masks
 * are the normal help mask, help shows the start text as on every page, and
 * both agents appear only through what they do on the page, as text, voice
 * and items.
 *
 * So there is nothing left to decide per route, and no table: an agent is what
 * it does on the page, and a figure standing for it in the corner is a second,
 * emptier claim about the same thing. The pigments and their material names
 * live in assets/base.css.
 */
const figureTintStyle = computed(() => ({ '--figure-tint': 'var(--figure-tint-blueprint)' }))

const userPreferences = useUserPreferencesStore()
const currentLanguage = computed(() => locale.value)
const quickGuide = useQuickGuideStore()
const showImpressum = ref(false)
const showDatenschutz = ref(false)

// Language dropdown
const langMenuOpen = ref(false)
const langDropdownRef = ref<HTMLElement | null>(null)

// Background tone dropdown
const bgMenuOpen = ref(false)
const bgDropdownRef = ref<HTMLElement | null>(null)

// Legal dropdown
const legalMenuOpen = ref(false)
const legalDropdownRef = ref<HTMLElement | null>(null)

function selectLanguage(code: SupportedLanguage) {
  userPreferences.setLanguage(code)
  langMenuOpen.value = false
}

function selectBackgroundTint(id: string) {
  userPreferences.setBackgroundTint(id)
  bgMenuOpen.value = false
}

/**
 * Turn the voice on or off for this machine.
 *
 * Turning it ON spends the click: browsers only let audio play from a human
 * gesture, and this IS one. Without that, the first answer that wanted to be
 * spoken would be refused and would wait for a second click nobody knows to
 * make.
 */
function toggleVoiceChat() {
  const turningOn = !userPreferences.voiceChat
  userPreferences.setVoiceChat(turningOn)
  if (turningOn) primeSpeech()
}

function tintsOfLevel(levelId: string) {
  return BACKGROUND_TINTS.filter(t => t.levelId === levelId)
}

function handleClickOutside(e: MouseEvent) {
  if (langDropdownRef.value && !langDropdownRef.value.contains(e.target as Node)) {
    langMenuOpen.value = false
  }
  if (bgDropdownRef.value && !bgDropdownRef.value.contains(e.target as Node)) {
    bgMenuOpen.value = false
  }
  if (legalDropdownRef.value && !legalDropdownRef.value.contains(e.target as Node)) {
    legalMenuOpen.value = false
  }
}

onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))

function openImpressum() {
  showImpressum.value = true
  legalMenuOpen.value = false
}

function openDatenschutz() {
  showDatenschutz.value = true
  legalMenuOpen.value = false
}

/** What the platform is, its news and its licence (views/DokumentationView.vue). */
function openAbout(page: string) {
  legalMenuOpen.value = false
  void router.push({ path: '/dokumentation', query: { tab: page } })
}

</script>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html, body {
  width: 100%;
  height: 100%;
  margin: 0;
  padding: 0;
  overflow: auto;
  font-family: var(--font-sans);
  background: var(--bg-base);
}

#app {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* Header */
.app-header {
  /* Both outer edges of the header keep the same distance from the window, and
     that distance is the width of the UNESCO logo (38px at its 28px height):
     --header-edge, which `.header-content` below takes as its side padding
     once the window is wide enough to hold it. */
  --header-edge: 2.4rem;
  background: rgb(var(--bg-base-rgb) / 0.97);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  padding: 0.5rem 0;
  z-index: 1000;
  flex-shrink: 0;
}

/* The header spans the window. Its side padding is the content edge of a
   centred 1400px box with 1rem padding, held between 1rem and --header-edge:
   1rem up to a window of 1400px, --header-edge from 1445px on. The middle track
   is the mode selector; the two side tracks share what is left equally, so the
   selector stands in the middle of the window, until the row on the right needs
   more than half of it: that track never gets less than its content, and the
   left one gives way, down to what its group cannot do without: the logo, the
   name and the place of help's mask, and below a window of 1160px the symbol
   of the sign-in field as well (components/SignInField.vue; the text of the
   field never counts, it is cut instead). Where the window holds less than
   that, below about 1072px and, with the closer row of 1020px and less, again
   below about 918px, the mode selector moves to the right; below about 857px
   the right group stands in the padding, and below about 841px its end lies
   outside the window, where #app cuts it off (issue #186). The 0.75rem between
   the tracks is the least distance between the three groups. */
.header-content {
  display: grid;
  grid-template-columns: minmax(min-content, 1fr) auto minmax(max-content, 1fr);
  column-gap: 0.75rem;
  align-items: center;
  width: 100%;
  padding: 0 clamp(1rem, calc((100vw - 1400px) / 2 + 1rem), var(--header-edge));
}

.header-left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  justify-content: flex-start;
}

/* The picture is what lines up with the outer edge of the row on the other
   side, and the link carries 3px of padding around it (assets/main.css): the
   link stands 3px outside the padding of the header, the picture on its edge. */
.header-logo-link {
  display: flex;
  align-items: center;
  margin-inline-start: -3px;
  opacity: 0.85;
  transition: opacity 0.2s;
}

.header-logo-link:hover {
  opacity: 1;
}

.header-logo {
  height: 28px;
  width: auto;
  border-radius: 3px;
}

.header-logo-round {
  border-radius: 50%;
}

/* The place of help's mask, at the end of the left group: directly before the
   mode selector, so it stands still whatever the sign-in field holds. Its size
   is the size of the mask. */
.figure-home {
  flex: 0 0 44px;
  height: 44px;
  margin-inline-start: auto;
}

.header-center {
  display: flex;
  justify-content: center;
}

.mode-selector {
  display: flex;
  gap: 0.25rem;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 8px;
  padding: 0.25rem;
}

.mode-button {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.5rem 1rem;
  background: transparent;
  border: 2px solid transparent;
  border-radius: 6px;
  color: rgba(255, 255, 255, 0.6);
  text-decoration: none;
  cursor: pointer;
  transition: all 0.3s ease;
  min-width: 60px;
}

.mode-button:hover {
  background: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.9);
}

.mode-button.active {
  background: rgba(76, 175, 80, 0.15);
  border-color: rgba(76, 175, 80, 0.5);
  color: #4CAF50;
}

.mode-icon {
  font-size: 1.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.mode-icon svg {
  width: 24px;
  height: 24px;
}

.header-right {
  display: flex;
  justify-content: flex-end;
}

.app-title {
  font-size: 1.2rem;
  font-weight: 700;
  letter-spacing: 2px;
  white-space: nowrap;
  margin-inline-end: 1.5rem;
}

/* Header Right Reorganization */
.header-right {
  display: flex;
  align-items: center;
}

/* Navigation Links */
/* The meta row ends on the padding of the header, so it keeps the same
   distance from the window as the picture of the logo on the other side, see
   `.header-content` above. It keeps its own width: its track grows to hold it
   (minmax(max-content, 1fr)), and from a window of about 841px on nothing in
   it is cut or pushed past the edge of the window. The grid's columns are
   logical, so he/ar get the mirror image with them. */
.header-nav-links {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  flex-shrink: 0;
}

.nav-link {
  display: flex;
  align-items: center;
  justify-content: center;
  /* Square by default: the same distance on all four sides, and a floor that
     makes a 20px glyph sit in a square. Wider only where the content does not
     fit a square (the language field, the tone field). */
  padding: 0.4rem;
  min-width: 2.2rem;
  min-height: 2.2rem;
  box-sizing: border-box;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 4px;
  color: rgba(255, 255, 255, 0.6);
  text-decoration: none;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.3s ease;
  min-width: 32px;
  height: 32px;
}

.nav-link svg {
  width: 20px;
  height: 20px;
}

/* The quick guide. Brighter than its neighbours: it is looked for. */
.guide-link {
  color: rgba(255, 255, 255, 0.92);
}

.guide-link svg {
  width: 24px;
  height: 24px;
}

.guide-link.open {
  background: rgba(255, 255, 255, 0.14);
  border-color: rgba(255, 255, 255, 0.35);
  color: #ffffff;
}

/* The containing block of the number of date requests (CountBubble). */
.settings-link {
  position: relative;
}

/* Silenced: the crossed icon already says it, and this says it at a glance. */
.voice-toggle.off {
  color: rgba(255, 255, 255, 0.35);
}

.nav-link:hover {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.2);
  color: rgba(255, 255, 255, 0.9);
}

.nav-link.router-link-active {
  color: #4CAF50;
  border-color: rgba(76, 175, 80, 0.3);
}

.lang-dropdown {
  position: relative;
}

.lang-toggle {
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.5px;
  gap: 0.2rem;
}

.lang-caret {
  font-size: 0.55rem;
  opacity: 0.5;
}

/* The menu under a field of the header: the language, the legal pages and
   the sign-in (components/SignInField.vue) open the same one
   (docs/ELEMENT_STRUCTURE_REGISTRY.md, `.header-menu`). It opens toward
   the middle: under a field of the right row it stands at the field's end,
   under the sign-in field at its start (`header-menu-start`). */
.header-menu {
  position: absolute;
  top: 100%;
  inset-inline-end: 0;
  margin-top: 0.25rem;
  background: var(--surface-2);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  overflow: hidden;
  z-index: 1001;
  min-width: 120px;
}

.header-menu-start {
  inset-inline-end: auto;
  inset-inline-start: 0;
}
/* A menu whose rows are sentences rather than single words: as wide as its
   longest row, so the field it hangs under does not squeeze it. */
.header-menu-wide {
  width: max-content;
  max-width: min(32rem, 90vw);
  max-height: 60vh;
  overflow-y: auto;
}

.header-menu-option {
  display: block;
  width: 100%;
  padding: 0.5rem 0.75rem;
  background: transparent;
  border: none;
  color: rgba(255, 255, 255, 0.7);
  font-size: 0.8rem;
  text-align: start;
  cursor: pointer;
  transition: background 0.15s;
}

.header-menu-option:hover {
  background: rgba(255, 255, 255, 0.08);
}

.header-menu-option.active {
  color: #4CAF50;
}

.header-menu-option:disabled {
  cursor: default;
  opacity: 0.6;
}

/* Where one of the options is the one in force, a column at the start of
   every option carries its mark, and the name stands in a column of its own
   beside it: a name that wraps keeps to its column. */
.header-menu-option:has(> .header-menu-mark) {
  display: flex;
  align-items: flex-start;
}

.header-menu-mark {
  flex: 0 0 auto;
  display: inline-block;
  width: 0.8rem;
  margin-inline-end: 0.5rem;
  color: #4CAF50;
}

/* A line the menu says and nobody clicks: the place of a device, a cause. */
.header-menu-info {
  padding: 0.5rem 0.75rem;
  color: rgba(255, 255, 255, 0.5);
  font-size: 0.8rem;
}

.header-menu-sep {
  height: 1px;
  background: rgba(255, 255, 255, 0.1);
}

.bg-dropdown {
  position: relative;
}

.bg-toggle {
  gap: 0.25rem;
}

.bg-menu {
  position: absolute;
  top: 100%;
  inset-inline-end: 0;
  margin-top: 0.25rem;
  background: var(--surface-3);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  z-index: 1001;
  padding: 0.6rem;
}

.bg-grid {
  display: grid;
  grid-template-columns: auto repeat(3, 34px);
  gap: 5px;
  align-items: center;
}

.bg-grid-corner,
.bg-grid-head,
.bg-grid-label {
  font-size: 0.62rem;
  color: rgba(255, 255, 255, 0.45);
  white-space: nowrap;
}

.bg-grid-head {
  text-align: center;
}

.bg-grid-label {
  text-align: end;
  padding-inline-end: 0.25rem;
}

.bg-cell {
  height: 22px;
  padding: 0;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 4px;
  cursor: pointer;
  transition: border-color 0.15s;
}

.bg-cell:hover {
  border-color: rgba(255, 255, 255, 0.5);
}

.bg-cell.active {
  border-color: #4CAF50;
  box-shadow: 0 0 0 1px #4CAF50;
}

.bg-cell-wide {
  grid-column: span 3;
}

.bg-swatch {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.35);
  flex-shrink: 0;
}

/* The paragraph sign is one narrow glyph, not a word: it takes the same
   padding as every other field, and its box follows the glyph instead of the
   32-px floor that exists so a 20-px icon sits in a square. Both together are
   what keeps the distance to its neighbours the same as everywhere else. */
.nav-link-text {
  padding: 0.4rem;
  min-width: 0;
  font-size: 0.85rem;
  text-align: center;
}

.legal-dropdown {
  position: relative;
}

.legal-menu {
  min-width: 140px;
}

/* Content Area */
.app-content {
  flex: 1;
  overflow: auto;
}

/* Responsive */

/* Below this width the three groups need the room their distances take: the
   mode selector and the name stand closer, and the row on the right stays
   inside the window down to a tablet held upright. */
@media (max-width: 1020px) {
  .mode-button {
    padding: 0.5rem;
    min-width: 44px;
  }

  .app-title {
    letter-spacing: 1px;
    margin-inline-end: 0.5rem;
  }
}

@media (max-width: 768px) {

  .header-content {
    grid-template-columns: auto 1fr auto;
    gap: 0.5rem;
  }

  .header-left,
  .header-center,
  .header-right {
    justify-content: center;
  }

  .app-title {
    font-size: 0.65rem;
  }

  .mode-button {
    padding: 0.4rem 0.5rem;
  }

  .mode-icon {
    font-size: 1.25rem;
  }

  .header-nav-links {
    gap: 0.25rem;
    padding-inline-start: 0.5rem;
  }

  .nav-link {
    padding: 0.3rem 0.5rem;
    font-size: 0.8rem;
    min-width: 28px;
    height: 28px;
  }

}
/* The settings, and the pages of the course leaders, inside their layer: the
   frame is a column, this is the part of it that scrolls. The scrollbar is
   this element's, so the dark scheme the settings declare for their own
   controls is declared here as well. */
.settings-layer {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  color-scheme: dark;
}
</style>
