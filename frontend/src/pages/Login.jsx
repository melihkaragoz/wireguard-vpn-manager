import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { Shield, ArrowRight, AlertCircle } from "lucide-react"
import { Button, Input } from "@/components/ui"
import { api } from "@/lib/utils"

export default function LoginPage() {
  const [password, setPassword] = useState("")
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError("")
    setLoading(true)
    try {
      const data = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ password }),
      })
      localStorage.setItem("token", data.access_token)
      navigate("/")
    } catch (err) {
      setError("Invalid password")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <div className="w-full max-w-sm">
        {/* Logo / Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-primary/10 border border-primary/20 mb-4">
            <Shield className="w-8 h-8 text-primary" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">WireGuard Manager</h1>
          <p className="text-sm text-muted-foreground mt-1">Enter admin password to continue</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoFocus
              className="h-11 bg-card"
            />
          </div>

          {error && (
            <div className="flex items-center gap-2 text-sm text-destructive">
              <AlertCircle className="w-4 h-4" />
              {error}
            </div>
          )}

          <Button type="submit" className="w-full h-11" disabled={loading || !password}>
            {loading ? "Authenticating..." : "Login"}
            {!loading && <ArrowRight className="w-4 h-4 ml-2" />}
          </Button>
        </form>

        <p className="text-xs text-center text-muted-foreground mt-6">
          Secured with JWT · Session expires in 24h
        </p>
      </div>
    </div>
  )
}
