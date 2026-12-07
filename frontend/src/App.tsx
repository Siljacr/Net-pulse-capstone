import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import './styles.css'
import './analytics.css'

const API_URL = 'http://127.0.0.1:8000'

type DeviceStatus = 'online' | 'offline'
type DeviceType = 'router' | 'switch' | 'server'

type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

type Summary = {
  total_devices: number
  online_count: number
  offline_count: number
}

type DeviceTypeStatus = {
  device_type: DeviceType
  online: number
  offline: number
}

type AlertCountByDevice = {
  device_id: string
  device_name: string
  alert_count: number
}

type LatestAlert = {
  alert_id: number
  device_id: string
  device_name: string
  message: string
  timestamp: string
}

type Analytics = {
  device_totals: { total: number; online: number; offline: number }
  device_type_status: DeviceTypeStatus[]
  total_alerts: number
  repeated_alert_device_count: number
  alert_counts_by_device: AlertCountByDevice[]
  repeated_alert_devices: AlertCountByDevice[]
  latest_alerts: LatestAlert[]
}

const emptyForm = {
  name: '',
  device_type: 'router' as DeviceType,
  ip_address: '',
  status: 'online' as DeviceStatus,
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [analytics, setAnalytics] = useState<Analytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState('')
  const [summary, setSummary] = useState<Summary>({ total_devices: 0, online_count: 0, offline_count: 0 })
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState<'all' | DeviceStatus>('all')
  const [deviceType, setDeviceType] = useState<'all' | DeviceType>('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [form, setForm] = useState(emptyForm)

  const loadAnalytics = async () => {
    setAnalyticsLoading(true)
    setAnalyticsError('')
    try {
      const response = await fetch(`${API_URL}/analytics/devices`)
      if (!response.ok) throw new Error('Could not load device analytics.')
      setAnalytics(await response.json())
    } catch (caught) {
      setAnalyticsError(caught instanceof Error ? caught.message : 'Could not load device analytics.')
    } finally {
      setAnalyticsLoading(false)
    }
  }

  const loadSummary = async () => {
    const response = await fetch(`${API_URL}/devices/summary`)
    if (!response.ok) throw new Error('Could not load inventory summary.')
    setSummary(await response.json())
  }

  const loadDevices = async () => {
    setLoading(true)
    setError('')
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (status !== 'all') params.set('status', status)
    if (deviceType !== 'all') params.set('device_type', deviceType)

    try {
      const response = await fetch(`${API_URL}/devices?${params}`)
      if (!response.ok) throw new Error('Could not load devices.')
      setDevices(await response.json())
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load devices.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSummary().catch((caught) => setError(caught instanceof Error ? caught.message : 'Could not load summary.'))
    loadAnalytics()
  }, [])

  useEffect(() => {
    const timer = window.setTimeout(loadDevices, 200)
    return () => window.clearTimeout(timer)
  }, [search, status, deviceType])

  const clearFilters = () => {
    setSearch('')
    setStatus('all')
    setDeviceType('all')
  }

  const closeModal = () => {
    if (submitting) return
    setModalOpen(false)
    setFormError('')
  }

  const submitDevice = async (event: FormEvent) => {
    event.preventDefault()
    setFormError('')

    if (!form.name.trim()) {
      setFormError('Device name is required.')
      return
    }
    const parts = form.ip_address.trim().split('.').map(Number)
    if (parts.length !== 4 || parts.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) {
      setFormError('Enter a valid IPv4 address.')
      return
    }

    setSubmitting(true)
    try {
      const response = await fetch(`${API_URL}/devices`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...form, name: form.name.trim(), ip_address: form.ip_address.trim() }),
      })
      const body = await response.json()
      if (!response.ok) {
        throw new Error(body.detail || 'Device registration failed.')
      }

      setSuccess(`${body.name} was registered successfully.`)
      setForm(emptyForm)
      setModalOpen(false)
      await Promise.all([loadDevices(), loadSummary(), loadAnalytics()])
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : 'Unable to connect to NetPulse.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">NP</span>
          <div>
            <strong>NetPulse</strong>
            <span>Device operations</span>
          </div>
        </div>
        <button className="primary-button" type="button" onClick={() => setModalOpen(true)}>
          <span aria-hidden="true">+</span> Add Device
        </button>
      </header>

      <main>
        {success && (
          <div className="notice success-notice" role="status">
            <span>{success}</span>
            <button type="button" aria-label="Dismiss" onClick={() => setSuccess('')}>×</button>
          </div>
        )}

        <section className="summary-grid" aria-label="Inventory summary">
          <article className="summary-card">
            <span className="summary-label">Total devices</span>
            <strong>{summary.total_devices}</strong>
          </article>
          <article className="summary-card online-card">
            <span className="summary-label">Online</span>
            <strong>{summary.online_count}</strong>
          </article>
          <article className="summary-card offline-card">
            <span className="summary-label">Offline</span>
            <strong>{summary.offline_count}</strong>
          </article>
        </section>

        <section className="analytics-grid" aria-label="Advanced analytics">
          <article className="analytics-panel device-analytics">
            <div className="panel-heading compact-heading">
              <div>
                <p className="eyebrow">SQL grouped totals</p>
                <h2>Device Analytics</h2>
              </div>
            </div>
            {analyticsLoading ? (
              <div className="analytics-state">Loading analytics...</div>
            ) : analyticsError ? (
              <div className="notice error-notice" role="alert">{analyticsError}</div>
            ) : analytics && (
              <div className="distribution-list">
                {analytics.device_type_status.map((item) => {
                  const total = item.online + item.offline
                  const onlineWidth = total === 0 ? 0 : (item.online / total) * 100
                  const offlineWidth = total === 0 ? 0 : (item.offline / total) * 100
                  return (
                    <div className="distribution-row" key={item.device_type}>
                      <div className="distribution-label">
                        <strong>{item.device_type}</strong>
                        <span>{total} devices</span>
                      </div>
                      <div className="stacked-bar" aria-label={`${item.device_type}: ${item.online} online, ${item.offline} offline`}>
                        <span className="online-bar" style={{ width: `${onlineWidth}%` }} />
                        <span className="offline-bar" style={{ width: `${offlineWidth}%` }} />
                      </div>
                      <div className="distribution-counts"><span><i className="online-dot" />{item.online} online</span><span><i className="offline-dot" />{item.offline} offline</span></div>
                    </div>
                  )
                })}
              </div>
            )}
          </article>

          <article className="analytics-panel alert-analytics">
            <div className="panel-heading compact-heading">
              <div>
                <p className="eyebrow">JOIN and HAVING</p>
                <h2>Alert Analytics</h2>
              </div>
            </div>
            {analyticsLoading ? (
              <div className="analytics-state">Loading analytics...</div>
            ) : analyticsError ? (
              <div className="notice error-notice" role="alert">{analyticsError}</div>
            ) : analytics && (
              <>
                <div className="alert-kpis">
                  <div><span>Total alerts</span><strong>{analytics.total_alerts}</strong></div>
                  <div><span>Repeated devices</span><strong>{analytics.repeated_alert_device_count}</strong></div>
                </div>

                <div className="repeated-alerts">
                  <h3>Repeated alert devices</h3>
                  {analytics.repeated_alert_devices.length === 0 ? (
                    <p className="analytics-empty">No devices exceed one alert.</p>
                  ) : (
                    <table>
                      <thead><tr><th>Device</th><th>Alerts</th></tr></thead>
                      <tbody>{analytics.repeated_alert_devices.map((item) => (
                        <tr key={item.device_id}><td>{item.device_name}</td><td><strong>{item.alert_count}</strong></td></tr>
                      ))}</tbody>
                    </table>
                  )}
                </div>

                <div className="latest-alerts">
                  <h3>Latest alerts</h3>
                  {analytics.latest_alerts.length === 0 ? (
                    <p className="analytics-empty">No alert records are currently available.</p>
                  ) : analytics.latest_alerts.map((item) => (
                    <div className="latest-alert-card" key={item.alert_id}>
                      <div><strong>{item.device_name}</strong><span>{new Date(item.timestamp).toLocaleString()}</span></div>
                      <p>{item.message}</p>
                    </div>
                  ))}
                </div>
              </>
            )}
          </article>
        </section>

        <section className="inventory-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Inventory</p>
              <h1>Network devices</h1>
            </div>
          </div>

          <div className="filter-bar">
            <label className="search-control">
              <span className="search-icon" aria-hidden="true">⌕</span>
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search name or IP address"
                aria-label="Search devices"
              />
            </label>
            <label>
              <span>Status</span>
              <select value={status} onChange={(event) => setStatus(event.target.value as 'all' | DeviceStatus)}>
                <option value="all">All statuses</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label>
              <span>Device type</span>
              <select value={deviceType} onChange={(event) => setDeviceType(event.target.value as 'all' | DeviceType)}>
                <option value="all">All types</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <button className="secondary-button" type="button" onClick={clearFilters}>Clear Filters</button>
          </div>

          {error && <div className="notice error-notice" role="alert">{error}</div>}

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Device</th>
                  <th>Type</th>
                  <th>IP address</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan={4} className="table-state">Loading devices...</td></tr>
                ) : devices.length === 0 ? (
                  <tr><td colSpan={4} className="table-state">No devices match the selected filters.</td></tr>
                ) : devices.map((device) => (
                  <tr key={device.device_id}>
                    <td><strong>{device.name}</strong></td>
                    <td><span className="type-badge">{device.device_type}</span></td>
                    <td className="ip-cell">{device.ip_address}</td>
                    <td><span className={`status-badge ${device.status}`}><i />{device.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </main>

      {modalOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && closeModal()}>
          <section className="modal" role="dialog" aria-modal="true" aria-labelledby="add-device-title">
            <div className="modal-heading">
              <div>
                <p className="eyebrow">New inventory item</p>
                <h2 id="add-device-title">Add Device</h2>
              </div>
              <button className="icon-button" type="button" aria-label="Close" onClick={closeModal}>×</button>
            </div>

            <form onSubmit={submitDevice}>
              {formError && <div className="notice error-notice" role="alert">{formError}</div>}
              <label>
                <span>Device name</span>
                <input
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  placeholder="Chennai-Edge-Router"
                  maxLength={100}
                  required
                />
              </label>
              <div className="form-grid">
                <label>
                  <span>Device type</span>
                  <select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}>
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <label>
                  <span>Status</span>
                  <select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceStatus })}>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
              </div>
              <label>
                <span>IP address</span>
                <input
                  value={form.ip_address}
                  onChange={(event) => setForm({ ...form, ip_address: event.target.value })}
                  placeholder="192.168.80.10"
                  inputMode="decimal"
                  required
                />
              </label>
              <div className="modal-actions">
                <button className="secondary-button" type="button" onClick={closeModal} disabled={submitting}>Cancel</button>
                <button className="primary-button" type="submit" disabled={submitting}>{submitting ? 'Registering...' : 'Register Device'}</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}

export default App
