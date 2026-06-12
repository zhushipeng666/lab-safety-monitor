<template>
  <main class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">LS</div>
        <div>
          <h1>实验室安全监测</h1>
          <p>Lab Safety Monitor</p>
        </div>
      </div>

      <nav class="nav">
        <a class="active"><Gauge /> 监测总览</a>
        <a><Fan /> 风扇负载</a>
        <a><Database /> 数据平台</a>
        <a><BellRing /> 报警中心</a>
      </nav>

      <section class="side-panel">
        <span class="label">后端接口</span>
        <input v-model="apiBase" />
        <button @click="refreshAll"><RefreshCw /> 刷新</button>
      </section>

      <section class="side-panel">
        <span class="label">设备在线</span>
        <div class="online-row">
          <span :class="['online-dot', status.online ? 'on' : 'off']"></span>
          <strong>{{ status.online ? '在线' : '离线' }}</strong>
        </div>
        <p>最近通讯：{{ status.last_seen || '--' }}</p>
      </section>
    </aside>

    <section class="workspace">
      <header class="topline">
        <div>
          <p class="eyebrow">Arduino Uno + ESP8266 + SQLite</p>
          <h2>实验室环境与 12V 风扇用电安全监测平台</h2>
        </div>
        <div class="top-actions">
          <button :class="['mode', simulation ? 'active' : '']" @click="simulation = !simulation">
            {{ simulation ? '模拟模式' : '接口模式' }}
          </button>
          <button class="primary" @click="toggleRelay">
            <Power /> {{ relayOn ? '关闭风扇' : '开启风扇' }}
          </button>
        </div>
      </header>

      <section class="hero-grid">
        <article class="status-card">
          <div>
            <span class="label">综合状态</span>
            <h3>{{ alarmLevelText }}</h3>
            <p>{{ stateSummary }}</p>
          </div>
          <div :class="['status-ring', alarmLevel]">
            <ShieldCheck v-if="alarmLevel === 'normal'" />
            <TriangleAlert v-else />
          </div>
        </article>

        <article class="metric-card">
          <span>环境温度</span>
          <strong>{{ sample.temperature.toFixed(1) }} <small>℃</small></strong>
          <p>阈值 {{ settings.temperature_limit }} ℃</p>
        </article>
        <article class="metric-card">
          <span>环境湿度</span>
          <strong>{{ sample.humidity.toFixed(0) }} <small>%RH</small></strong>
          <p>阈值 {{ settings.humidity_limit }} %RH</p>
        </article>
        <article class="metric-card">
          <span>烟雾浓度</span>
          <strong>{{ sample.smoke.toFixed(0) }} <small>ADC</small></strong>
          <p>危险阈值 {{ settings.smoke_danger }} ADC</p>
        </article>
      </section>

      <section class="content-grid">
        <article class="panel chart-panel">
          <div class="panel-head">
            <div>
              <span class="label">最近 30 次采样</span>
              <h3>历史趋势曲线</h3>
            </div>
            <button @click="refreshHistory"><RefreshCw /> 更新曲线</button>
          </div>
          <div ref="chartRef" class="chart"></div>
        </article>

        <article class="panel fan-panel">
          <div class="panel-head">
            <div>
              <span class="label">12V 风扇负载</span>
              <h3>{{ fanStatusText }}</h3>
            </div>
            <span :class="['chip', sample.fan_status]">{{ sample.fan_status }}</span>
          </div>
          <div :class="['fan-visual', relayOn ? 'running' : 'stopped']">
            <Fan />
          </div>
          <div class="kv">
            <span>额定电压</span><strong>{{ sample.voltage.toFixed(1) }} V</strong>
            <span>运行电流</span><strong>{{ sample.current.toFixed(2) }} A</strong>
            <span>估算功率</span><strong>{{ sample.power.toFixed(2) }} W</strong>
            <span>继电器</span><strong>{{ relayOn ? '吸合' : '断开' }}</strong>
          </div>
        </article>

        <article class="panel stats-panel">
          <div class="panel-head">
            <div>
              <span class="label">按 12V × I 估算</span>
              <h3>运行与能耗</h3>
            </div>
            <Activity />
          </div>
          <div class="stat-row">
            <span>今日运行</span>
            <strong>{{ stats.today.run_minutes.toFixed(2) }} min</strong>
          </div>
          <div class="stat-row">
            <span>今日能耗</span>
            <strong>{{ stats.today.energy_wh.toFixed(4) }} Wh</strong>
          </div>
          <div class="stat-row">
            <span>累计能耗</span>
            <strong>{{ stats.total.energy_wh.toFixed(4) }} Wh</strong>
          </div>
        </article>

        <article class="panel alarm-panel">
          <div class="panel-head">
            <div>
              <span class="label">多级报警</span>
              <h3>报警中心</h3>
            </div>
            <span class="chip">{{ alarms.length }} 条</span>
          </div>
          <div class="alarm-list">
            <div v-for="alarm in visibleAlarms" :key="alarm.id || alarm.text" :class="['alarm-item', alarm.alarm_level || alarm.level]">
              <strong>{{ alarm.alarm_type || alarm.level }}</strong>
              <span>{{ alarm.alarm_message || alarm.text }}</span>
              <small>{{ alarm.created_at || alarm.time }}</small>
            </div>
            <div v-if="visibleAlarms.length === 0" class="empty">暂无报警记录</div>
          </div>
        </article>

        <article class="panel settings-panel">
          <div class="panel-head">
            <div>
              <span class="label">平台层配置</span>
              <h3>报警阈值</h3>
            </div>
            <button class="primary" @click="saveSettings"><Save /> 保存</button>
          </div>
          <div class="settings-grid">
            <label>温度上限 ℃<input v-model.number="settings.temperature_limit" type="number" step="0.1"></label>
            <label>湿度上限 %RH<input v-model.number="settings.humidity_limit" type="number" step="0.1"></label>
            <label>烟雾提醒 ADC<input v-model.number="settings.smoke_warning" type="number"></label>
            <label>烟雾危险 ADC<input v-model.number="settings.smoke_danger" type="number"></label>
            <label>低电流阈值 A<input v-model.number="settings.current_low" type="number" step="0.01"></label>
            <label>过流阈值 A<input v-model.number="settings.current_high" type="number" step="0.01"></label>
          </div>
        </article>
      </section>
    </section>
  </main>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import * as echarts from 'echarts'
