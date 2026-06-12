<template>
  <main class="ops-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">
          <CircuitBoard />
        </div>
        <div>
          <h1>LabGuard ESP32</h1>
          <p>实验室安全监测中枢</p>
        </div>
      </div>

      <nav class="nav">
        <button
          v-for="item in navItems"
          :key="item.key"
          :class="{ active: activeView === item.key }"
          @click="setActiveView(item.key)"
        >
          <component :is="item.icon" />
          {{ item.label }}
        </button>
      </nav>

      <section class="side-block">
        <span class="section-label">接口地址</span>
        <input v-model="apiBase" aria-label="后端接口地址" />
        <div class="button-row">
          <button @click="refreshAll"><RefreshCw /> 刷新</button>
          <button :class="['ghost', simulation ? 'active' : '']" @click="toggleMode">
            <Radio /> {{ simulation ? '模拟' : '接口' }}
          </button>
        </div>
      </section>

      <section class="side-block">
        <span class="section-label">链路状态</span>
        <div class="stack">
          <div v-for="node in linkNodes" :key="node.name" class="link-row">
            <component :is="node.icon" />
            <div>
              <strong>{{ node.name }}</strong>
              <small>{{ node.detail }}</small>
            </div>
            <span :class="['tiny-dot', node.ok ? 'on' : 'off']"></span>
          </div>
        </div>
      </section>

      <section class="side-block">
        <span class="section-label">当前采集</span>
        <div class="side-kv">
          <span>设备</span><strong>{{ status.device_id || sample.device_id || 'lab-node-01' }}</strong>
          <span>最近通讯</span><strong>{{ shortTime(status.last_seen || sample.created_at) }}</strong>
          <span>采样数</span><strong>{{ history.length }}</strong>
        </div>
      </section>
    </aside>

    <section class="workspace">
      <header class="command-bar">
        <div>
          <p class="eyebrow">ESP32 + WiFi + Flask + SQLite + Vue/ECharts</p>
          <h2>实验室环境与 12V 风扇用电安全监测平台</h2>
        </div>
        <div class="command-actions">
          <div :class="['status-pill', alarmLevel]">
            <span></span>{{ alarmLevelText }}
          </div>
          <button class="primary" @click="toggleRelay">
            <Power /> {{ relayOn ? '关闭风扇' : '开启风扇' }}
          </button>
        </div>
      </header>

      <section v-show="activeView === 'overview'" class="overview-strip">
        <article class="hero-status">
          <div class="status-copy">
            <span class="section-label">综合风险评估</span>
            <strong>{{ riskScore }}</strong>
            <p>{{ stateSummary }}</p>
          </div>
          <div class="risk-meter" :style="{ '--score': riskScore }">
            <div class="risk-core">
              <ShieldCheck v-if="alarmLevel === 'normal'" />
              <TriangleAlert v-else />
              <span>{{ alarmLevelText }}</span>
            </div>
          </div>
        </article>

        <article v-for="metric in metricCards" :key="metric.key" :class="['metric-card', metric.level]">
          <div class="metric-head">
            <component :is="metric.icon" />
            <span>{{ metric.label }}</span>
          </div>
          <strong>{{ metric.value }}<small>{{ metric.unit }}</small></strong>
          <div class="metric-bar">
            <span :style="{ width: `${metric.percent}%` }"></span>
          </div>
          <p>{{ metric.note }}</p>
        </article>
      </section>

      <section v-show="activeView !== 'overview'" class="view-focus">
        <div class="view-focus-copy">
          <span class="section-label">{{ activeViewMeta.kicker }}</span>
          <h3>{{ activeViewMeta.title }}</h3>
          <p>{{ activeViewMeta.description }}</p>
        </div>
        <div class="view-focus-metrics">
          <div v-for="item in focusStats" :key="item.label" class="focus-metric">
            <component :is="item.icon" />
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
          </div>
        </div>
      </section>

      <section :class="['dashboard-grid', `view-${activeView}`]">
        <article v-show="isPanelVisible('trend')" class="panel chart-panel">
          <div class="panel-head">
            <div>
              <span class="section-label">最近 30 次采样</span>
              <h3>环境与电流趋势</h3>
            </div>
            <div class="panel-tools">
              <span>{{ nowText }}</span>
              <button @click="refreshHistory"><RefreshCw /> 更新</button>
            </div>
          </div>
          <div ref="chartRef" class="chart"></div>
        </article>

        <article v-show="isPanelVisible('load')" class="panel load-panel">
          <div class="panel-head">
            <div>
              <span class="section-label">12V 风扇负载</span>
              <h3>{{ fanStatusText }}</h3>
            </div>
            <span :class="['chip', sample.fan_status]">{{ fanStatusLabel }}</span>
          </div>
          <div class="fan-stage">
            <div class="fan-ring"></div>
            <Fan :class="relayOn ? 'spin' : ''" />
          </div>
          <div class="power-grid">
            <div>
              <span>额定电压</span>
              <strong>{{ fixed(sample.voltage, 1) }} V</strong>
            </div>
            <div>
              <span>运行电流</span>
              <strong>{{ fixed(sample.current, 2) }} A</strong>
            </div>
            <div>
              <span>估算功率</span>
              <strong>{{ fixed(sample.power, 2) }} W</strong>
            </div>
            <div>
              <span>继电器</span>
              <strong>{{ relayOn ? '吸合' : '断开' }}</strong>
            </div>
          </div>
        </article>

        <article v-show="isPanelVisible('load')" class="panel energy-panel">
          <div class="panel-head">
            <div>
              <span class="section-label">12V x ACS712</span>
              <h3>运行与能耗</h3>
            </div>
            <Zap />
          </div>
          <div class="energy-main">
            <strong>{{ fixed(stats.today.energy_wh, 4) }}</strong>
            <span>Wh 今日估算能耗</span>
          </div>
          <div class="stat-lines">
            <div><span>今日运行</span><strong>{{ fixed(stats.today.run_minutes, 2) }} min</strong></div>
            <div><span>累计运行</span><strong>{{ fixed(stats.total.run_minutes, 2) }} min</strong></div>
            <div><span>累计能耗</span><strong>{{ fixed(stats.total.energy_wh, 4) }} Wh</strong></div>
          </div>
        </article>

        <article v-show="isPanelVisible('database')" class="panel process-panel">
          <div class="panel-head">
            <div>
              <span class="section-label">数据闭环</span>
              <h3>采集到控制链路</h3>
            </div>
            <Workflow />
          </div>
          <div class="flow">
            <div v-for="node in flowNodes" :key="node.name" class="flow-node">
              <component :is="node.icon" />
              <strong>{{ node.name }}</strong>
              <span>{{ node.detail }}</span>
            </div>
          </div>
        </article>

        <article v-show="isPanelVisible('alarm')" class="panel alarm-panel">
          <div class="panel-head">
            <div>
              <span class="section-label">多级报警</span>
              <h3>报警记录</h3>
            </div>
            <span class="chip">{{ alarms.length }} 条</span>
          </div>
          <div class="alarm-table">
            <div class="alarm-row head">
              <span>级别</span><span>类型</span><span>内容</span><span>时间</span>
            </div>
            <div v-for="alarm in visibleAlarms" :key="alarm.id || alarm.text" :class="['alarm-row', alarm.alarm_level || alarm.level]">
              <span>{{ alarmLevelName(alarm.alarm_level || alarm.level) }}</span>
              <span>{{ alarmTypeName(alarm.alarm_type || alarm.level) }}</span>
              <span>{{ alarmText(alarm) }}</span>
              <span>{{ shortTime(alarm.created_at || alarm.time) }}</span>
            </div>
            <div v-if="visibleAlarms.length === 0" class="empty">暂无报警记录</div>
          </div>
        </article>

        <article v-show="isPanelVisible('load') || isPanelVisible('alarm')" class="panel settings-panel">
          <div class="panel-head">
            <div>
              <span class="section-label">平台配置</span>
              <h3>报警阈值</h3>
            </div>
            <button class="primary" @click="saveSettings"><Save /> 保存</button>
          </div>
          <div class="settings-grid" @focusin="settingsEditing = true" @input="settingsEditing = true">
            <label>温度上限 ℃<input v-model.number="settings.temperature_limit" type="number" step="0.1"></label>
            <label>湿度上限 %RH<input v-model.number="settings.humidity_limit" type="number" step="0.1"></label>
            <label>烟雾提醒 ADC<input v-model.number="settings.smoke_warning" type="number"></label>
            <label>烟雾危险 ADC<input v-model.number="settings.smoke_danger" type="number"></label>
            <label>低电流阈值 A<input v-model.number="settings.current_low" type="number" step="0.01"></label>
            <label>过流阈值 A<input v-model.number="settings.current_high" type="number" step="0.01"></label>
          </div>
        </article>

        <article v-show="isPanelVisible('database')" class="panel sample-panel">
          <div class="panel-head">
            <div>
              <span class="section-label">数据质量</span>
              <h3>实时采样明细</h3>
            </div>
            <ListChecks />
          </div>
          <div class="sample-list">
            <div v-for="row in sampleRows" :key="row.name">
              <span>{{ row.name }}</span>
              <strong>{{ row.value }}</strong>
              <small>{{ row.state }}</small>
            </div>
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
  ChartSpline,
  CircuitBoard,
  Cloud,
  Cpu,
  Database,
  Droplets,
  Fan,
  Flame,
  Gauge,
  ListChecks,
  Power,
  Radio,
  RefreshCw,
  Router,
  Save,
  Server,
  ShieldCheck,
  Thermometer,
  TriangleAlert,
  Wifi,
  Workflow,
  Zap,
} from 'lucide-vue-next'

