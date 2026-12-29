"use client"

import { useState, useEffect, useRef } from "react"
import { useParams, useRouter } from "next/navigation"
import { getDocument, sendMessage } from "@/lib/api"
import { Document, UIMessage } from "@/lib/types"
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

    useEffect(() => {
        if (!authLoading && !user) {
            router.push("/login")
        }
    }, [authLoading, user, router])

    useEffect(() => {
        if (user) {
            fetchDocument()
        }
    }, [documentId, user])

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

        setMessages(prev => [...prev, { role: "user", content: question }])

        try {
            setLoading(true)
            const response = await sendMessage({ document_id: documentId, question })
            setMessages(prev => [...prev, {
                role: "assistant",
                content: response.answer,
                sources: response.sources
            }])
        } catch (err) {
            const errorMessage =
                err instanceof Error
                    ? err.message
                    : "The request failed. Please try again."

            setMessages(prev => [...prev, {
                role: "assistant",
                content: errorMessage
            }])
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
            <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: '#faf7f2' }}>
                <p style={{ color: '#8a7060' }}>Loading...</p>
            </div>
        )
    }

    if (pageLoading) {
        return (
            <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: '#faf7f2' }}>
                <p style={{ color: '#8a7060' }}>Loading document...</p>
            </div>
        )
    }

    if (error) {
        return (
            <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: '#faf7f2' }}>
                <p style={{ color: '#c2511a' }}>{error}</p>
            </div>
        )
    }

    return (
        <div className="h-screen flex flex-col" style={{ backgroundColor: '#faf7f2' }}>
            {/* Header */}
            <header
                className="shrink-0 flex items-center gap-4 px-6 py-3.5 z-10"
                style={{ backgroundColor: '#fff', borderBottom: '1px solid #e0cdb8', boxShadow: '0 1px 4px #00000008' }}
            >
                <button
                    onClick={() => router.push("/")}
                    className="flex items-center gap-1.5 text-sm font-medium transition-colors rounded-lg px-2 py-1 -ml-2"
                    style={{ color: '#8a7060' }}
                    onMouseEnter={e => ((e.currentTarget as HTMLElement).style.color = '#c2511a')}
                    onMouseLeave={e => ((e.currentTarget as HTMLElement).style.color = '#8a7060')}
                >
                    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                        <path d="M10 12L6 8l4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                    Back
                </button>

                <div className="h-5 w-px" style={{ backgroundColor: '#e0cdb8' }} />

                <div className="flex items-center gap-2 min-w-0">
                    <div
                        className="w-7 h-7 rounded-lg flex items-center justify-center shrink-0"
                        style={{ backgroundColor: '#fef3e8' }}
                    >
                        <svg width="15" height="15" viewBox="0 0 20 20" fill="none">
                            <path d="M4 3h8l4 4v10H4V3z" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                            <path d="M12 3v4h4" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                        </svg>
                    </div>
                    <div className="min-w-0">
                        <span className="text-sm font-semibold truncate block" style={{ color: '#1e1008' }}>
                            {document?.filename}
                        </span>
                    </div>
                </div>

                <div className="ml-auto">
                    <div
                        className="flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full"
                        style={{ backgroundColor: '#fef3e8', color: '#c2511a' }}
                    >
                        {document?.chunk_count} chunks
                    </div>
                </div>
            </header>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-4 sm:px-8 py-6 flex flex-col gap-6">
                <div className="max-w-2xl mx-auto w-full flex flex-col gap-6">
                    {messages.length === 0 && (
                        <div className="text-center mt-20">
                            <p className="text-lg font-medium mb-1" style={{ color: '#1e1008', fontFamily: 'DM Serif Display, serif' }}>
                                Ask anything about this document
                            </p>
                            <p className="text-sm" style={{ color: '#8a7060' }}>
                                Every answer will show the exact source it came from
                            </p>
                        </div>
                    )}

                    {messages.map((msg, i) => (
                        <div key={i}>
                            {msg.role === "user" ? (
                                <div className="flex justify-end">
                                    <div className="flex flex-col items-end gap-1 max-w-[80%]">
                                        <span className="text-xs font-medium" style={{ color: '#8a7060' }}>You</span>
                                        <div
                                            className="px-4 py-3 rounded-2xl rounded-tr-sm text-sm leading-relaxed"
                                            style={{ backgroundColor: '#c2511a', color: '#fff' }}
                                        >
                                            {msg.content}
                                        </div>
                                    </div>
                                </div>
                            ) : (
                                <div className="flex flex-col gap-3">
                                    <span className="text-xs font-medium" style={{ color: '#8a7060' }}>Assistant</span>
                                    <div
                                        className="px-4 py-3 rounded-2xl rounded-tl-sm text-sm leading-relaxed inline-block"
                                        style={{ backgroundColor: '#fff', border: '1px solid #e0cdb8', color: '#1e1008' }}
                                    >
                                        {msg.content}
                                    </div>

                                    {msg.sources && msg.sources.length > 0 && (
                                        <div className="flex flex-col gap-2">
                                            <p className="text-xs font-semibold tracking-wide uppercase" style={{ color: '#8a7060' }}>
                                                Sources used
                                            </p>
                                            {msg.sources.slice(0, 1).map((src, idx) => (
                                                <div
                                                    key={idx}
                                                    className="rounded-xl overflow-hidden text-xs"
                                                    style={{ border: '1px solid #e0cdb8', backgroundColor: '#fff' }}
                                                >
                                                    <div
                                                        className="flex items-center justify-between px-4 py-2.5"
                                                        style={{ backgroundColor: '#fef3e8', borderBottom: '1px solid #e0cdb8' }}
                                                    >
                                                        <span className="font-semibold" style={{ color: '#c2511a' }}>
                                                            Source {idx + 1}
                                                        </span>
                                                        <span style={{ color: '#8a7060' }}>
                                                            Page {src.page_number} · {src.document}
                                                        </span>
                                                    </div>
                                                    <p
                                                        className="px-4 py-3 leading-relaxed line-clamp-4"
                                                        style={{ color: '#5c3d20' }}
                                                    >
                                                        {src.text}
                                                    </p>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    ))}

                    {loading && (
                        <div className="flex flex-col gap-3">
                            <span className="text-xs font-medium" style={{ color: '#8a7060' }}>Assistant</span>
                            <div
                                className="px-4 py-3 rounded-2xl rounded-tl-sm text-sm inline-block w-fit"
                                style={{ backgroundColor: '#fff', border: '1px solid #e0cdb8', color: '#8a7060' }}
                            >
                                Searching the document and preparing an answer...
                            </div>
                        </div>
                    )}

                    <div ref={messagesEndRef} />
                </div>
            </div>

            {/* Input */}
            <div className="shrink-0 px-4 sm:px-8 py-4" style={{ backgroundColor: '#fff', borderTop: '1px solid #e0cdb8' }}>
                <div className="max-w-2xl mx-auto">
                    <div
                        className="flex items-end gap-3 rounded-2xl px-4 py-3 transition-all"
                        style={{ border: '1.5px solid #e0cdb8', backgroundColor: '#faf7f2' }}
                        onFocusCapture={e => (e.currentTarget.style.borderColor = '#c2511a')}
                        onBlurCapture={e => (e.currentTarget.style.borderColor = '#e0cdb8')}
                    >
                        <textarea
                            value={input}
                            onChange={e => setInput(e.target.value)}
                            onKeyDown={handleKeyDown}
                            rows={1}
                            placeholder="Ask anything about your document…"
                            className="flex-1 resize-none text-sm leading-relaxed bg-transparent outline-none"
                            style={{ color: '#1e1008', maxHeight: 140, overflowY: 'auto' }}
                        />
                        <button
                            onClick={handleSend}
                            disabled={!input.trim() || loading}
                            className="shrink-0 w-9 h-9 rounded-xl flex items-center justify-center transition-all"
                            style={{ backgroundColor: input.trim() && !loading ? '#c2511a' : '#e0cdb8', color: '#fff' }}
                        >
                            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                                <path d="M2 8h12M8 2l6 6-6 6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                            </svg>
                        </button>
                    </div>
                    <p className="text-center text-xs mt-2" style={{ color: '#b09878' }}>
                        Press Enter to send · Shift+Enter for new line
                    </p>
                </div>
            </div>
        </div>
    )
}