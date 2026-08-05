"use client"

import { useState } from "react"
import Link from "next/link"
import { useAuth } from "@/lib/auth-context"

export default function LoginPage() {
    const { login } = useAuth()
    const [email, setEmail] = useState("")
    const [password, setPassword] = useState("")
    const [error, setError] = useState("")
    const [loading, setLoading] = useState(false)

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        setError("")
        setLoading(true)

        try {
            await login(email, password)
        } catch (err) {
            setError(err instanceof Error ? err.message : "Login failed")
        } finally {
            setLoading(false)
        }
    }

    const inputStyle = {
        border: '1.5px solid #e0cdb8',
        backgroundColor: '#fff',
        color: '#1e1008',
        outline: 'none',
    }

    return (
        <div className="min-h-screen flex">
            {/* Left panel — espresso branding */}
            <div
                className="hidden lg:flex flex-col justify-between w-[42%] shrink-0 p-12 relative overflow-hidden"
                style={{ backgroundColor: '#1e1008' }}
            >
                <div
                    className="absolute -bottom-32 -left-32 w-[420px] h-[420px] rounded-full border opacity-10"
                    style={{ borderColor: '#c2511a', borderWidth: 60 }}
                />
                <div
                    className="absolute -top-20 -right-20 w-[280px] h-[280px] rounded-full border opacity-10"
                    style={{ borderColor: '#d4862a', borderWidth: 40 }}
                />
                <div
                    className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[500px] rounded-full opacity-5"
                    style={{ background: 'radial-gradient(circle, #c2511a 0%, transparent 70%)' }}
                />

                <div className="relative z-10">
                    <div className="flex items-center gap-3 mb-2">
                        <div
                            className="w-9 h-9 rounded-lg flex items-center justify-center"
                            style={{ backgroundColor: '#c2511a' }}
                        >
                            <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                                <path d="M4 3h8l4 4v10H4V3z" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round"/>
                                <path d="M12 3v4h4" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round"/>
                                <path d="M7 10h6M7 13h4" stroke="#fff" strokeWidth="1.5" strokeLinecap="round"/>
                            </svg>
                        </div>
                        <span className="text-white text-sm font-medium tracking-wide opacity-80">RAG Research</span>
                    </div>
                </div>

                <div className="relative z-10">
                    <p
                        className="text-5xl leading-tight mb-6"
                        style={{ fontFamily: 'DM Serif Display, serif', color: '#faf7f2' }}
                    >
                        Research<br />
                        <em style={{ color: '#d4862a' }}>smarter,</em><br />
                        not harder.
                    </p>
                    <p className="text-sm leading-relaxed" style={{ color: '#a08060', maxWidth: 280 }}>
                        Upload your PDFs and get instant answers with precise source citations. Every response traced back to the page.
                    </p>
                </div>

                <div className="relative z-10" style={{ borderLeft: '2px solid #c2511a', paddingLeft: 16 }}>
                    <p className="text-xs italic" style={{ color: '#a08060' }}>
                        "Cut my literature review time in half."
                    </p>
                    <p className="text-xs mt-1 font-medium" style={{ color: '#6a5040' }}>— Graduate researcher</p>
                </div>
            </div>

            {/* Right panel — form */}
            <div className="flex-1 flex items-center justify-center p-8" style={{ backgroundColor: '#faf7f2' }}>
                <div className="w-full max-w-sm">
                    <div className="flex items-center gap-2 mb-10 lg:hidden">
                        <div
                            className="w-8 h-8 rounded-lg flex items-center justify-center"
                            style={{ backgroundColor: '#c2511a' }}
                        >
                            <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
                                <path d="M4 3h8l4 4v10H4V3z" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round"/>
                                <path d="M12 3v4h4" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round"/>
                                <path d="M7 10h6M7 13h4" stroke="#fff" strokeWidth="1.5" strokeLinecap="round"/>
                            </svg>
                        </div>
                        <span className="font-semibold text-sm" style={{ color: '#1e1008' }}>RAG Research</span>
                    </div>

                    <h1
                        className="mb-1"
                        style={{ fontFamily: 'DM Serif Display, serif', fontSize: 32, color: '#1e1008', lineHeight: 1.15 }}
                    >
                        Welcome back
                    </h1>
                    <p className="text-sm mb-8" style={{ color: '#8a7060' }}>
                        Log in to chat with your documents
                    </p>

                    <form onSubmit={handleSubmit} className="flex flex-col gap-5">
                        <div className="flex flex-col gap-1.5">
                            <label className="text-xs font-semibold tracking-wide uppercase" style={{ color: '#5c3d20' }}>
                                Email
                            </label>
                            <input
                                type="email"
                                value={email}
                                onChange={e => setEmail(e.target.value)}
                                required
                                placeholder="you@example.com"
                                className="w-full px-4 py-3 rounded-xl text-sm transition-all"
                                style={inputStyle}
                                onFocus={e => (e.target.style.borderColor = '#c2511a')}
                                onBlur={e => (e.target.style.borderColor = '#e0cdb8')}
                            />
                        </div>

                        <div className="flex flex-col gap-1.5">
                            <label className="text-xs font-semibold tracking-wide uppercase" style={{ color: '#5c3d20' }}>
                                Password
                            </label>
                            <input
                                type="password"
                                value={password}
                                onChange={e => setPassword(e.target.value)}
                                required
                                placeholder="••••••••"
                                className="w-full px-4 py-3 rounded-xl text-sm transition-all"
                                style={inputStyle}
                                onFocus={e => (e.target.style.borderColor = '#c2511a')}
                                onBlur={e => (e.target.style.borderColor = '#e0cdb8')}
                            />
                        </div>

                        {error && (
                            <p className="text-sm" style={{ color: '#c2511a' }}>{error}</p>
                        )}

                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full py-3 rounded-xl font-semibold text-sm transition-all mt-1 disabled:opacity-50 disabled:cursor-not-allowed"
                            style={{ backgroundColor: '#c2511a', color: '#fff' }}
                            onMouseEnter={e => !loading && ((e.target as HTMLElement).style.backgroundColor = '#a84216')}
                            onMouseLeave={e => ((e.target as HTMLElement).style.backgroundColor = '#c2511a')}
                        >
                            {loading ? "Logging in..." : "Log in"}
                        </button>
                    </form>

                    <p className="text-center text-sm mt-6" style={{ color: '#8a7060' }}>
                        {"Don't have an account? "}
                        <Link
                            href="/register"
                            className="font-semibold transition-colors"
                            style={{ color: '#c2511a' }}
                        >
                            Sign up
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    )
}