const activeView = ref('overview')
const navItems = [
  { key: 'overview', label: '运行总览', icon: Gauge },
  { key: 'trend', label: '趋势分析', icon: ChartSpline },
  { key: 'load', label: '负载控制', icon: Fan },
  { key: 'alarm', label: '报警中心', icon: BellRing },
  { key: 'database', label: '数据库', icon: Database },
]
const viewMeta = {
  trend: {
    kicker: '趋势分析',
    title: '把烟雾、电流和环境变化拆开看',
    description: '温湿度、烟雾 ADC 和电流 A 分轴显示，避免高 ADC 数值或缩放倍率压扁其他曲线。',
  },
  load: {
    kicker: '负载控制',
    title: '风扇、继电器、电流和能耗集中控制',
    description: '这里专门观察 12V 风扇负载，适合做开关控制、过流演示和 ACS712 联调。',
  },
  alarm: {
    kicker: '报警中心',
    title: '危险、告警和阈值统一管理',
    description: '报警记录和阈值设置放在同一页，便于边调传感器边观察触发效果。',
  },
  database: {
    kicker: '数据库',
    title: '采集链路和原始采样明细',
    description: '这里关注 ESP32 到 Flask、SQLite、前端看板的完整数据闭环。',
  },
}
const simulation = ref(false)
const apiBase = ref(defaultApiBase())
const chartRef = ref(null)
const nowText = ref('')
const apiError = ref('')
let chart = null
let timer = null
let clockTimer = null
let relayPendingUntil = 0
const resizeChart = () => chart?.resize()
const pendingRelayTarget = ref(null)

