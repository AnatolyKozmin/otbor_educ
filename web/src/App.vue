<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import WebApp from '@twa-dev/sdk'
import {
  fetchEvents,
  registerEvent,
  unregisterEvent,
  type EventItem,
} from './api'

const loading = ref(true)
const error = ref<string | null>(null)
const events = ref<EventItem[]>([])
const actingId = ref<number | null>(null)

const userLine = computed(() => {
  const u = WebApp.initDataUnsafe?.user
  if (!u) return null
  const name = [u.first_name, u.last_name].filter(Boolean).join(' ')
  return u.username ? `${name} (@${u.username})` : name
})

function formatWhen(iso: string) {
  try {
    const d = new Date(iso)
    return new Intl.DateTimeFormat('ru-RU', {
      weekday: 'short',
      day: 'numeric',
      month: 'long',
      hour: '2-digit',
      minute: '2-digit',
    }).format(d)
  } catch {
    return iso
  }
}

function spotsLeft(e: EventItem) {
  if (e.max_participants == null) return null
  return Math.max(0, e.max_participants - e.registered_count)
}

function participantsLabel(n: number) {
  const m10 = n % 10
  const m100 = n % 100
  if (m10 === 1 && m100 !== 11) return `${n} участник`
  if (m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20)) return `${n} участника`
  return `${n} участников`
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const data = await fetchEvents()
    events.value = data.events
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Ошибка загрузки'
  } finally {
    loading.value = false
  }
}

async function toggle(e: EventItem) {
  if (actingId.value != null) return
  actingId.value = e.id
  error.value = null
  try {
    if (e.me_registered) {
      await unregisterEvent(e.id)
    } else {
      await registerEvent(e.id)
    }
    await load()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Не удалось выполнить действие'
  } finally {
    actingId.value = null
  }
}

onMounted(() => {
  load()
})
</script>

<template>
  <div class="page">
    <div class="bg" aria-hidden="true" />

    <header class="hero">
      <p class="eyebrow">Регистрация</p>
      <h1 class="title">Мероприятия</h1>
      <p class="subtitle">
        Выберите событие и подтвердите участие в один тап.
      </p>
      <p v-if="userLine" class="user">{{ userLine }}</p>
    </header>

    <div v-if="error" class="banner" role="alert">
      {{ error }}
    </div>

    <section v-if="loading" class="state">
      <div class="spinner" aria-hidden="true" />
      <p>Загружаем расписание…</p>
    </section>

    <section v-else class="list">
      <article v-for="e in events" :key="e.id" class="card">
        <div class="card-top">
          <time class="time">{{ formatWhen(e.starts_at) }}</time>
          <span v-if="e.location" class="loc">{{ e.location }}</span>
        </div>
        <h2 class="card-title">{{ e.title }}</h2>
        <p class="desc">{{ e.description }}</p>
        <div class="meta">
          <span class="pill">{{ participantsLabel(e.registered_count) }}</span>
          <span v-if="spotsLeft(e) !== null" class="pill muted">
            {{ spotsLeft(e) === 0 ? 'мест нет' : `осталось ${spotsLeft(e)}` }}
          </span>
        </div>
        <button
          type="button"
          class="btn"
          :class="{ ghost: e.me_registered, disabled: spotsLeft(e) === 0 && !e.me_registered }"
          :disabled="(spotsLeft(e) === 0 && !e.me_registered) || actingId === e.id"
          @click="toggle(e)"
        >
          <span v-if="actingId === e.id" class="mini-spin" />
          <template v-else-if="e.me_registered">Отменить запись</template>
          <template v-else-if="spotsLeft(e) === 0">Нет мест</template>
          <template v-else>Записаться</template>
        </button>
      </article>

      <p v-if="!events.length" class="empty">Пока нет объявленных мероприятий.</p>
    </section>

    <footer class="foot">
      <button type="button" class="linkish" @click="load">Обновить</button>
    </footer>
  </div>
