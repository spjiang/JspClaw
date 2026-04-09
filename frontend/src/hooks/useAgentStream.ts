import { useState, useCallback } from 'react'

interface UseAgentStreamOptions {
  sessionId: string
}

interface UseAgentStreamReturn {
  messages: string[]
  isLoading: boolean
  sendMessage: (content: string) => Promise<void>
}

export function useAgentStream({ sessionId }: UseAgentStreamOptions): UseAgentStreamReturn {
  const [messages, setMessages] = useState<string[]>([])
  const [isLoading, setIsLoading] = useState(false)

  const sendMessage = useCallback(
    async (content: string) => {
      setIsLoading(true)
      try {
        const res = await fetch(`/api/chat/${sessionId}/stream`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: content }),
        })
        const reader = res.body?.getReader()
        if (!reader) return
        const decoder = new TextDecoder()
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          setMessages((prev) => [...prev, decoder.decode(value)])
        }
      } finally {
        setIsLoading(false)
      }
    },
    [sessionId],
  )

  return { messages, isLoading, sendMessage }
}
