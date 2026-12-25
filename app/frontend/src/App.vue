<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'

type State = 'idle' | 'sending' | 'sent' | 'waiting' | 'error'

const HOLD_MS = 600
const CALLS = [
  { id: 'almuerzo', top: '¡Bajen a', bottom: 'almorzar!', color: 'bg-coral' },
  { id: 'once', top: '¡A tomar', bottom: 'once!', color: 'bg-butter' },
  { id: 'compartir', top: '¡Bajen a', bottom: 'compartir!', color: 'bg-mint' },
]

const state = ref<State>('idle')
const holding = ref('')
const active = ref('')
const hint = ref(false)
const errorText = ref('')
const remaining = ref(0)
const total = ref(1)

let holdTimer = 0
let deadline = 0

// Se usa la hora real porque el refrigerador congela la página al dormirse.
const ticker = window.setInterval(() => {
  if (!deadline) return
  remaining.value = Math.max(0, Math.ceil((deadline - Date.now()) / 1000))
  if (!remaining.value) {
    deadline = 0
    state.value = 'idle'
  }
}, 250)
onUnmounted(() => window.clearInterval(ticker))

const locked = computed(() => state.value === 'sending' || remaining.value > 0)

const status = computed(() => {
  const again = `Podrás avisar de nuevo en ${remaining.value} s`
  if (state.value === 'sending') return 'Avisando a toda la casa…'
  if (state.value === 'sent') return `¡Aviso enviado! ${again}`
  if (state.value === 'waiting') return `Ya se avisó hace poco. ${again}`
  if (state.value === 'error') return remaining.value ? `${errorText.value} ${again}` : errorText.value
  return hint.value ? 'Un poco más: mantén el dedo en el botón' : 'Mantén presionado para avisar'
})

// Barra del botón: se llena al mantenerlo presionado y se vacía durante la espera.
function progress(id: string) {
  if (holding.value === id) return 1
  if (holding.value || active.value !== id) return 0
  return state.value === 'sending' ? 1 : remaining.value / total.value
}

function press(id: string) {
  if (locked.value || holding.value) return
  state.value = 'idle'
  hint.value = false
  holding.value = id
  holdTimer = window.setTimeout(() => {
    holding.value = ''
    announce(id)
  }, HOLD_MS)
}

function release(id: string) {
  if (holding.value !== id) return
  window.clearTimeout(holdTimer)
  holding.value = ''
  hint.value = true
}

function wait(seconds: number) {
  total.value = seconds
  remaining.value = seconds
  deadline = Date.now() + seconds * 1000
}

async function announce(id: string) {
  active.value = id
  state.value = 'sending'
  const abort = new AbortController()
  const timeout = window.setTimeout(() => abort.abort(), 70000)
  try {
    const response = await fetch(`/api/announce/${id}`, {
      method: 'POST',
      headers: { 'X-Dinner-Button': '1' },
      signal: abort.signal,
    })
    if (response.ok || response.status === 429) {
      wait((await response.json()).retry_after)
      state.value = response.ok ? 'sent' : 'waiting'
    } else if (response.status === 504) {
      wait((await response.json()).retry_after)
      errorText.value = 'No sabemos si sonó.'
      state.value = 'error'
    } else {
      errorText.value = 'No se pudo avisar. Vuelve a intentarlo.'
      state.value = 'error'
    }
  } catch {
    errorText.value = 'Sin conexión con el servidor. Vuelve a intentarlo.'
    state.value = 'error'
  } finally {
    window.clearTimeout(timeout)
  }
}
</script>

<template>
  <main class="flex h-full select-none flex-col bg-night p-[2.5vmin] font-sans" @contextmenu.prevent>
    <div class="buttons min-h-0 flex-1">
      <button
        v-for="call in CALLS"
        :key="call.id"
        type="button"
        class="call relative overflow-hidden rounded-[5vmin] text-night focus:outline-none focus-visible:ring-8 focus-visible:ring-cream"
        :class="[call.color, { holding: holding === call.id, sending: state === 'sending' && active === call.id, 'opacity-40': locked && active !== call.id }]"
        :aria-label="`${call.top} ${call.bottom}`"
        :aria-disabled="locked"
        aria-describedby="status"
        @pointerdown="press(call.id)"
        @pointerup="release(call.id)"
        @pointerleave="release(call.id)"
        @pointercancel="release(call.id)"
        @keydown.enter.space.prevent="press(call.id)"
        @keyup.enter.space.prevent="release(call.id)"
        @blur="release(call.id)"
      >
        <span
          class="absolute inset-0 origin-left bg-cream"
          :style="{ transform: `scaleX(${progress(call.id)})`, transition: `transform ${holding === call.id ? HOLD_MS : 250}ms linear` }"
        />
        <span class="content relative h-full">
          <svg
            viewBox="0 0 120 110" class="icon" fill="none" stroke="currentColor"
            stroke-width="7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"
          >
            <path v-if="state === 'sent' && active === call.id" d="M28 56l22 22 44-48" stroke-width="12" />
            <template v-else-if="call.id === 'almuerzo'">
              <circle cx="60" cy="56" r="25" />
              <circle cx="60" cy="56" r="10" fill="currentColor" stroke="none" />
              <path d="M8 16v16a9 9 0 0 0 18 0V16M17 16v80" />
              <path d="M103 96V16c-10 6-12 24-10 42h10" fill="currentColor" />
            </template>
            <template v-else-if="call.id === 'once'">
              <g class="steam">
                <path d="M38 34c-6-8 6-12 0-20" /><path d="M56 34c-6-8 6-12 0-20" /><path d="M74 34c-6-8 6-12 0-20" />
              </g>
              <path d="M22 46h68v18a26 26 0 0 1-26 26H48a26 26 0 0 1-26-26z" fill="currentColor" />
              <path d="M90 52h6a11 11 0 0 1 0 22h-8" /><path d="M16 103h80" />
            </template>
            <g v-else fill="currentColor" stroke="none">
              <circle cx="32" cy="52" r="14" /><circle cx="88" cy="52" r="14" />
              <path d="M6 102a26 28 0 0 1 52 0z" /><path d="M62 102a26 28 0 0 1 52 0z" />
              <path d="M60 36C48 27 44 21 44 15a8.5 8.5 0 0 1 16-4 8.5 8.5 0 0 1 16 4c0 6-4 12-16 21z" />
            </g>
          </svg>
          <span class="label text-left font-black">{{ call.top }}<br />{{ call.bottom }}</span>
        </span>
      </button>
    </div>
    <p
      id="status" aria-live="polite"
      class="status mt-[2.5vmin] text-center font-semibold"
      :class="state === 'error' ? 'text-coral' : 'text-cream'"
    >{{ status }}</p>
  </main>
</template>
