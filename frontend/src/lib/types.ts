// Matches the DocumentResponse schema from FastAPI
export type Document = {
    id: number
    filename: string
    file_path: string
    chunk_count: number
    upload_date: string
}

// A single source chunk returned with every answer
export type SourceChunk = {
    text: string          // The exact text chunk used
    page_number: number   // Page it came from
    document: string      // Document filename
}

// A single chat message (user or assistant)
export type ChatMessage = {
    id: number
    document_id: number
    role: "user" | "assistant"  // Only these two values are valid
    content: string
    created_at: string
}

// What the frontend sends to /chat/
export type ChatRequest = {
    document_id: number
    question: string
}

// What /chat/ sends back
export type ChatResponse = {
    answer: string
    sources: SourceChunk[]  // Array of source chunks for transparency
}

// A chat message as displayed in the UI
// Extends ChatMessage with optional sources
export type UIMessage = {
    role: "user" | "assistant"
    content: string
    sources?: SourceChunk[]
}

// Upload states for the PDF uploader component
export type UploadStatus =
    | "idle"        // Nothing happening
    | "uploading"   // File is being uploaded
    | "success"     // Upload completed
    | "error"       // Something went wrong


// A logged-in user
export type User = {
    id: number
    email: string
    created_at: string
}

// What the frontend sends to /auth/register
export type RegisterRequest = {
    email: string
    password: string
}

// What the frontend sends to /auth/login
export type LoginRequest = {
    email: string
    password: string
}