function defaultApiBase() {
  const hostname = window.location.hostname || '127.0.0.1'
  return `${window.location.protocol}//${hostname}:5000`
}

function isPanelVisible(panel) {
  return activeView.value === 'overview' || activeView.value === panel
}

async function setActiveView(view) {
  activeView.value = view
  await nextTick()
  chart?.resize()
  updateChart()
}

const relayOn = ref(true)
const sample = ref({
  device_id: 'lab-node-01',
  temperature: 26.4,
  humidity: 55,
  smoke: 230,
  current: 0.45,
  voltage: 12.0,
  power: 5.4,
  relay: 1,
  fan_status: 'running',
  created_at: null,
})
const settings = ref({
  temperature_limit: 35,
  humidity_limit: 80,
  smoke_warning: 1500,
  smoke_danger: 2200,
  current_low: 0.05,
  current_high: 1.2,
  offline_seconds: 10,
  rated_voltage: 12,
})
const settingsEditing = ref(false)
const status = ref({ device_id: 'lab-node-01', online: true, last_seen: '--', fan_status: 'running' })
const stats = ref({
  today: { energy_wh: 0, energy_kwh: 0, run_minutes: 0 },
  total: { energy_wh: 0, energy_kwh: 0, run_minutes: 0 },
})
const history = ref([])
const alarms = ref([])

