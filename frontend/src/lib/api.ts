import { Document, ChatRequest, ChatResponse, ChatMessage } from "./types"

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

/**
 * Fetches all uploaded documents from the backend.
 * Used on the landing page to show the document library.
 */
export async function getDocuments(): Promise<Document[]> {
    const response = await fetch(`${API_BASE_URL}/documents/`)

    if (!response.ok) {
        throw new Error("Failed to fetch documents")
    }

    return response.json()
}

/**
 * Fetches a single document and its chat history.
 * Used on the chat page when a user clicks into a document.
 */
export async function getDocument(id: number): Promise<{
    document: Document
    messages: ChatMessage[]
}> {
    const response = await fetch(`${API_BASE_URL}/documents/${id}`)

    if (!response.ok) {
        throw new Error("Failed to fetch document")
    }

    return response.json()
}

/**
 * Uploads a PDF file to the backend.
 * Returns the created document with its ID.
 */
export async function uploadPDF(file: File): Promise<Document> {
    const formData = new FormData()
    formData.append("file", file)

    const response = await fetch(`${API_BASE_URL}/upload/`, {
        method: "POST",
        body: formData
    })

    if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || "Failed to upload PDF")
    }

    return response.json()
}

/**
 * Deletes a document and all its associated data
 * (S3 file, PostgreSQL record, Chroma vectors).
 */
export async function deleteDocument(id: number): Promise<void> {
    const response = await fetch(`${API_BASE_URL}/documents/${id}`, {
        method: "DELETE"
    })

    if (!response.ok) {
        throw new Error("Failed to delete document")
    }
}

/**
 * Sends a question to the backend and gets back
 * an answer with source chunks.
 */
export async function sendMessage(request: ChatRequest): Promise<ChatResponse> {
    const response = await fetch(`${API_BASE_URL}/chat/`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(request)
    })

    if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || "Failed to send message")
    }

    return response.json()
}