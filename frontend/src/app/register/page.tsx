"use client"

import { useState } from "react"
import Link from "next/link"
import { useAuth } from "@/lib/auth-context"

export default function RegisterPage() {
    const { register } = useAuth()
    const [email, setEmail] = useState("")
    const [password, setPassword] = useState("")
    const [confirmPassword, setConfirmPassword] = useState("")
    const [error, setError] = useState("")
    const [loading, setLoading] = useState(false)

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        setError("")

        if (password !== confirmPassword) {
            setError("Passwords don't match")
            return
        }

        if (password.length < 8) {
            setError("Password must be at least 8 characters")
            return
        }

        setLoading(true)

        try {
            await register(email, password)
        } catch (err) {
            setError(err instanceof Error ? err.message : "Registration failed")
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
            {/* Left panel */}
            <div
                className="hidden lg:flex flex-col justify-between w-[42%] shrink-0 p-12 relative overflow-hidden"
                style={{ backgroundColor: '#1e1008' }}
            >
                <div
                    className="absolute -bottom-24 -right-24 w-[380px] h-[380px] rounded-full border opacity-10"
                    style={{ borderColor: '#d4862a', borderWidth: 50 }}
                />
                <div
                    className="absolute top-0 left-0 w-full h-full opacity-5"
                    style={{
                        backgroundImage:
                            'repeating-linear-gradient(45deg, #c2511a 0, #c2511a 1px, transparent 0, transparent 50%)',
                        backgroundSize: '28px 28px',
                    }}
                />

                <div className="relative z-10">
                    <div className="flex items-center gap-3">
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
                        Your PDFs,<br />
                        <em style={{ color: '#d4862a' }}>finally</em><br />
                        answering back.
                    </p>
                    <div className="flex flex-col gap-3 mt-8">
                        {['Upload any PDF', 'Ask questions naturally', 'Get cited answers'].map((step, i) => (
                            <div key={step} className="flex items-center gap-3">
                                <div
                                    className="w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0"
                                    style={{ backgroundColor: '#c2511a22', color: '#d4862a' }}
                                >
                                    {i + 1}
                                </div>
                                <span className="text-sm" style={{ color: '#a08060' }}>{step}</span>
                            </div>
                        ))}
                    </div>
                </div>

                <div className="relative z-10">
                    <p className="text-xs" style={{ color: '#4a3020' }}>Free to get started · No credit card required</p>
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
                        Create an account
                    </h1>
                    <p className="text-sm mb-8" style={{ color: '#8a7060' }}>
                        Start chatting with your PDFs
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
                                placeholder="At least 8 characters"
                                className="w-full px-4 py-3 rounded-xl text-sm transition-all"
                                style={inputStyle}
                                onFocus={e => (e.target.style.borderColor = '#c2511a')}
                                onBlur={e => (e.target.style.borderColor = '#e0cdb8')}
                            />
                        </div>

                        <div className="flex flex-col gap-1.5">
                            <label className="text-xs font-semibold tracking-wide uppercase" style={{ color: '#5c3d20' }}>
                                Confirm password
                            </label>
                            <input
                                type="password"
                                value={confirmPassword}
                                onChange={e => setConfirmPassword(e.target.value)}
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
                            {loading ? "Creating account..." : "Sign up"}
                        </button>
                    </form>

                    <p className="text-center text-sm mt-6" style={{ color: '#8a7060' }}>
                        Already have an account?{' '}
                        <Link
                            href="/login"
                            className="font-semibold"
                            style={{ color: '#c2511a' }}
                        >
                            Log in
                        </Link>
                    </p>
                </div>
            </div>
        </div>
    )
}