const visibleAlarms = computed(() => alarms.value.slice(0, 8))
const activeViewMeta = computed(() => viewMeta[activeView.value] || {
  kicker: '运行总览',
  title: '实验室安全监测总览',
  description: '查看环境、烟雾、负载和报警的整体运行状态。',
})
const focusStats = computed(() => {
  const items = {
    trend: [
      { label: '采样点', value: history.value.length, icon: ChartSpline },
      { label: '烟雾 ADC', value: fixed(sample.value.smoke, 0), icon: Flame },
      { label: '电流 A', value: fixed(sample.value.current, 2), icon: Activity },
    ],
    load: [
      { label: '继电器', value: relayOn.value ? '吸合' : '断开', icon: Power },
      { label: '功率 W', value: fixed(sample.value.power, 2), icon: Zap },
      { label: '今日 min', value: fixed(stats.value.today.run_minutes, 2), icon: Fan },
    ],
    alarm: [
      { label: '状态', value: alarmLevelText.value, icon: BellRing },
      { label: '报警数', value: alarms.value.length, icon: TriangleAlert },
      { label: '风险分', value: riskScore.value, icon: ShieldCheck },
    ],
    database: [
      { label: '设备', value: status.value.device_id || sample.value.device_id || 'lab-node-01', icon: Cpu },
      { label: '在线', value: status.value.online ? '在线' : '离线', icon: Wifi },
      { label: '采样数', value: history.value.length, icon: Database },
    ],
  }
  return items[activeView.value] || []
})
const alarmLevel = computed(() => {
  if (sample.value.smoke > settings.value.smoke_danger || sample.value.current > settings.value.current_high) return 'danger'
  if (sample.value.fan_status === 'unexpected_current') return 'danger'
  if (sample.value.temperature > settings.value.temperature_limit || sample.value.humidity > settings.value.humidity_limit) return 'warning'
  if (sample.value.fan_status === 'abnormal_stop') return 'warning'
  if (sample.value.smoke > settings.value.smoke_warning) return 'notice'
  return 'normal'
})
const alarmLevelText = computed(() => ({
  normal: '运行正常',
  notice: '轻微提醒',
  warning: '需要关注',
  danger: '危险报警',
}[alarmLevel.value]))
const fanStatusText = computed(() => ({
  running: '风扇正常运行',
  stopped: '风扇已停止',
  abnormal_stop: '风扇异常停机',
  unexpected_current: '线路异常带电',
  not_connected: '电流模块未接入',
}[sample.value.fan_status] || '状态未知'))
const fanStatusLabel = computed(() => ({
  running: 'RUNNING',
  stopped: 'STOPPED',
  abnormal_stop: 'FAULT',
  unexpected_current: 'LIVE',
  not_connected: 'N/A',
}[sample.value.fan_status] || 'UNKNOWN'))
const riskScore = computed(() => {
  const tempRisk = ratio(sample.value.temperature, settings.value.temperature_limit) * 25
  const humRisk = ratio(sample.value.humidity, settings.value.humidity_limit) * 18
  const smokeRisk = ratio(sample.value.smoke, settings.value.smoke_danger) * 32
  const currentRisk = sample.value.fan_status === 'not_connected'
    ? 0
    : ratio(sample.value.current, settings.value.current_high) * 25
  const faultRisk = ['abnormal_stop', 'unexpected_current'].includes(sample.value.fan_status) ? 18 : 0
  return clamp(Math.round(tempRisk + humRisk + smokeRisk + currentRisk + faultRisk), 0, 100)
})
const stateSummary = computed(() => {
  if (alarmLevel.value === 'normal') return '环境、烟雾、电流与风扇负载均在设定区间内，数据链路可闭环展示。'
  if (alarmLevel.value === 'notice') return '烟雾值接近提醒线，前端已进入观察态，建议继续查看趋势。'
  if (alarmLevel.value === 'warning') return '存在超过阈值或负载异常的监测项，建议现场确认传感器与风扇状态。'
  return '已触发危险报警，建议立即切断负载并检查实验室环境与 12V 风扇线路。'
})
const metricCards = computed(() => [
  {
    key: 'temperature',
    label: '环境温度',
    icon: Thermometer,
    value: fixed(sample.value.temperature, 1),
    unit: '℃',
    percent: ratio(sample.value.temperature, settings.value.temperature_limit) * 100,
    level: metricLevel(sample.value.temperature, settings.value.temperature_limit),
    note: `上限 ${settings.value.temperature_limit} ℃`,
  },
  {
    key: 'humidity',
    label: '环境湿度',
    icon: Droplets,
    value: fixed(sample.value.humidity, 0),
    unit: '%RH',
    percent: ratio(sample.value.humidity, settings.value.humidity_limit) * 100,
    level: metricLevel(sample.value.humidity, settings.value.humidity_limit),
    note: `上限 ${settings.value.humidity_limit} %RH`,
  },
  {
    key: 'smoke',
    label: '烟雾浓度',
    icon: Flame,
    value: fixed(sample.value.smoke, 0),
    unit: 'ADC',
    percent: ratio(sample.value.smoke, settings.value.smoke_danger) * 100,
    level: sample.value.smoke > settings.value.smoke_danger ? 'danger' : sample.value.smoke > settings.value.smoke_warning ? 'warning' : 'normal',
    note: `提醒 ${settings.value.smoke_warning} / 危险 ${settings.value.smoke_danger}`,
  },
  {
    key: 'current',
    label: sample.value.fan_status === 'not_connected' ? '电流模块' : '风扇电流',
    icon: Activity,
    value: sample.value.fan_status === 'not_connected' ? '未接' : fixed(sample.value.current, 2),
    unit: sample.value.fan_status === 'not_connected' ? '' : 'A',
    percent: sample.value.fan_status === 'not_connected' ? 0 : ratio(sample.value.current, settings.value.current_high) * 100,
    level: sample.value.fan_status === 'not_connected'
      ? 'normal'
      : sample.value.current > settings.value.current_high ? 'danger' : sample.value.current < settings.value.current_low && relayOn.value ? 'warning' : 'normal',
    note: sample.value.fan_status === 'not_connected'
      ? '当前只验证 DHT / MQ / 蜂鸣器'
      : `正常 ${settings.value.current_low}-${settings.value.current_high} A`,
  },
])
const linkNodes = computed(() => [
  { name: 'ESP32 节点', detail: status.value.online ? '在线采集' : '离线等待', icon: Cpu, ok: Boolean(status.value.online || simulation.value) },
  { name: 'WiFi 上行', detail: simulation.value ? '本地模拟' : 'HTTP POST', icon: Wifi, ok: !apiError.value },
  { name: 'Flask 后端', detail: apiError.value || '接口可用', icon: Server, ok: !apiError.value },
  { name: 'SQLite 数据库', detail: '采样/告警/命令', icon: Database, ok: !apiError.value },
])
const flowNodes = computed(() => [
  { name: '传感器', detail: 'DHT / MQ / ACS712', icon: Radio },
  { name: 'ESP32', detail: 'ADC 采样与继电器', icon: Cpu },
  { name: 'HTTP API', detail: '/api/upload', icon: Router },
  { name: '后端', detail: '计算功率与报警', icon: Server },
  { name: '数据库', detail: 'SQLite 持久化', icon: Database },
  { name: '前端', detail: '可视化与控制', icon: Cloud },
])
const sampleRows = computed(() => [
  { name: '温度传感器', value: `${fixed(sample.value.temperature, 1)} ℃`, state: metricCards.value[0].level === 'normal' ? '正常' : '越限' },
  { name: '湿度传感器', value: `${fixed(sample.value.humidity, 0)} %RH`, state: metricCards.value[1].level === 'normal' ? '正常' : '越限' },
  { name: '烟雾传感器', value: `${fixed(sample.value.smoke, 0)} ADC`, state: metricCards.value[2].level === 'normal' ? '正常' : '预警' },
  {
    name: '电流检测',
    value: sample.value.fan_status === 'not_connected' ? '未接入' : `${fixed(sample.value.current, 2)} A`,
    state: sample.value.fan_status === 'not_connected' ? '跳过' : metricCards.value[3].level === 'normal' ? '正常' : '异常',
  },
  {
    name: '估算功率',
    value: sample.value.fan_status === 'not_connected' ? '未启用' : `${fixed(sample.value.power, 2)} W`,
    state: sample.value.fan_status === 'not_connected' ? '待接 ACS712' : '12V x I',
  },
  { name: '控制回路', value: relayOn.value ? 'ON' : 'OFF', state: simulation.value ? '模拟' : '下发' },
])

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, Number(value) || 0))
}

