"use client"

import { createContext, useContext, useState, useEffect, ReactNode } from "react"
import { useRouter } from "next/navigation"
import { User } from "@/lib/types"
import * as api from "@/lib/api"

type AuthContextType = {
    user: User | null
    loading: boolean
    login: (email: string, password: string) => Promise<void>
    register: (email: string, password: string) => Promise<void>
    logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [loading, setLoading] = useState(true)   // true until we've checked auth state once
    const router = useRouter()

    // On first load, check if there's already a valid session
    useEffect(() => {
        checkAuth()
    }, [])

    const checkAuth = async () => {
        try {
            const currentUser = await api.getCurrentUser()
            setUser(currentUser)
        } finally {
            setLoading(false)
        }
    }

    const login = async (email: string, password: string) => {
        const loggedInUser = await api.login({ email, password })
        setUser(loggedInUser)
        router.push("/")
    }

    const register = async (email: string, password: string) => {
        await api.register({ email, password })
        await login(email, password)
    }

    const logout = async () => {
        await api.logout()
        setUser(null)
        router.push("/login")
    }

    return (
        <AuthContext.Provider value={{ user, loading, login, register, logout }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const context = useContext(AuthContext)
    if (context === undefined) {
        throw new Error("useAuth must be used within an AuthProvider")
    }
    return context
}