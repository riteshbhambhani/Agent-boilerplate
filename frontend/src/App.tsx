import { Navigate, Route, Routes } from 'react-router-dom'
import Login from './pages/Login'
import Chat from './pages/Chat'
import { useEffect, useState } from 'react'

const SESSION_KEY = 'session_token'

export default function App() {
  const [authed, setAuthed] = useState<boolean>(false)

  useEffect(() => {
    setAuthed(Boolean(sessionStorage.getItem(SESSION_KEY)))
  }, [])

  const handleLogin = () => setAuthed(true)
  const handleLogout = () => {
    const token = sessionStorage.getItem(SESSION_KEY) || ''
    sessionStorage.removeItem(SESSION_KEY)
    setAuthed(false)
    // best effort revoke on backend
    import('./api').then(({ logout }) => logout(token).catch(() => {}))
  }

  // Derive current auth from state OR token presence to avoid timing issues
  const isAuthed = authed || Boolean(sessionStorage.getItem(SESSION_KEY))

  return (
    <Routes>
      <Route path="/login" element={<Login onSuccess={handleLogin} />} />
      <Route path="/chat" element={isAuthed ? <Chat onLogout={handleLogout} /> : <Navigate to="/login" replace />} />
      <Route path="*" element={<Navigate to={isAuthed ? '/chat' : '/login'} replace />} />
    </Routes>
  )
}