import {
  Activity,
  BellRing,
  Database,
  Fan,
  Gauge,
  Power,
  RefreshCw,
  Save,
  ShieldCheck,
  TriangleAlert,
} from 'lucide-vue-next'

const simulation = ref(true)
const apiBase = ref('http://127.0.0.1:5000')
const chartRef = ref(null)
let chart = null
let timer = null

const relayOn = ref(true)
const sample = ref({
  temperature: 26.4,
  humidity: 55,
  smoke: 230,
  current: 0.45,
  voltage: 12.0,
  power: 5.4,
  relay: 1,
  fan_status: 'running',
})
const settings = ref({
  temperature_limit: 35,
  humidity_limit: 80,
  smoke_warning: 520,
  smoke_danger: 650,
  current_low: 0.05,
  current_high: 1.2,
  offline_seconds: 10,
  rated_voltage: 12,
})
const status = ref({ online: true, last_seen: '--', fan_status: 'running' })
const stats = ref({
  today: { energy_wh: 0, energy_kwh: 0, run_minutes: 0 },
  total: { energy_wh: 0, energy_kwh: 0, run_minutes: 0 },
})
const history = ref([])
const alarms = ref([])

const visibleAlarms = computed(() => alarms.value.slice(0, 6))
const alarmLevel = computed(() => {
  if (sample.value.smoke > settings.value.smoke_danger || sample.value.current > settings.value.current_high) return 'danger'
  if (sample.value.temperature > settings.value.temperature_limit || sample.value.humidity > settings.value.humidity_limit) return 'warning'
  if (sample.value.smoke > settings.value.smoke_warning) return 'notice'
  if (sample.value.fan_status === 'abnormal_stop') return 'warning'
  if (sample.value.fan_status === 'unexpected_current') return 'danger'
  return 'normal'
})
const alarmLevelText = computed(() => ({
  normal: '系统正常',
  notice: '轻微提醒',
  warning: '需要关注',
  danger: '危险报警',
}[alarmLevel.value]))
const fanStatusText = computed(() => ({
  running: '风扇正常运行',
  stopped: '风扇已停止',
  abnormal_stop: '风扇异常停机',
  unexpected_current: '线路异常带电',
}[sample.value.fan_status] || '状态未知'))
const stateSummary = computed(() => {
  if (alarmLevel.value === 'normal') return '环境、烟雾、电流与风扇负载均处于正常区间。'
  if (alarmLevel.value === 'notice') return '烟雾值开始升高，建议继续观察。'
  if (alarmLevel.value === 'warning') return '存在超过阈值的监测项，建议现场确认。'
  return '已触发危险报警，应立即检查风扇负载和实验室环境。'
})

function randomAround(base, spread, digits = 1) {
  return Number((base + (Math.random() - 0.5) * spread).toFixed(digits))
}

