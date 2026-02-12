import { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import {
  Shield, Users, Wifi, ArrowUpFromLine, ArrowDownToLine,
  Plus, LogOut, RefreshCw, Trash2, QrCode, Copy,
  Pencil, X, Check, Activity
} from "lucide-react"
import {
  Button, Input, Label, Card, CardHeader, CardTitle, CardContent,
  Badge, Switch, Textarea
} from "@/components/ui"
import { api, formatBytes, timeAgo, cn } from "@/lib/utils"
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts"

/* ============ Stat Card ============ */
function StatCard({ label, value, icon: Icon, accent }) {
  return (
    <Card className="p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-muted-foreground">{label}</span>
        <Icon className={cn("w-4 h-4", accent ? "text-primary" : "text-muted-foreground")} />
      </div>
      <p className={cn("text-xl font-bold", accent && "text-primary")}>{value}</p>
    </Card>
  )
}

/* ============ Peer Card ============ */
function PeerCard({ peer, onRefresh, onShowConfig, onEdit }) {
  const [toggling, setToggling] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)

  const handleToggle = async () => {
    setToggling(true)
    try {
      await api(`/api/peers/${peer.id}/toggle`, { method: "POST" })
      onRefresh()
    } finally {
      setToggling(false)
    }
  }

  const handleDelete = async () => {
    if (!confirmDelete) {
      setConfirmDelete(true)
      setTimeout(() => setConfirmDelete(false), 3000)
      return
    }
    setDeleting(true)
    try {
      await api(`/api/peers/${peer.id}`, { method: "DELETE" })
      onRefresh()
    } finally {
      setDeleting(false)
      setConfirmDelete(false)
    }
  }

  const totalMonth = peer.current_month_upload + peer.current_month_download
  const quotaBytes = peer.monthly_quota_gb ? peer.monthly_quota_gb * 1024 * 1024 * 1024 : null
  const quotaPercent = quotaBytes ? Math.min((totalMonth / quotaBytes) * 100, 100) : null

  return (
    <Card className="p-4">
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={cn("w-2 h-2 rounded-full", peer.is_online ? "bg-emerald-400" : "bg-zinc-600")} />
            <span className="font-semibold text-sm truncate">{peer.name}</span>
            {!peer.enabled && <Badge variant="destructive">Disabled</Badge>}
            {peer.is_online && <Badge variant="success">Online</Badge>}
          </div>

          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground mt-1">
            <span>{peer.ip_address}</span>
            {peer.email && <span>{peer.email}</span>}
            <span>Last seen: {timeAgo(peer.last_handshake)}</span>
          </div>

          {/* Traffic */}
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs mt-2">
            <span className="text-emerald-400">
              <ArrowUpFromLine className="w-3 h-3 inline mr-1" />
              {formatBytes(peer.current_month_upload)}
            </span>
            <span className="text-blue-400">
              <ArrowDownToLine className="w-3 h-3 inline mr-1" />
              {formatBytes(peer.current_month_download)}
            </span>
            {peer.speed_limit_mbps && (
              <span className="text-amber-400">
                <Activity className="w-3 h-3 inline mr-1" />
                {peer.speed_limit_mbps} Mbps limit
              </span>
            )}
          </div>

          {/* Quota bar */}
          {quotaPercent !== null && (
            <div className="mt-2">
              <div className="flex justify-between text-xs mb-1">
                <span className="text-muted-foreground">Monthly Quota</span>
                <span className={quotaPercent > 90 ? "text-destructive" : "text-muted-foreground"}>
                  {formatBytes(totalMonth)} / {peer.monthly_quota_gb} GB
                </span>
              </div>
              <div className="h-1.5 bg-secondary rounded-full overflow-hidden">
                <div
                  className={cn(
                    "h-full rounded-full transition-all",
                    quotaPercent > 90 ? "bg-destructive" : quotaPercent > 70 ? "bg-amber-500" : "bg-primary"
                  )}
                  style={{ width: `${quotaPercent}%` }}
                />
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-1 shrink-0">
          <Switch checked={peer.enabled} onCheckedChange={handleToggle} />
          <Button variant="ghost" size="icon" onClick={onShowConfig} title="Show Config">
            <QrCode className="w-4 h-4" />
          </Button>
          <Button variant="ghost" size="icon" onClick={onEdit} title="Edit">
            <Pencil className="w-4 h-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={handleDelete}
            disabled={deleting}
            title={confirmDelete ? "Click again to confirm" : "Delete"}
          >
            <Trash2 className={cn("w-4 h-4", confirmDelete && "text-destructive")} />
          </Button>
        </div>
      </div>
    </Card>
  )
}

/* ============ Add Peer Modal ============ */
function AddPeerModal({ onClose, onCreated }) {
  const [form, setForm] = useState({ name: "", email: "", speed_limit_mbps: "", monthly_quota_gb: "", notes: "" })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError("")
    try {
      const body = {
        name: form.name,
        email: form.email || null,
        speed_limit_mbps: form.speed_limit_mbps ? parseFloat(form.speed_limit_mbps) : null,
        monthly_quota_gb: form.monthly_quota_gb ? parseFloat(form.monthly_quota_gb) : null,
        notes: form.notes || null,
      }
      const peer = await api("/api/peers", { method: "POST", body: JSON.stringify(body) })
      onCreated(peer)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal onClose={onClose} title="Add New Peer">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <Label>Name *</Label>
          <Input
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            placeholder="e.g. Melih's iPhone"
            autoFocus
            className="mt-1"
          />
        </div>
        <div>
          <Label>Email</Label>
          <Input
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            placeholder="Optional"
            className="mt-1"
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <Label>Speed Limit (Mbps)</Label>
            <Input
              type="number"
              step="0.1"
              min="0"
              value={form.speed_limit_mbps}
              onChange={(e) => setForm({ ...form, speed_limit_mbps: e.target.value })}
              placeholder="Unlimited"
              className="mt-1"
            />
          </div>
          <div>
            <Label>Monthly Quota (GB)</Label>
            <Input
              type="number"
              step="0.1"
              min="0"
              value={form.monthly_quota_gb}
              onChange={(e) => setForm({ ...form, monthly_quota_gb: e.target.value })}
              placeholder="Unlimited"
              className="mt-1"
            />
          </div>
        </div>
        <div>
          <Label>Notes</Label>
          <Textarea
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            placeholder="Optional notes"
            className="mt-1"
            rows={2}
          />
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <div className="flex gap-2 justify-end">
          <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={loading || !form.name}>
            {loading ? "Creating..." : "Create Peer"}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

/* ============ Edit Peer Modal ============ */
function EditPeerModal({ peer, onClose, onSaved }) {
  const [form, setForm] = useState({
    name: peer.name,
    email: peer.email || "",
    speed_limit_mbps: peer.speed_limit_mbps ?? "",
    monthly_quota_gb: peer.monthly_quota_gb ?? "",
    notes: peer.notes || "",
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError("")
    try {
      const body = {
        name: form.name,
        email: form.email || null,
        speed_limit_mbps: form.speed_limit_mbps !== "" ? parseFloat(form.speed_limit_mbps) : null,
        monthly_quota_gb: form.monthly_quota_gb !== "" ? parseFloat(form.monthly_quota_gb) : null,
        notes: form.notes || null,
      }
      await api(`/api/peers/${peer.id}`, { method: "PATCH", body: JSON.stringify(body) })
      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal onClose={onClose} title={`Edit: ${peer.name}`}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <Label>Name</Label>
          <Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="mt-1" />
        </div>
        <div>
          <Label>Email</Label>
          <Input
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            className="mt-1"
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <Label>Speed Limit (Mbps)</Label>
            <Input
              type="number"
              step="0.1"
              min="0"
              value={form.speed_limit_mbps}
              onChange={(e) => setForm({ ...form, speed_limit_mbps: e.target.value })}
              placeholder="Unlimited"
              className="mt-1"
            />
          </div>
          <div>
            <Label>Monthly Quota (GB)</Label>
            <Input
              type="number"
              step="0.1"
              min="0"
              value={form.monthly_quota_gb}
              onChange={(e) => setForm({ ...form, monthly_quota_gb: e.target.value })}
              placeholder="Unlimited"
              className="mt-1"
            />
          </div>
        </div>
        <div>
          <Label>Notes</Label>
          <Textarea
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            className="mt-1"
            rows={2}
          />
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <div className="flex gap-2 justify-end">
          <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={loading}>
            {loading ? "Saving..." : "Save Changes"}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

/* ============ Config Modal ============ */
function ConfigModal({ peerId, onClose }) {
  const [config, setConfig] = useState(null)
  const [loading, setLoading] = useState(true)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    api(`/api/peers/${peerId}/config`).then(setConfig).finally(() => setLoading(false))
  }, [peerId])

  const handleCopy = () => {
    navigator.clipboard.writeText(config.config_text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <Modal onClose={onClose} title="Client Configuration">
      {loading ? (
        <div className="flex justify-center py-8">
          <RefreshCw className="w-5 h-5 animate-spin text-primary" />
        </div>
      ) : config ? (
        <div className="space-y-4">
          {/* QR Code */}
          <div className="flex justify-center p-4 bg-white rounded-lg">
            <div className="qr-container" dangerouslySetInnerHTML={{ __html: config.qr_svg }} />
          </div>
          <p className="text-xs text-center text-muted-foreground">
            Scan with WireGuard app on your phone
          </p>

          {/* Config Text */}
          <div className="relative">
            <pre className="p-3 bg-secondary rounded-lg text-xs overflow-x-auto whitespace-pre-wrap break-all">
              {config.config_text}
            </pre>
            <Button
              variant="outline"
              size="sm"
              className="absolute top-2 right-2"
              onClick={handleCopy}
            >
              {copied ? <Check className="w-3 h-3 mr-1" /> : <Copy className="w-3 h-3 mr-1" />}
              {copied ? "Copied" : "Copy"}
            </Button>
          </div>
        </div>
      ) : (
        <p className="text-sm text-destructive">Failed to load config</p>
      )}
    </Modal>
  )
}

/* ============ Modal Wrapper ============ */
function Modal({ children, onClose, title }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <div className="relative w-full max-w-md bg-card border rounded-xl shadow-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 border-b">
          <h3 className="font-semibold text-sm">{title}</h3>
          <Button variant="ghost" size="icon" onClick={onClose}>
            <X className="w-4 h-4" />
          </Button>
        </div>
        <div className="p-4">{children}</div>
      </div>
    </div>
  )
}

/* ============ Main Dashboard ============ */
export default function Dashboard() {
  const navigate = useNavigate()
  const [stats, setStats] = useState(null)
  const [peers, setPeers] = useState([])
  const [serverStatus, setServerStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [showAddModal, setShowAddModal] = useState(false)
  const [showConfig, setShowConfig] = useState(null)
  const [editingPeer, setEditingPeer] = useState(null)
  const [globalTraffic, setGlobalTraffic] = useState([])
  const [trafficPeriod, setTrafficPeriod] = useState("day")

  const fetchAll = async () => {
    try {
      const [s, p, srv, t] = await Promise.all([
        api("/api/dashboard"),
        api("/api/peers"),
        api("/api/server/status"),
        api(`/api/traffic/global?period=${trafficPeriod}`),
      ])
      setStats(s)
      setPeers(p)
      setServerStatus(srv)
      setGlobalTraffic(t)
    } catch (err) {
      if (err.message === "Unauthorized") return
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchAll()
    const interval = setInterval(fetchAll, 15000)
    return () => clearInterval(interval)
  }, [trafficPeriod])

  const handleLogout = () => {
    localStorage.removeItem("token")
    navigate("/login")
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <RefreshCw className="w-6 h-6 animate-spin text-primary" />
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border/50 bg-card/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Shield className="w-5 h-5 text-primary" />
            <span className="font-bold text-sm tracking-tight">WG Manager</span>
            {serverStatus?.is_running ? (
              <Badge variant="success">Online</Badge>
            ) : (
              <Badge variant="destructive">Offline</Badge>
            )}
          </div>
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="icon" onClick={fetchAll} title="Refresh">
              <RefreshCw className="w-4 h-4" />
            </Button>
            <Button variant="ghost" size="icon" onClick={handleLogout} title="Logout">
              <LogOut className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <StatCard label="Total Peers" value={stats?.total_peers || 0} icon={Users} />
          <StatCard label="Online" value={stats?.online_peers || 0} icon={Wifi} accent />
          <StatCard label="Month Upload" value={formatBytes(stats?.current_month_upload || 0)} icon={ArrowUpFromLine} />
          <StatCard label="Month Download" value={formatBytes(stats?.current_month_download || 0)} icon={ArrowDownToLine} />
        </div>

        {/* Traffic Chart */}
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm">Network Traffic</CardTitle>
              <div className="flex gap-1">
                {["hour", "day", "week", "month"].map((p) => (
                  <Button
                    key={p}
                    variant={trafficPeriod === p ? "default" : "ghost"}
                    size="sm"
                    className="text-xs h-7 px-2"
                    onClick={() => setTrafficPeriod(p)}
                  >
                    {p === "hour" ? "24H" : p === "day" ? "30D" : p === "week" ? "12W" : "12M"}
                  </Button>
                ))}
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="h-[200px]">
              {globalTraffic.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={globalTraffic}>
                    <defs>
                      <linearGradient id="colorUp" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                      </linearGradient>
                      <linearGradient id="colorDown" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(0 0% 14%)" />
                    <XAxis
                      dataKey="timestamp"
                      tick={{ fontSize: 10, fill: "hsl(0 0% 55%)" }}
                      tickFormatter={(v) => {
                        const d = new Date(v)
                        if (trafficPeriod === "hour") return d.getHours() + ":00"
                        return `${d.getMonth() + 1}/${d.getDate()}`
                      }}
                    />
                    <YAxis tick={{ fontSize: 10, fill: "hsl(0 0% 55%)" }} tickFormatter={(v) => formatBytes(v)} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "hsl(0 0% 6%)",
                        border: "1px solid hsl(0 0% 14%)",
                        borderRadius: "6px",
                        fontSize: "12px",
                      }}
                      formatter={(v) => formatBytes(v)}
                      labelFormatter={(v) => new Date(v).toLocaleString()}
                    />
                    <Area type="monotone" dataKey="upload" stroke="#22c55e" fill="url(#colorUp)" name="Upload" />
                    <Area type="monotone" dataKey="download" stroke="#3b82f6" fill="url(#colorDown)" name="Download" />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-full flex items-center justify-center text-sm text-muted-foreground">
                  No traffic data yet. Stats are collected every 30 seconds.
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Peers */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Peers</h2>
            <Button size="sm" onClick={() => setShowAddModal(true)}>
              <Plus className="w-4 h-4 mr-1" /> Add Peer
            </Button>
          </div>

          {peers.length === 0 ? (
            <Card>
              <CardContent className="py-12 text-center">
                <Users className="w-10 h-10 mx-auto mb-3 text-muted-foreground" />
                <p className="text-sm text-muted-foreground">No peers yet. Add your first peer to get started.</p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-2">
              {peers.map((peer) => (
                <PeerCard
                  key={peer.id}
                  peer={peer}
                  onRefresh={fetchAll}
                  onShowConfig={() => setShowConfig(peer.id)}
                  onEdit={() => setEditingPeer(peer)}
                />
              ))}
            </div>
          )}
        </div>
      </main>

      {/* Modals */}
      {showAddModal && (
        <AddPeerModal
          onClose={() => setShowAddModal(false)}
          onCreated={(newPeer) => {
            setShowAddModal(false)
            setShowConfig(newPeer.id)
            fetchAll()
          }}
        />
      )}
      {showConfig && <ConfigModal peerId={showConfig} onClose={() => setShowConfig(null)} />}
      {editingPeer && (
        <EditPeerModal
          peer={editingPeer}
          onClose={() => setEditingPeer(null)}
          onSaved={() => {
            setEditingPeer(null)
            fetchAll()
          }}
        />
      )}
    </div>
  )
}