function ratio(value, limit) {
  if (!limit) return 0
  return clamp(Number(value) / Number(limit), 0, 1)
}

function metricLevel(value, limit) {
  const r = ratio(value, limit)
  if (r >= 1) return 'danger'
  if (r >= 0.85) return 'warning'
  return 'normal'
}

function fixed(value, digits) {
  return Number(value || 0).toFixed(digits)
}

function shortTime(value) {
  if (!value || value === '--') return '--'
  const text = String(value)
  return text.includes(' ') ? text.slice(11, 19) : text.slice(0, 19)
}

function alarmLevelName(level) {
  return ({ danger: '危险', warning: '警告', notice: '提醒', normal: '正常' }[level] || '记录')
}

function alarmTypeName(type) {
  return ({ temperature: '温度', humidity: '湿度', smoke: '烟雾', current: '电流', device: '设备' }[type] || type || '系统')
}

function alarmText(alarm) {
  const message = alarm.alarm_message || alarm.text || ''
  return message
    .replace('temperature is too high', '温度超过上限')
    .replace('humidity is too high', '湿度超过上限')
    .replace('smoke value is dangerous', '烟雾达到危险阈值')
    .replace('smoke value is elevated', '烟雾超过提醒阈值')
    .replace('current is too high', '风扇电流过高')
    .replace('relay is on but fan current is near zero', '继电器开启但风扇电流接近 0')
    .replace('relay is off but current is detected', '继电器关闭但检测到电流')
}

