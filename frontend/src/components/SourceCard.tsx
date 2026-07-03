import { SourceChunk } from "@/lib/types"

type Props = {
    chunk: SourceChunk
    index: number
}

export default function SourceCard({ chunk, index }: Props) {
    return (
        <div className="border border-gray-200 rounded-lg p-3 bg-gray-50 text-sm">
            {/* Source header — page number and document name */}
            <div className="flex items-center justify-between mb-2">
                <span className="font-semibold text-blue-600">
                    Source {index + 1}
                </span>
                <span className="text-gray-500 text-xs">
                    Page {chunk.page_number} • {chunk.document}
                </span>
            </div>

            {/* The exact chunk text */}
            <p className="text-gray-600 leading-relaxed line-clamp-4">
                {chunk.text}
            </p>
        </div>
    )
}