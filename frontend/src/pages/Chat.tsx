import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AppBar,
  Avatar,
  Box,
  Button,
  Container,
  IconButton,
  Paper,
  Stack,
  TextField,
  Toolbar,
  Typography
} from '@mui/material'
import LogoutIcon from '@mui/icons-material/Logout'
import SendIcon from '@mui/icons-material/Send'
import SmartToyIcon from '@mui/icons-material/SmartToy'
import PersonIcon from '@mui/icons-material/Person'
import { openLLMStream, runSummarize } from '../api'
import logger from '../lib/logger'

interface ChatProps {
  onLogout: () => void
}

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
}

export default function Chat({ onLogout }: ChatProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [streaming, setStreaming] = useState(false)
  const streamCloseRef = useRef<null | (() => void)>(null)
  // Typewriter effect buffers
  const bufferRef = useRef<string>('')
  const typerRef = useRef<number | null>(null)
  const listRef = useRef<HTMLDivElement | null>(null)

  // Cleanup on unmount: stop any active stream and clear typer interval
  useEffect(() => {
    return () => {
      try {
        streamCloseRef.current?.()
        streamCloseRef.current = null
      } catch {}
      if (typerRef.current != null) {
        window.clearInterval(typerRef.current)
        typerRef.current = null
      }
      logger.info('chat unmount cleanup', {})
    }
  }, [])

  useEffect(() => {
    // greet once
    setMessages([
      { id: crypto.randomUUID(), role: 'assistant', content: 'Hi! I am your AI assistant. Ask me to summarize something to start.' }
    ])
  }, [])

  useEffect(() => {
    // auto-scroll to bottom when messages change
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const canSend = useMemo(() => input.trim().length > 0 && !sending, [input, sending])

  const handleSend = async () => {
    if (!canSend) return
    const userText = input.trim()
    setInput('')
    const userMsg: Message = { id: crypto.randomUUID(), role: 'user', content: userText }
    setMessages((prev) => [...prev, userMsg])
    setSending(true)
    try {
      const output = await runSummarize(userText)
      const botMsg: Message = { id: crypto.randomUUID(), role: 'assistant', content: output || '(no response)' }
      setMessages((prev) => [...prev, botMsg])
    } catch (err: any) {
      const botMsg: Message = { id: crypto.randomUUID(), role: 'assistant', content: 'Sorry, something went wrong.' }
      setMessages((prev) => [...prev, botMsg])
    } finally {
      setSending(false)
    }
  }

  const handleStartStream = () => {
    if (streaming) return
    const userText = input.trim()
    if (!userText) return
    setStreaming(true)
    setInput('')
    // Start a new assistant message we will type into
    const id = crypto.randomUUID()
    setMessages((prev) => [...prev, { id, role: 'assistant', content: '' }])

    // Typewriter flusher: gradually move chars from bufferRef into the message
    const startTyper = () => {
      if (typerRef.current != null) return
      typerRef.current = window.setInterval(() => {
        if (!bufferRef.current.length) return
        const nextChar = bufferRef.current.slice(0, 1)
        bufferRef.current = bufferRef.current.slice(1)
        setMessages((prev) => prev.map((m) => (m.id === id ? { ...m, content: (m.content || '') + nextChar } : m)))
      }, 15) // 15ms per char for smooth effect
    }

    // Start LLM SSE using the current input
    streamCloseRef.current = openLLMStream(userText, (chunk) => {
      // Accumulate into buffer and ensure typer is running
      bufferRef.current += chunk
      startTyper()
    })
  }

  const handleStopStream = () => {
    streamCloseRef.current?.()
    streamCloseRef.current = null
    setStreaming(false)
    if (typerRef.current != null) {
      window.clearInterval(typerRef.current)
      typerRef.current = null
    }
  }
  

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <Box sx={{ minHeight: '100dvh', bgcolor: 'background.default', display: 'flex', flexDirection: 'column' }}>
      <AppBar position="sticky" color="default" elevation={0} sx={{ borderBottom: '1px solid', borderColor: 'divider' }}>
        <Toolbar>
          <SmartToyIcon color="primary" sx={{ mr: 1 }} />
          <Typography variant="h6" sx={{ flexGrow: 1 }}>
            AI Chatbot
          </Typography>
          <Button startIcon={<LogoutIcon />} color="inherit" onClick={onLogout}>
            Logout
          </Button>
        </Toolbar>
      </AppBar>

      <Container maxWidth="md" sx={{ flex: 1, display: 'flex', flexDirection: 'column', py: 2 }}>
        <Paper ref={listRef} sx={{ flex: 1, overflowY: 'auto', p: 2, borderRadius: 3 }}>
          <Stack spacing={1.5}>
            {messages.map((m) => (
              <MessageBubble key={m.id} role={m.role} content={m.content} />
            ))}
          </Stack>
        </Paper>

        <Stack direction="row" spacing={1.5} sx={{ mt: 2, alignItems: 'center' }}>
          <TextField
            fullWidth
            placeholder="Type your message..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
          />
          <Button
            variant="contained"
            endIcon={<SendIcon />}
            onClick={handleSend}
            disabled={!canSend}
          >
            Send
          </Button>
          {!streaming ? (
            <Button variant="outlined" onClick={handleStartStream}>Start Stream</Button>
          ) : (
            <Button color="error" variant="outlined" onClick={handleStopStream}>Stop Stream</Button>
          )}
        </Stack>
      </Container>
    </Box>
  )
}

function MessageBubble({ role, content }: { role: 'user' | 'assistant'; content: string }) {
  const isUser = role === 'user'
  return (
    <Stack direction="row" spacing={1.5} justifyContent={isUser ? 'flex-end' : 'flex-start'}>
      {!isUser && (
        <Avatar sx={{ bgcolor: 'primary.main', width: 32, height: 32 }}>
          <SmartToyIcon fontSize="small" />
        </Avatar>
      )}
      <Box
        sx={{
          px: 1.5,
          py: 1,
          borderRadius: 2,
          bgcolor: isUser ? 'primary.main' : 'background.paper',
          color: isUser ? 'primary.contrastText' : 'text.primary',
          maxWidth: '75%'
        }}
      >
        <Typography variant="body2" whiteSpace="pre-wrap">
          {content}
        </Typography>
      </Box>
      {isUser && (
        <Avatar sx={{ bgcolor: 'grey.300', color: 'text.primary', width: 32, height: 32 }}>
          <PersonIcon fontSize="small" />
        </Avatar>
      )}
    </Stack>
  )
}