function toggleMode() {
  simulation.value = !simulation.value
  apiError.value = ''
  refreshAll().catch(() => {})
}

function randomAround(base, spread, digits = 1) {
  return Number((base + (Math.random() - 0.5) * spread).toFixed(digits))
}

function makeSimSample() {
  const current = relayOn.value ? randomAround(0.45, 0.18, 2) : 0
  const createdAt = new Date().toLocaleTimeString()
  return {
    device_id: 'lab-node-01',
    temperature: randomAround(26.5, 1.8, 1),
    humidity: Math.round(randomAround(55, 5, 0)),
    smoke: Math.round(randomAround(235, 70, 0)),
    current,
    voltage: relayOn.value ? 12.0 : 0,
    power: Number((12.0 * current).toFixed(2)),
    relay: relayOn.value ? 1 : 0,
    fan_status: relayOn.value ? 'running' : 'stopped',
    created_at: createdAt,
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
    apiError.value = ''
    sample.value = next
    relayOn.value = Boolean(next.relay)
    history.value.push(next)
    history.value = history.value.slice(-30)
    const wh = history.value.reduce((sum, item) => sum + item.power * 2 / 3600, 0)
    const runMinutes = history.value.filter(i => i.relay).length * 2 / 60
    stats.value = {
      today: { energy_wh: wh, energy_kwh: wh / 1000, run_minutes: runMinutes },
      total: { energy_wh: wh, energy_kwh: wh / 1000, run_minutes: runMinutes },
    }
    status.value = { device_id: next.device_id, online: true, last_seen: next.created_at, fan_status: next.fan_status }
    updateChart()
    return
  }

  try {
    const [latest, nextStatus, nextStats, nextSettings, nextHistory, nextAlarms] = await Promise.all([
      apiGet('/api/latest'),
      apiGet('/api/status'),
      apiGet('/api/stats'),
      apiGet('/api/settings'),
      apiGet('/api/history?limit=30'),
      apiGet('/api/alarms?limit=20'),
    ])
    const relay = Boolean(latest.relay)
    const keepPendingRelay = pendingRelayTarget.value !== null &&
      Date.now() < relayPendingUntil &&
      relay !== pendingRelayTarget.value
    const displayRelay = keepPendingRelay ? pendingRelayTarget.value : relay
    if (!keepPendingRelay) {
      pendingRelayTarget.value = null
    }
    sample.value = {
      ...latest,
      temperature: Number(latest.temperature || 0),
      humidity: Number(latest.humidity || 0),
      smoke: Number(latest.smoke || 0),
      current: Number(latest.current || 0),
      voltage: Number(latest.voltage ?? (relay ? nextSettings.rated_voltage : 0)),
      power: Number(latest.power || 0),
      relay: displayRelay ? 1 : 0,
      fan_status: keepPendingRelay
        ? (displayRelay ? 'running' : 'stopped')
        : latest.fan_status || nextStatus.fan_status || 'stopped',
    }
    relayOn.value = displayRelay
    status.value = nextStatus
    stats.value = nextStats
    if (!settingsEditing.value) {
      settings.value = nextSettings
    }
    history.value = nextHistory
    alarms.value = nextAlarms
    apiError.value = ''
    updateChart()
  } catch (error) {
    apiError.value = '接口未连接'
    status.value = { ...status.value, online: false }
    throw error
  }
}