function makeSimSample() {
  const current = relayOn.value ? randomAround(0.45, 0.18, 2) : 0
  return {
    temperature: randomAround(26.5, 1.8, 1),
    humidity: Math.round(randomAround(55, 5, 0)),
    smoke: Math.round(randomAround(235, 70, 0)),
    current,
    voltage: relayOn.value ? 12.0 : 0,
    power: Number((12.0 * current).toFixed(2)),
    relay: relayOn.value ? 1 : 0,
    fan_status: relayOn.value ? 'running' : 'stopped',
    created_at: new Date().toLocaleTimeString(),
  }
}

async function apiGet(path) {
  const res = await fetch(apiBase.value + path, { cache: 'no-store' })
  if (!res.ok) throw new Error(path)
  return res.json()
}

async function apiPost(path, payload) {
  const res = await fetch(apiBase.value + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(path)
  return res.json()
}

async function refreshAll() {
  if (simulation.value) {
    const next = makeSimSample()
    sample.value = next
    relayOn.value = Boolean(next.relay)
    history.value.push(next)
    history.value = history.value.slice(-30)
    const wh = history.value.reduce((sum, item) => sum + item.power * 2 / 3600, 0)
    stats.value = {
      today: { energy_wh: wh, energy_kwh: wh / 1000, run_minutes: history.value.filter(i => i.relay).length * 2 / 60 },
      total: { energy_wh: wh, energy_kwh: wh / 1000, run_minutes: history.value.filter(i => i.relay).length * 2 / 60 },
    }
    status.value = { online: true, last_seen: new Date().toLocaleTimeString(), fan_status: next.fan_status }
    updateChart()
    return
  }

  const [latest, nextStatus, nextStats, nextSettings, nextHistory, nextAlarms] = await Promise.all([
    apiGet('/api/latest'),
    apiGet('/api/status'),
    apiGet('/api/stats'),
    apiGet('/api/settings'),
    apiGet('/api/history?limit=30'),
    apiGet('/api/alarms?limit=20'),
  ])
  sample.value = {
    ...latest,
    temperature: Number(latest.temperature || 0),
    humidity: Number(latest.humidity || 0),
    smoke: Number(latest.smoke || 0),
    current: Number(latest.current || 0),
    voltage: latest.relay ? 12.0 : 0,
    power: Number(latest.power || 0),
    fan_status: latest.fan_status || nextStatus.fan_status || 'stopped',
  }
  relayOn.value = Boolean(latest.relay)
  status.value = nextStatus
  stats.value = nextStats
  settings.value = nextSettings
  history.value = nextHistory
  alarms.value = nextAlarms
  updateChart()
}

async function refreshHistory() {
  if (!simulation.value) {
    history.value = await apiGet('/api/history?limit=30')
  }
  updateChart()
}

async function saveSettings() {
  if (simulation.value) return
  await apiPost('/api/settings', settings.value)
  await refreshAll()
}

async function toggleRelay() {
  relayOn.value = !relayOn.value
  if (!simulation.value) {
    await apiPost('/api/control', { device_id: 'lab-node-01', command: relayOn.value ? 'ON' : 'OFF' })
  }
}

function updateChart() {
  if (!chart) return
  const rows = history.value
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { top: 0, data: ['温度', '湿度', '烟雾', '电流'] },
    grid: { left: 42, right: 24, top: 46, bottom: 36 },
    xAxis: {
      type: 'category',
      data: rows.map((item, index) => item.created_at?.slice(11, 19) || item.created_at || String(index + 1)),
      axisLabel: { color: '#6a7272' },
    },
    yAxis: { type: 'value', axisLabel: { color: '#6a7272' }, splitLine: { lineStyle: { color: '#e7dfd1' } } },
    series: [
      { name: '温度', type: 'line', smooth: true, data: rows.map(i => Number(i.temperature || 0)), color: '#c5392f' },
      { name: '湿度', type: 'line', smooth: true, data: rows.map(i => Number(i.humidity || 0)), color: '#2477a6' },
      { name: '烟雾', type: 'line', smooth: true, data: rows.map(i => Number(i.smoke || 0)), color: '#d79518' },
      { name: '电流', type: 'line', smooth: true, data: rows.map(i => Number(i.current || 0) * 100), color: '#138a63' },
    ],
  })
}

onMounted(async () => {
  await nextTick()
  chart = echarts.init(chartRef.value)
  window.addEventListener('resize', chart.resize)
  await refreshAll()
  timer = setInterval(() => refreshAll().catch(() => {}), 2500)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  window.removeEventListener('resize', chart?.resize)
  chart?.dispose()
})
</script>