</template>

<style scoped>
.page {
  max-width: 440px;
  margin: 0 auto;
  position: relative;
  padding-bottom: 28px;
}

.bg {
  position: fixed;
  inset: 0;
  z-index: -1;
  background:
    radial-gradient(1200px 600px at 10% -10%, rgba(124, 108, 255, 0.35), transparent 55%),
    radial-gradient(900px 500px at 100% 20%, rgba(62, 232, 181, 0.22), transparent 50%),
    linear-gradient(180deg, var(--bg0), var(--bg1));
  pointer-events: none;
}

.hero {
  padding: 8px 4px 20px;
}

.eyebrow {
  margin: 0 0 6px;
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 600;
}

.title {
  margin: 0 0 8px;
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.15;
}

.subtitle {
  margin: 0;
  font-size: 15px;
  line-height: 1.45;
  color: var(--muted);
}

.user {
  margin: 14px 0 0;
  font-size: 13px;
  color: rgba(242, 245, 249, 0.55);
}

.banner {
  margin: 0 0 16px;
  padding: 12px 14px;
  border-radius: 14px;
  background: rgba(255, 107, 138, 0.12);
  border: 1px solid rgba(255, 107, 138, 0.35);
  color: #ffc9d4;
  font-size: 14px;
}

.state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  padding: 40px 12px;
  color: var(--muted);
  font-size: 15px;
}

.spinner {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 3px solid var(--surface2);
  border-top-color: var(--accent);
  animation: spin 0.85s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.card {
  padding: 18px 18px 16px;
  border-radius: var(--radius);
  background: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
  backdrop-filter: blur(14px);
}

.card-top {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px 12px;
  margin-bottom: 10px;
}

.time {
  font-size: 13px;
  font-weight: 600;
  color: var(--accent);
}

.loc {
  font-size: 12px;
  color: var(--muted);
}

.card-title {
  margin: 0 0 8px;
  font-size: 18px;
  font-weight: 600;
  letter-spacing: -0.01em;
  line-height: 1.25;
}

.desc {
  margin: 0 0 14px;
  font-size: 14px;
  line-height: 1.5;
  color: rgba(242, 245, 249, 0.78);
}

.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}

.pill {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
  background: rgba(62, 232, 181, 0.12);
  color: #c9fff0;
  border: 1px solid rgba(62, 232, 181, 0.25);
}

.pill.muted {
  background: rgba(255, 255, 255, 0.06);
  color: var(--muted);
  border-color: var(--border);
}

.btn {
  width: 100%;
  border: none;
  border-radius: 14px;
  padding: 14px 16px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  color: #06120d;
  background: linear-gradient(135deg, var(--accent), #2bcba0);
  box-shadow: 0 10px 28px rgba(62, 232, 181, 0.25);
  transition: transform 0.15s ease, filter 0.15s ease;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.btn:hover:not(:disabled) {
  filter: brightness(1.05);
  transform: translateY(-1px);
}

.btn:active:not(:disabled) {
  transform: translateY(0);
}

.btn.ghost {
  color: var(--text);
  background: transparent;
  border: 1px solid var(--border);
  box-shadow: none;
}

.btn.disabled,
.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
  transform: none;
  filter: none;
}

.mini-spin {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 2px solid rgba(6, 18, 13, 0.25);
  border-top-color: #06120d;
  animation: spin 0.75s linear infinite;
}

.btn.ghost .mini-spin {
  border-color: rgba(255, 255, 255, 0.2);
  border-top-color: var(--text);
}

.empty {
  text-align: center;
  color: var(--muted);
  padding: 28px 12px;
  font-size: 15px;
}

.foot {
  margin-top: 22px;
  display: flex;
  justify-content: center;
}

.linkish {
  background: none;
  border: none;
  color: rgba(124, 108, 255, 0.95);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 3px;
}
</style>