async function refreshHistory() {
  if (!simulation.value) {
    history.value = await apiGet('/api/history?limit=30')
  }
  updateChart()
}

async function saveSettings() {
  if (simulation.value) return
  const payload = Object.fromEntries(
    Object.entries(settings.value)
      .filter(([, value]) => value !== '' && value !== null && Number.isFinite(Number(value)))
      .map(([key, value]) => [key, Number(value)])
  )
  const response = await apiPost('/api/settings', payload)
  settings.value = response.settings || response
  settingsEditing.value = false
  await refreshAll()
}

async function toggleRelay() {
  const nextRelay = !relayOn.value
  relayOn.value = nextRelay
  pendingRelayTarget.value = nextRelay
  relayPendingUntil = Date.now() + 8000
  if (!simulation.value) {
    await apiPost('/api/control', { device_id: 'lab-node-01', command: nextRelay ? 'ON' : 'OFF' })
  }
}

function updateClock() {
  nowText.value = new Date().toLocaleString()
}

function updateChart() {
  if (!chart) return
  const rows = history.value
  const temperatureData = rows.map(i => Number(i.temperature || 0))
  const humidityData = rows.map(i => Number(i.humidity || 0))
  const smokeData = rows.map(i => Number(i.smoke || 0))
  const currentData = rows.map(i => Number(i.current || 0))
  const environmentRange = paddedRange([...temperatureData, ...humidityData], 1.8, 0.8)
  const smokeRange = paddedRange(smokeData, 60, 20)
  const currentRange = paddedRange(currentData, 0.08, 0.02, { includeZero: true })

  chart.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(10, 15, 18, 0.94)',
      borderColor: 'rgba(98, 230, 255, 0.35)',
      textStyle: { color: '#e9fbff' },
      formatter: chartTooltipFormatter,
    },
    legend: {
      top: 0,
      right: 6,
      icon: 'roundRect',
      itemWidth: 18,
      itemHeight: 8,
      textStyle: { color: '#8fa7ae' },
      data: ['温度', '湿度', '烟雾', '电流'],
    },
    grid: { left: 44, right: 74, top: 48, bottom: 34 },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: rows.map((item, index) => shortTime(item.created_at) || String(index + 1)),
      axisLabel: { color: '#718b94' },
      axisLine: { lineStyle: { color: 'rgba(126, 160, 170, 0.32)' } },
      axisTick: { show: false },
    },
    yAxis: [
      {
        type: 'value',
        name: '温湿度',
        min: environmentRange.min,
        max: environmentRange.max,
        axisLabel: { color: '#718b94' },
        splitLine: { lineStyle: { color: 'rgba(126, 160, 170, 0.12)' } },
      },
      {
        type: 'value',
        name: '烟雾 ADC',
        position: 'right',
        min: smokeRange.min,
        max: smokeRange.max,
        axisLabel: { color: '#f5bd4f' },
        splitLine: { show: false },
      },
      {
        type: 'value',
        name: '电流 A',
        position: 'right',
        offset: 48,
        min: currentRange.min,
        max: currentRange.max,
        axisLabel: {
          color: '#3ff0a2',
          formatter: value => Number(value).toFixed(1),
        },
        splitLine: { show: false },
      },
    ],
    series: [
      lineSeries('温度', temperatureData, '#ff6b4a'),
      lineSeries('湿度', humidityData, '#42d7ff'),
      lineSeries('烟雾', smokeData, '#f5bd4f', 1),
      lineSeries('电流', currentData, '#3ff0a2', 2),
    ],
  })
}

