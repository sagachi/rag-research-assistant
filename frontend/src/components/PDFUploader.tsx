"use client"

import { useState, useRef } from "react"
import { uploadPDF } from "@/lib/api"
import { Document, UploadStatus } from "@/lib/types"

type Props = {
    onUploadSuccess: (document: Document) => void
}

export default function PDFUploader({ onUploadSuccess }: Props) {
    const [status, setStatus] = useState<UploadStatus>("idle")
    const [errorMessage, setErrorMessage] = useState<string>("")
    const [isDragging, setIsDragging] = useState(false)
    const fileInputRef = useRef<HTMLInputElement>(null)

    const handleFile = async (file: File) => {
        if (!file.name.endsWith(".pdf")) {
            setStatus("error")
            setErrorMessage("Only PDF files are allowed")
            return
        }

        if (file.size > 10 * 1024 * 1024) {
            setStatus("error")
            setErrorMessage("File size must be under 10MB")
            return
        }

        try {
            setStatus("uploading")
            setErrorMessage("")

            const document = await uploadPDF(file)

            setStatus("success")
            onUploadSuccess(document)

            setTimeout(() => setStatus("idle"), 2000)

        } catch (error) {
            setStatus("error")
            setErrorMessage(
                error instanceof Error ? error.message : "Upload failed"
            )
        }
    }

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (file) handleFile(file)
    }

    const handleDragOver = (e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(true)
    }

    const handleDragLeave = () => {
        setIsDragging(false)
    }

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(false)
        const file = e.dataTransfer.files?.[0]
        if (file) handleFile(file)
    }

    return (
        <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`
                border-2 border-dashed rounded-xl p-10 text-center cursor-pointer
                transition-all duration-200
                ${isDragging
                    ? "border-blue-500 bg-blue-50"
                    : "border-gray-300 hover:border-blue-400 hover:bg-gray-50"
                }
                ${status === "error" ? "border-red-400 bg-red-50" : ""}
                ${status === "success" ? "border-green-400 bg-green-50" : ""}
            `}
        >
            <input
                ref={fileInputRef}
                type="file"
                accept=".pdf"
                onChange={handleInputChange}
                className="hidden"
            />

            <p className="text-lg font-semibold text-gray-700">
                {status === "idle" && "Drop your PDF here"}
                {status === "uploading" && "Uploading and processing..."}
                {status === "success" && "Upload successful!"}
                {status === "error" && "Upload failed"}
            </p>

            <p className="text-sm text-gray-500 mt-1">
                {status === "idle" && "or click to browse — PDF only, max 10MB"}
                {status === "uploading" && "Extracting text and generating embeddings..."}
                {status === "success" && "Your document is ready to chat with"}
                {status === "error" && errorMessage}
            </p>
        </div>
    )
}