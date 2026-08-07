import { Document, ChatRequest, ChatResponse, ChatMessage, User, LoginRequest, RegisterRequest } from "./types"

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

/**
 * Small wrapper so every request automatically:
 * - sends the httpOnly auth cookie (credentials: "include")
 * - throws a clear error if the response isn't ok
 * Use this instead of raw fetch() for anything hitting the backend.
 */
async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        credentials: "include",   // ← attaches the httpOnly cookie to every request
        headers: {
            ...(options.body && !(options.body instanceof FormData)
                ? { "Content-Type": "application/json" }
                : {}),
            ...options.headers,
        },
    })

    return response
}

// ----------------------------
// Auth
// ----------------------------

/**
 * Registers a new account. Does NOT log the user in — call login()
 * separately afterward (or right after, from the register page).
 */
export async function register(data: RegisterRequest): Promise<User> {
    const response = await apiFetch("/auth/register", {
        method: "POST",
        body: JSON.stringify(data),
    })

    if (!response.ok) {
        const error = await response.json()
        const message = Array.isArray(error.detail)
            ? error.detail.map((e: { msg: string }) => e.msg).join(", ")
            : error.detail || "Registration failed"
        throw new Error(message)
    }

    return response.json()
}

/**
 * Logs in. On success, the backend sets an httpOnly cookie on the
 * response.
 */
export async function login(data: LoginRequest): Promise<User> {
    const response = await apiFetch("/auth/login", {
        method: "POST",
        body: JSON.stringify(data),
    })

    if (!response.ok) {
        const error = await response.json()
        const message = Array.isArray(error.detail)
            ? error.detail.map((e: { msg: string }) => e.msg).join(", ")
            : error.detail || "Login failed"
        throw new Error(message)
    }

    return response.json()
}

/**
 * Logs out by asking the backend to clear the auth cookie.
 */
export async function logout(): Promise<void> {
    const response = await apiFetch("/auth/logout", {
        method: "POST",
    })

    if (!response.ok) {
        throw new Error("Logout failed")
    }
}

/**
 * Returns the currently logged-in user, or null if not authenticated.
 */
export async function getCurrentUser(): Promise<User | null> {
    const response = await apiFetch("/auth/me")

    if (!response.ok) {
        return null
    }

    return response.json()
}

// ----------------------------
// Documents
// ----------------------------

export async function getDocuments(): Promise<Document[]> {
    const response = await apiFetch("/documents/")

    if (!response.ok) {
        throw new Error("Failed to fetch documents")
    }

    return response.json()
}

export async function getDocument(id: number): Promise<{
    document: Document
    messages: ChatMessage[]
}> {
    const response = await apiFetch(`/documents/${id}`)

    if (!response.ok) {
        throw new Error("Failed to fetch document")
    }

    return response.json()
}

export async function uploadPDF(file: File): Promise<Document> {
    const formData = new FormData()
    formData.append("file", file)

    const response = await apiFetch("/upload/", {
        method: "POST",
        body: formData,
    })

    if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || "Failed to upload PDF")
    }

    return response.json()
}

export async function deleteDocument(id: number): Promise<void> {
    const response = await apiFetch(`/documents/${id}`, {
        method: "DELETE",
    })

    if (!response.ok) {
        throw new Error("Failed to delete document")
    }
}

// ----------------------------
// Chat
// ----------------------------

export async function sendMessage(request: ChatRequest): Promise<ChatResponse> {
    const response = await apiFetch("/chat/", {
        method: "POST",
        body: JSON.stringify(request),
    })

    if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || "Failed to send message")
    }

    return response.json()
}