function paddedRange(values, minSpan, padding, options = {}) {
  const valid = values.filter(value => Number.isFinite(value))
  if (valid.length === 0) {
    return { min: 0, max: minSpan }
  }

  let min = Math.min(...valid)
  let max = Math.max(...valid)
  const center = (min + max) / 2
  const span = Math.max(max - min, minSpan)
  min = center - span / 2 - padding
  max = center + span / 2 + padding

  if (options.includeZero && min > 0) {
    min = 0
  }

  const step = minSpan >= 10 ? 10 : minSpan >= 1 ? 0.5 : 0.01
  return {
    min: Math.max(0, Math.floor(min / step) * step),
    max: Math.ceil(max / step) * step,
  }
}

function chartTooltipFormatter(params) {
  const rows = Array.isArray(params) ? params : [params]
  const title = rows[0]?.axisValueLabel || ''
  const lines = rows.map(item => {
    const value = Number(Array.isArray(item.value) ? item.value[1] : item.value)
    const unit = chartUnit(item.seriesName)
    return `${item.marker}${item.seriesName}<span style="float:right;margin-left:18px;font-weight:700">${formatChartValue(item.seriesName, value)} ${unit}</span>`
  })
  return `<div style="min-width:180px"><div style="margin-bottom:8px;color:#b8ccd3">${title}</div>${lines.join('<br/>')}</div>`
}

function chartUnit(name) {
  return ({ 温度: '℃', 湿度: '%RH', 烟雾: 'ADC', 电流: 'A' }[name] || '')
}

function formatChartValue(name, value) {
  if (!Number.isFinite(value)) return '--'
  if (name === '温度') return value.toFixed(1)
  if (name === '湿度' || name === '烟雾') return value.toFixed(0)
  if (name === '电流') return value.toFixed(2)
  return String(value)
}

function lineSeries(name, data, color, yAxisIndex = 0) {
  return {
    name,
    type: 'line',
    smooth: true,
    showSymbol: false,
    yAxisIndex,
    data,
    color,
    lineStyle: { width: 3, shadowColor: color, shadowBlur: 12 },
    areaStyle: {
      opacity: 0.12,
      color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color },
        { offset: 1, color: 'rgba(0,0,0,0)' },
      ]),
    },
  }
}

onMounted(async () => {
  updateClock()
  clockTimer = setInterval(updateClock, 1000)
  await nextTick()
  chart = echarts.init(chartRef.value, null, { renderer: 'canvas' })
  window.addEventListener('resize', resizeChart)
  await refreshAll()
  timer = setInterval(() => refreshAll().catch(() => {}), 1000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  if (clockTimer) clearInterval(clockTimer)
  window.removeEventListener('resize', resizeChart)
  chart?.dispose()
})
</script>
