import { UIMessage } from "@/lib/types"
import SourceCard from "./SourceCard"

type Props = {
    message: UIMessage
}

export default function MessageBubble({ message }: Props) {
    const isUser = message.role === "user"

    return (
        <div className={`flex flex-col ${isUser ? "items-end" : "items-start"} gap-2`}>
            {/* Role label */}
            <span className="text-xs text-gray-400 px-1">
                {isUser ? "You" : "Assistant"}
            </span>

            {/* Message bubble */}
            <div
                className={`
                    max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed
                    ${isUser
                        ? "bg-blue-600 text-white rounded-tr-none"
                        : "bg-white border border-gray-200 text-gray-800 rounded-tl-none"
                    }
                `}
            >
                {message.content}
            </div>

            {/* Source cards */}
            {!isUser && message.sources && message.sources.length > 0 && (
                <div className="w-full max-w-[80%] space-y-2">
                    <p className="text-xs text-gray-400 px-1">
                        Sources used:
                    </p>
                    {message.sources.map((chunk, i) => (
                        <SourceCard key={i} chunk={chunk} index={i} />
                    ))}
                </div>
            )}
        </div>
    )
}