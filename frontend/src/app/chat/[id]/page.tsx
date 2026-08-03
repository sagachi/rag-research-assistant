"use client"

import { useState, useEffect, useRef } from "react"
import { useParams, useRouter } from "next/navigation"
import { getDocument, sendMessage } from "@/lib/api"
import { Document, UIMessage } from "@/lib/types"
import MessageBubble from "@/components/MessageBubble"
import { useAuth } from "@/lib/auth-context"

export default function ChatPage() {
    const params = useParams()
    const router = useRouter()
    const documentId = Number(params.id)
    const { user, loading: authLoading } = useAuth()

    const [document, setDocument] = useState<Document | null>(null)
    const [messages, setMessages] = useState<UIMessage[]>([])
    const [input, setInput] = useState("")
    const [loading, setLoading] = useState(false)
    const [pageLoading, setPageLoading] = useState(true)
    const [error, setError] = useState("")
    const messagesEndRef = useRef<HTMLDivElement>(null)

    // Redirect to /login once we know for sure there's no logged-in user
    useEffect(() => {
        if (!authLoading && !user) {
            router.push("/login")
        }
    }, [authLoading, user, router])

    // Load document and chat history once we know who's logged in
    useEffect(() => {
        if (user) {
            fetchDocument()
        }
    }, [documentId, user])

    // Auto scroll to bottom when new messages arrive
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
    }, [messages])

    const fetchDocument = async () => {
        try {
            setPageLoading(true)
            const data = await getDocument(documentId)
            setDocument(data.document)

            const uiMessages: UIMessage[] = data.messages.map(m => ({
                role: m.role as "user" | "assistant",
                content: m.content
            }))
            setMessages(uiMessages)

        } catch (err) {
            setError("Failed to load document")
        } finally {
            setPageLoading(false)
        }
    }

    const handleSend = async () => {
        if (!input.trim() || loading) return

        const question = input.trim()
        setInput("")

        const userMessage: UIMessage = {
            role: "user",
            content: question
        }
        setMessages(prev => [...prev, userMessage])

        try {
            setLoading(true)

            const response = await sendMessage({
                document_id: documentId,
                question
            })

            const assistantMessage: UIMessage = {
                role: "assistant",
                content: response.answer,
                sources: response.sources
            }
            setMessages(prev => [...prev, assistantMessage])

        } catch (err) {
            const errorMessage: UIMessage = {
                role: "assistant",
                content: "Sorry, something went wrong. Please try again."
            }
            setMessages(prev => [...prev, errorMessage])
        } finally {
            setLoading(false)
        }
    }

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault()
            handleSend()
        }
    }

    if (authLoading || !user) {
        return (
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <p className="text-gray-500">Loading...</p>
            </div>
        )
    }

    if (pageLoading) {
        return (
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <p className="text-gray-500">Loading document...</p>
            </div>
        )
    }

    if (error) {
        return (
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <p className="text-red-500">{error}</p>
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-gray-50 flex flex-col">
            {/* Header */}
            <div className="bg-white border-b border-gray-200 px-6 py-4 flex items-center gap-4">
                <button
                    onClick={() => router.push("/")}
                    className="text-gray-500 hover:text-gray-800 text-sm transition-colors"
                >
                    Back
                </button>
                <div>
                    <h1 className="font-semibold text-gray-900">
                        {document?.filename}
                    </h1>
                    <p className="text-xs text-gray-500">
                        {document?.chunk_count} chunks indexed
                    </p>
                </div>
            </div>

            {/* Messages area */}
            <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6 max-w-3xl w-full mx-auto">
                {messages.length === 0 && (
                    <div className="text-center text-gray-400 mt-20">
                        <p className="text-lg font-medium text-gray-600 mb-1">
                            Ask anything about this document
                        </p>
                        <p className="text-sm">
                            Every answer will show the exact source it came from
                        </p>
                    </div>
                )}

                {messages.map((message, i) => (
                    <MessageBubble key={i} message={message} />
                ))}

                {loading && (
                    <div className="flex items-start gap-2">
                        <div className="bg-white border border-gray-200 rounded-2xl rounded-tl-none px-4 py-3 text-sm text-gray-400">
                            Thinking...
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {/* Input area */}
            <div className="bg-white border-t border-gray-200 px-6 py-4">
                <div className="max-w-3xl mx-auto flex gap-3">
                    <textarea
                        value={input}
                        onChange={e => setInput(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder="Ask a question about this document..."
                        rows={1}
                        className="flex-1 border border-gray-300 rounded-xl px-4 py-3
                                   text-sm resize-none focus:outline-none focus:border-blue-400
                                   transition-colors"
                    />
                    <button
                        onClick={handleSend}
                        disabled={!input.trim() || loading}
                        className="bg-blue-600 text-white px-5 py-3 rounded-xl text-sm
                                   font-medium hover:bg-blue-700 transition-colors
                                   disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        Send
                    </button>
                </div>
                <p className="text-xs text-gray-400 text-center mt-2">
                    Press Enter to send • Shift+Enter for new line
                </p>
            </div>
        </div>
    )
}