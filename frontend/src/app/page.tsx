"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { getDocuments, deleteDocument } from "@/lib/api"
import { Document } from "@/lib/types"
import PDFUploader from "@/components/PDFUploader"
import { useAuth } from "@/lib/auth-context"

export default function Home() {
    const router = useRouter()
    const { user, loading: authLoading, logout } = useAuth()
    const [documents, setDocuments] = useState<Document[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string>("")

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

    const handleUploadSuccess = (newDocument: Document) => {
        setDocuments(prev => [newDocument, ...prev])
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
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <p className="text-gray-500">Loading...</p>
            </div>
        )
    }

    return (
        <main className="min-h-screen bg-gray-50">
            {/* Header */}
            <div className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-gray-900">
                        RAG Research Assistant
                    </h1>
                    <p className="text-sm text-gray-500 mt-1">
                        Upload PDFs and chat with them with full source transparency
                    </p>
                </div>

                <div className="flex items-center gap-4">
                    <span className="text-sm text-gray-500">{user.email}</span>
                    <button
                        onClick={logout}
                        className="text-sm text-gray-500 hover:text-gray-800
                                   border border-gray-200 rounded-lg px-3 py-1.5
                                   hover:border-gray-300 transition-colors"
                    >
                        Log out
                    </button>
                </div>
            </div>

            <div className="max-w-4xl mx-auto px-6 py-8">
                {/* Upload Section */}
                <section className="mb-10">
                    <h2 className="text-lg font-semibold text-gray-700 mb-3">
                        Upload a PDF
                    </h2>
                    <PDFUploader onUploadSuccess={handleUploadSuccess} />
                </section>

                {/* Documents Section */}
                <section>
                    <h2 className="text-lg font-semibold text-gray-700 mb-3">
                        Your Documents
                    </h2>

                    {loading && (
                        <p className="text-gray-500 text-center py-8">
                            Loading documents...
                        </p>
                    )}

                    {error && (
                        <p className="text-red-500 text-center py-8">{error}</p>
                    )}

                    {!loading && !error && documents.length === 0 && (
                        <div className="text-center py-12 text-gray-400">
                            <p>No documents yet, upload a PDF to get started!</p>
                        </div>
                    )}

                    <div className="space-y-3">
                        {documents.map(doc => (
                            <div
                                key={doc.id}
                                onClick={() => router.push(`/chat/${doc.id}`)}
                                className="bg-white border border-gray-200 rounded-xl p-4
                                           flex items-center justify-between cursor-pointer
                                           hover:border-blue-400 hover:shadow-sm transition-all"
                            >
                                <div>
                                    <p className="font-medium text-gray-800">
                                        {doc.filename}
                                    </p>
                                    <p className="text-sm text-gray-500">
                                        {doc.chunk_count} chunks •{" "}
                                        {new Date(doc.upload_date).toLocaleDateString()}
                                    </p>
                                </div>

                                <button
                                    onClick={(e) => handleDelete(doc.id, e)}
                                    className="text-gray-400 hover:text-red-500
                                               transition-colors px-3 py-1 rounded
                                               text-sm border border-gray-200
                                               hover:border-red-300"
                                >
                                    Delete
                                </button>
                            </div>
                        ))}
                    </div>
                </section>
            </div>
        </main>
    )
}