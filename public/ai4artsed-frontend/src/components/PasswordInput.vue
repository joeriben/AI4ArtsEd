<!--
  THE password field of the platform (2026-11-20): one input for a password
  and a button beside it that shows the password and hides it again. NIST SP
  800-63B-4 (3.1.1.2) asks that a subscriber can display the password while
  typing it, and that password managers and pasting work: the field sets
  `autocomplete` and blocks neither.

  Used by the sign-in (views/LoginView.vue), the page behind a link that sets
  a password (views/PasswordLinkView.vue), the change of the own password in
  the settings of the course leader area (components/LeaderSettings.vue) and
  the settings password (components/SettingsAuthModal.vue). Attributes the parent gives (id,
  autofocus, required, placeholder) land on the input. The field draws its
  own look, the one of the sign-in page's inputs.

  Registered in docs/ELEMENT_STRUCTURE_REGISTRY.md.
-->
<script setup lang="ts">
import { ref } from 'vue'

defineOptions({ inheritAttrs: false })

const model = defineModel<string>({ required: true })

withDefaults(defineProps<{
  /** current-password for a password that exists, new-password for one
   *  being set; a password manager offers or stores accordingly. */
  autocomplete?: 'current-password' | 'new-password'
  disabled?: boolean
}>(), { autocomplete: 'current-password', disabled: false })

const shown = ref(false)
</script>

<template>
  <div class="pw-field">
    <input
      v-bind="$attrs"
      v-model="model"
      class="pw-input"
      :type="shown ? 'text' : 'password'"
      :autocomplete="autocomplete"
      :disabled="disabled"
      spellcheck="false"
      autocapitalize="off"
    />
    <button
      type="button"
      class="pw-toggle"
      :aria-pressed="shown"
      :disabled="disabled"
      @click="shown = !shown"
    >
      {{ shown ? $t('passwordInput.hide') : $t('passwordInput.show') }}
    </button>
  </div>
</template>

<style scoped>
.pw-field {
  display: flex;
  align-items: stretch;
  gap: 6px;
  width: 100%;
}
.pw-input {
  flex: 1 1 auto;
  min-width: 0;
  padding: 10px;
  border-radius: 8px;
  background: var(--surface-1);
  color: #fff;
  border: 1px solid rgba(255, 255, 255, 0.15);
  font-size: 0.95rem;
}
.pw-input:focus { outline: none; border-color: #4caf50; }
.pw-input:disabled { opacity: 0.5; cursor: not-allowed; }
.pw-toggle {
  flex: 0 0 auto;
  padding: 0 12px;
  border-radius: 8px;
  cursor: pointer;
  background: transparent;
  color: rgba(255, 255, 255, 0.75);
  border: 1px solid rgba(255, 255, 255, 0.15);
  font-size: 0.8rem;
}
.pw-toggle[aria-pressed='true'] { color: #fff; border-color: #4caf50; }
.pw-toggle:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
