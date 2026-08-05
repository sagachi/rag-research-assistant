"use client"

import { useState, useEffect, useRef } from "react"
import { useRouter } from "next/navigation"
import { getDocuments, deleteDocument, uploadPDF } from "@/lib/api"
import { Document, UploadStatus } from "@/lib/types"
import { useAuth } from "@/lib/auth-context"

export default function Home() {
    const router = useRouter()
    const { user, loading: authLoading, logout } = useAuth()
    const [documents, setDocuments] = useState<Document[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string>("")
    const [dragging, setDragging] = useState(false)
    const [uploadStatus, setUploadStatus] = useState<UploadStatus>("idle")
    const [uploadError, setUploadError] = useState("")
    const fileRef = useRef<HTMLInputElement>(null)

    useEffect(() => {
        if (!authLoading && !user) {
            router.push("/login")
        }
    }, [authLoading, user, router])

    useEffect(() => {
        if (user) {
            fetchDocuments()
        }
    }, [user])

    const fetchDocuments = async () => {
        try {
            setLoading(true)
            const docs = await getDocuments()
            setDocuments(docs)
        } catch (err) {
            setError("Failed to load documents")
        } finally {
            setLoading(false)
        }
    }

    const handleFile = async (file: File) => {
        if (!file.name.endsWith(".pdf")) {
            setUploadStatus("error")
            setUploadError("Only PDF files are allowed")
            return
        }
        if (file.size > 10 * 1024 * 1024) {
            setUploadStatus("error")
            setUploadError("File size must be under 10MB")
            return
        }

        try {
            setUploadStatus("uploading")
            setUploadError("")
            const document = await uploadPDF(file)
            setDocuments(prev => [document, ...prev])
            setUploadStatus("success")
            setTimeout(() => setUploadStatus("idle"), 2000)
        } catch (err) {
            setUploadStatus("error")
            setUploadError(err instanceof Error ? err.message : "Upload failed")
        }
    }

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault()
        setDragging(false)
        const file = e.dataTransfer.files?.[0]
        if (file) handleFile(file)
    }

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (file) handleFile(file)
    }

    const handleDelete = async (id: number, e: React.MouseEvent) => {
        e.stopPropagation()
        if (!confirm("Are you sure you want to delete this document?")) return

        try {
            await deleteDocument(id)
            setDocuments(prev => prev.filter(doc => doc.id !== id))
        } catch (err) {
            alert("Failed to delete document")
        }
    }

    if (authLoading || !user) {
        return (
            <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: '#faf7f2' }}>
                <p style={{ color: '#8a7060' }}>Loading...</p>
            </div>
        )
    }

    const initials = user.email.split('@')[0].slice(0, 2).toUpperCase()

    return (
        <div className="min-h-screen flex flex-col" style={{ backgroundColor: '#faf7f2' }}>
            {/* Header */}
            <header
                className="sticky top-0 z-20 flex items-center justify-between px-8 py-4"
                style={{
                    backgroundColor: '#fff',
                    borderBottom: '1px solid #e0cdb8',
                    boxShadow: '0 1px 4px #00000008',
                }}
            >
                <div className="flex items-center gap-3">
                    <div
                        className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
                        style={{ backgroundColor: '#c2511a' }}
                    >
                        <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
                            <path d="M4 3h8l4 4v10H4V3z" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round"/>
                            <path d="M12 3v4h4" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round"/>
                            <path d="M7 10h6M7 13h4" stroke="#fff" strokeWidth="1.5" strokeLinecap="round"/>
                        </svg>
                    </div>
                    <div>
                        <h1
                            className="leading-none"
                            style={{ fontFamily: 'DM Serif Display, serif', fontSize: 17, color: '#1e1008' }}
                        >
                            RAG Research Assistant
                        </h1>
                        <p className="text-xs mt-0.5 hidden sm:block" style={{ color: '#c2511a' }}>
                            Upload PDFs and chat with full source transparency
                        </p>
                    </div>
                </div>

                <div className="flex items-center gap-4">
                    <div className="hidden sm:flex items-center gap-2">
                        <div
                            className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold"
                            style={{ backgroundColor: '#fef3e8', color: '#c2511a' }}
                        >
                            {initials}
                        </div>
                        <span className="text-sm" style={{ color: '#5c3d20' }}>{user.email}</span>
                    </div>
                    <button
                        onClick={logout}
                        className="text-sm px-4 py-1.5 rounded-lg font-medium transition-all"
                        style={{ border: '1px solid #e0cdb8', color: '#5c3d20', backgroundColor: 'transparent' }}
                        onMouseEnter={e => {
                            const el = e.target as HTMLElement
                            el.style.backgroundColor = '#fef3e8'
                            el.style.borderColor = '#c2511a'
                        }}
                        onMouseLeave={e => {
                            const el = e.target as HTMLElement
                            el.style.backgroundColor = 'transparent'
                            el.style.borderColor = '#e0cdb8'
                        }}
                    >
                        Log out
                    </button>
                </div>
            </header>

            {/* Content */}
            <main className="flex-1 max-w-3xl w-full mx-auto px-6 py-10">
                {/* Upload section */}
                <section className="mb-10">
                    <div className="flex items-center gap-2 mb-4">
                        <span className="text-xs font-semibold tracking-widest uppercase" style={{ color: '#c2511a' }}>
                            Upload
                        </span>
                        <div className="flex-1 h-px" style={{ backgroundColor: '#e0cdb8' }} />
                    </div>
                    <h2 className="mb-4" style={{ fontFamily: 'DM Serif Display, serif', fontSize: 22, color: '#1e1008' }}>
                        Upload a PDF
                    </h2>

                    <div
                        onClick={() => fileRef.current?.click()}
                        onDragOver={e => { e.preventDefault(); setDragging(true) }}
                        onDragLeave={() => setDragging(false)}
                        onDrop={handleDrop}
                        className="relative rounded-2xl p-10 flex flex-col items-center justify-center gap-3 cursor-pointer transition-all"
                        style={{
                            border: `2px dashed ${dragging ? '#c2511a' : uploadStatus === 'error' ? '#c2511a' : '#d4a870'}`,
                            backgroundColor: dragging ? '#fef3e8' : '#fff',
                        }}
                    >
                        <div
                            className="w-14 h-14 rounded-2xl flex items-center justify-center mb-1"
                            style={{ backgroundColor: '#fef3e8' }}
                        >
                            <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
                                <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8L14 2z" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                                <path d="M14 2v6h6" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                                <path d="M12 12v6M9 15l3-3 3 3" stroke="#c2511a" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                            </svg>
                        </div>
                        <p className="font-semibold text-sm" style={{ color: '#1e1008' }}>
                            {uploadStatus === "idle" && "Drop your PDF here"}
                            {uploadStatus === "uploading" && "Uploading and processing..."}
                            {uploadStatus === "success" && "Upload successful!"}
                            {uploadStatus === "error" && "Upload failed"}
                        </p>
                        <p className="text-xs" style={{ color: '#8a7060' }}>
                            {uploadStatus === "idle" && "or click to browse — PDF only, max 10MB"}
                            {uploadStatus === "uploading" && "Extracting text and generating embeddings..."}
                            {uploadStatus === "success" && "Your document is ready to chat with"}
                            {uploadStatus === "error" && uploadError}
                        </p>
                        <input
                            ref={fileRef}
                            type="file"
                            accept=".pdf"
                            className="hidden"
                            onChange={handleInputChange}
                        />
                    </div>
                </section>

                {/* Documents section */}
                <section>
                    <div className="flex items-center gap-2 mb-4">
                        <span className="text-xs font-semibold tracking-widest uppercase" style={{ color: '#c2511a' }}>
                            Library
                        </span>
                        <div className="flex-1 h-px" style={{ backgroundColor: '#e0cdb8' }} />
                        {documents.length > 0 && (
                            <span
                                className="text-xs px-2 py-0.5 rounded-full font-medium"
                                style={{ backgroundColor: '#fef3e8', color: '#c2511a' }}
                            >
                                {documents.length}
                            </span>
                        )}
                    </div>
                    <h2 className="mb-4" style={{ fontFamily: 'DM Serif Display, serif', fontSize: 22, color: '#1e1008' }}>
                        Your Documents
                    </h2>

                    {loading && (
                        <p className="text-center py-8 text-sm" style={{ color: '#8a7060' }}>Loading documents...</p>
                    )}

                    {error && (
                        <p className="text-center py-8 text-sm" style={{ color: '#c2511a' }}>{error}</p>
                    )}

                    {!loading && !error && documents.length === 0 && (
                        <div className="text-center py-16 rounded-2xl" style={{ backgroundColor: '#fff', border: '1px solid #e0cdb8' }}>
                            <div
                                className="w-12 h-12 rounded-full flex items-center justify-center mx-auto mb-3"
                                style={{ backgroundColor: '#f5ede0' }}
                            >
                                <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                                    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8L14 2z" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                                    <path d="M14 2v6h6" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                                </svg>
                            </div>
                            <p className="text-sm font-medium" style={{ color: '#5c3d20' }}>No documents yet</p>
                            <p className="text-xs mt-1" style={{ color: '#8a7060' }}>Upload a PDF to get started!</p>
                        </div>
                    )}

                    {!loading && !error && documents.length > 0 && (
                        <div className="flex flex-col gap-3">
                            {documents.map(doc => (
                                <div
                                    key={doc.id}
                                    onClick={() => router.push(`/chat/${doc.id}`)}
                                    className="flex items-center gap-4 px-5 py-4 rounded-2xl transition-all cursor-pointer"
                                    style={{ backgroundColor: '#fff', border: '1px solid #e0cdb8' }}
                                    onMouseEnter={e => ((e.currentTarget as HTMLElement).style.borderColor = '#c2511a44')}
                                    onMouseLeave={e => ((e.currentTarget as HTMLElement).style.borderColor = '#e0cdb8')}
                                >
                                    <div
                                        className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                                        style={{ backgroundColor: '#fef3e8' }}
                                    >
                                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                                            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8L14 2z" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                                            <path d="M14 2v6h6" stroke="#c2511a" strokeWidth="1.5" strokeLinejoin="round"/>
                                        </svg>
                                    </div>

                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-semibold truncate" style={{ color: '#1e1008' }}>
                                            {doc.filename}
                                        </p>
                                        <p className="text-xs mt-0.5" style={{ color: '#8a7060' }}>
                                            {doc.chunk_count} chunks · {new Date(doc.upload_date).toLocaleDateString()}
                                        </p>
                                    </div>

                                    <button
                                        onClick={(e) => handleDelete(doc.id, e)}
                                        className="shrink-0 text-xs font-medium px-3 py-2 rounded-lg transition-all"
                                        style={{ color: '#8a7060', border: '1px solid #e0cdb8', backgroundColor: 'transparent' }}
                                        onMouseEnter={e => {
                                            const el = e.target as HTMLElement
                                            el.style.color = '#c2511a'
                                            el.style.borderColor = '#c2511a'
                                        }}
                                        onMouseLeave={e => {
                                            const el = e.target as HTMLElement
                                            el.style.color = '#8a7060'
                                            el.style.borderColor = '#e0cdb8'
                                        }}
                                    >
                                        Delete
                                    </button>

                                    <button
                                        onClick={() => router.push(`/chat/${doc.id}`)}
                                        className="shrink-0 text-xs font-semibold px-4 py-2 rounded-lg transition-all"
                                        style={{ backgroundColor: '#c2511a', color: '#fff' }}
                                        onMouseEnter={e => ((e.target as HTMLElement).style.backgroundColor = '#a84216')}
                                        onMouseLeave={e => ((e.target as HTMLElement).style.backgroundColor = '#c2511a')}
                                    >
                                        Chat →
                                    </button>
                                </div>
                            ))}
                        </div>
                    )}
                </section>
            </main>
        </div>
    )
}